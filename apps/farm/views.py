# SPDX-License-Identifier: Apache-2.0
"""Farm console views — multi-farm, multi-user crop lifecycle (session auth).

Access model: every view checks the user's `FarmMembership` for the farm in the
URL. Managers/owners create crops and fields; workers log activities; viewers
read. All activity writes real CTE events (farm.services).
"""
from __future__ import annotations

import functools
from datetime import date, datetime
from typing import cast
from uuid import uuid4

from django.contrib.auth.hashers import check_password
from django.forms import ModelChoiceField
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import redirect
from django.urls import reverse

# --- session auth (password path for the console; OIDC lands at P2) ----------
from apps.core import access
from apps.core.ratelimit import (  # brute-force protection (SFT-09 §5)
    clear_login_attempts,
    login_blocked,
    record_failed_login,
)
from apps.directory.area_types import AREA_TYPES, area_type_info
from apps.directory.models import Facility, Organization, Personnel, PersonRole, Sector
from apps.farm.forms import ActivityForm, CropForm, LoginForm
from apps.farm.models import Crop, FarmMembership
from apps.farm.services import (
    FarmPermissionError,
    activity_counts,
    create_crop,
    log_activity,
    membership_for,
)
from apps.identity.models import SomaUser
from apps.portal.console import (
    current_console_user as _current_user,
)
from apps.portal.console import (
    render_console as _render,
)
from apps.traceability.models import Event, EventLot


def _client_ip(request: HttpRequest) -> str:
    """Best-effort client IP: first X-Forwarded-For hop, else REMOTE_ADDR."""
    forwarded = request.headers.get("X-Forwarded-For", "")
    return forwarded.split(",")[0].strip() or (request.META.get("REMOTE_ADDR") or "")


def _login_target(user: SomaUser):
    """Route by principal after auth (DEC-L29, SFT-37 §3): SYS ADMIN lands in
    SomaNetworkCore; tenant principals land in their module console."""
    if user.is_superuser:
        return redirect("core-dashboard")
    return redirect("farm-dashboard")


def _kernel_console_only(view_func):
    """Guard every module-console view (DEC-L29 / DEC-L31 R-3, SFT-37 §3):
    SYS ADMIN is redirected to SomaNetworkCore — he never operates tenant
    records and never sees module-console screens."""

    @functools.wraps(view_func)
    def wrapper(request: HttpRequest, *args, **kwargs):
        user = _current_user(request)
        if user is not None and user.is_superuser:
            return redirect("core-dashboard")
        return view_func(request, *args, **kwargs)

    return wrapper


def farm_login(request: HttpRequest) -> HttpResponse:
    signed_in = _current_user(request)
    if signed_in is not None:
        return _login_target(signed_in)
    form = LoginForm(request.POST or None)
    error = ""
    if request.method == "POST":
        # Brute-force protection (SFT-09 §5): lock the username+IP pair after
        # repeated failures; a successful login resets the window.
        username = (request.POST.get("username") or "").strip()
        ip = _client_ip(request)
        if login_blocked(username, ip):
            return _render(
                request,
                "farm/login.html",
                {
                    "form": form,
                    "user": None,
                    "error": "Too many failed login attempts. Try again in a few minutes.",
                },
                status=429,
            )
        if form.is_valid():
            user = SomaUser.objects.filter(
                username=form.cleaned_data["username"], is_active=True
            ).first()
            if user is not None and check_password(form.cleaned_data["password"], user.password):
                clear_login_attempts(username, ip)
                request.session.cycle_key()  # F-10: prevent session fixation
                request.session["farm_user_id"] = user.id
                return _login_target(user)
            record_failed_login(username, ip)
            error = "Invalid username or password."
    return _render(request, "farm/login.html", {"form": form, "error": error, "user": None})


def farm_logout(request: HttpRequest) -> HttpResponse:
    request.session.pop("farm_user_id", None)
    return redirect("farm-login")


def _memberships(user: SomaUser):
    # DEC-L31 R-3: SYS ADMIN is a platform principal — he holds NO farm
    # memberships and never operates tenant records. The old "superuser sees
    # every farm as owner" shortcut is retired (it caused the 2026-12-08
    # IntegrityError: a UI affordance without an entitlement check).
    return FarmMembership.objects.filter(user=user, organization__is_active=True).select_related(
        "organization"
    )


def _membership_or_none(user: SomaUser, org_id: str) -> FarmMembership | None:
    org = Organization.objects.filter(id=org_id, is_active=True).first()
    if org is None:
        return None
    return membership_for(user, org)


def _can_manage(user: SomaUser, org: Organization) -> bool:
    """True when the user may mutate this org's records.

    None-safe (FIX-2): ``membership_for`` returns ``None`` when the user has no
    membership here — never dereference it blindly.
    """
    membership = membership_for(user, org)
    return membership is not None and membership.can_manage


def _scoped(model, org: Organization, record_id: str):
    """An active record of ``model`` owned by ``org``, or None (tenant isolation)."""
    return model.objects.filter(id=record_id, organization=org, is_active=True).first()


def _soft_delete(user, org: Organization, obj, action: str, reason: str) -> None:
    """Deactivate a record (never hard-delete) and record who/when/why (FR-SFT-65/66)."""
    from apps.core.models import AuditLog

    obj.is_active = False
    obj.save(update_fields=["is_active"])
    AuditLog.objects.create(
        tenant=org.tenant,
        actor=f"user:{getattr(user, 'username', '')}",
        action=action,
        target=str(obj.id),
        payload={"reason": (reason or "").strip()[:200]},
    )


def _audit_action(user, org: Organization, action: str, obj, payload: dict) -> None:
    """Record a record-level edit in the audit trail (FR-SFT-42/65/66)."""
    from apps.core.models import AuditLog

    AuditLog.objects.create(
        tenant=org.tenant,
        actor=f"user:{getattr(user, 'username', '')}",
        action=action,
        target=str(obj.id),
        payload=payload,
    )


def _catalog_ref(model, ref: str):
    """Look up global catalog rows by PK, tolerating blank/garbage refs."""
    ref = (ref or "").strip()
    if not ref.isdigit():
        return None
    return model.objects.filter(pk=int(ref)).first()


def _back(request: HttpRequest, org: Organization) -> HttpResponseRedirect:
    return redirect(f"{request.path}?org={org.id}")


# --- views -------------------------------------------------------------------


@_kernel_console_only
def dashboard(request: HttpRequest) -> HttpResponse:
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    from apps.farm import ui

    memberships = _memberships(user)
    farms = []
    crop_entries = []
    seen_crops: set[str] = set()
    for membership in memberships:
        org_crops = list(
            Crop.objects.filter(
                organization=membership.organization, is_active=True
            ).select_related("facility")
        )
        farms.append(
            {
                "organization": membership.organization,
                "role": membership.role,
                "crops": org_crops,
                "members": FarmMembership.objects.filter(
                    organization=membership.organization
                ).select_related("user"),
            }
        )
        for crop in org_crops:
            if crop.id in seen_crops:
                continue
            seen_crops.add(crop.id)
            events = ui.events_for_crop(crop)
            crop_entries.append(
                {
                    "crop": crop,
                    "profile": ui.profile_for(crop.crop_type),
                    "events": events,
                    "stage": ui.current_stage(ui.profile_for(crop.crop_type), events),
                }
            )

    all_events = [e for entry in crop_entries for e in entry["events"]]
    facilities = Facility.objects.filter(
        organization__in=[m.organization for m in memberships], is_active=True
    )

    stats = [
        {
            "ic": "🌱",
            "num": len(crop_entries),
            "lbl": "Active crops",
            "meta": f"across {len(farms)} farm{len(farms) != 1 and 's' or ''}",
        },
        {"ic": "🗺️", "num": facilities.count(), "lbl": "Parcels", "meta": "fields & blocks"},
        {
            "ic": "📓",
            "num": len(all_events),
            "lbl": "CTE events",
            "meta": "all recorded activities",
        },
        {
            "ic": "⚡",
            "num": sum(
                1
                for e in all_events
                if e.occurred_at and (date.today() - e.occurred_at.date()).days <= 30
            ),
            "lbl": "Last 30 days",
            "meta": "recent activity",
        },
    ]

    hour = datetime.now().hour
    greeting = "morning" if hour < 12 else ("afternoon" if hour < 18 else "evening")
    return _render(
        request,
        "farm/dashboard.html",
        {
            "user": user,
            "farms": farms,
            "nav": "farm",
            "stats": stats,
            "greeting": greeting,
            "distribution": ui.crop_distribution([e["crop"] for e in crop_entries]),
            "activity": ui.activity_series(all_events),
            "actions": ui.next_actions(crop_entries),
            "recent": sorted(
                all_events, key=lambda e: e.occurred_at or e.recorded_at, reverse=True
            )[:8],
        },
    )


@_kernel_console_only
def crops_index(request: HttpRequest) -> HttpResponse:
    """Crop cards with lifecycle progress — the per-crop personalization view.

    Managers edit the crop record and soft-delete it (reason + audit) straight
    from the list, consistent with the other registries (FR-SFT-65/66). The lot
    reference stays immutable — it is the traceability identity."""
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    from django.http import HttpResponseForbidden

    from apps.farm import ui
    from apps.farm.forms import CropEditForm

    org, memberships = _scope_org(request, user)

    error = ""
    if request.method == "POST":
        if org is None:
            raise Http404
        if not access.can(user, "farm.crop.manage", org):
            return HttpResponseForbidden("role required: farm.crop.manage (DEC-L31)")
        action = request.POST.get("action", "")
        if action == "crop_update":
            obj = _scoped(Crop, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            form = CropEditForm(request.POST, organization=org)
            if form.is_valid():
                obj.facility = form.cleaned_data["facility"]
                obj.crop_type = form.cleaned_data["crop_type"]
                obj.variety = form.cleaned_data["variety"]
                obj.planting_date = form.cleaned_data["planting_date"]
                obj.expected_harvest_date = form.cleaned_data["expected_harvest_date"]
                obj.quantity_planted = form.cleaned_data["quantity_planted"] or 0
                obj.unit = form.cleaned_data["unit"] or "kg"
                obj.area_hectares = form.cleaned_data["area_hectares"]
                obj.responsible = form.cleaned_data["responsible"]
                obj.save()
                _audit_action(
                    user,
                    org,
                    "crop_update",
                    obj,
                    {"crop_type": obj.crop_type, "lot_ref": obj.lot_ref},
                )
                return _back(request, org)
            error = "Please fix the crop form."
        elif action == "crop_delete":
            obj = _scoped(Crop, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            _soft_delete(user, org, obj, "crop_delete", request.POST.get("reason", ""))
            return _back(request, org)

    entries = []
    for membership in memberships:
        for crop in Crop.objects.filter(
            organization=membership.organization, is_active=True
        ).select_related("facility", "organization"):
            events = ui.events_for_crop(crop)
            profile = ui.profile_for(crop.crop_type)
            entries.append(
                {
                    "crop": crop,
                    "profile": profile,
                    "events": events,
                    "stages": ui.stage_state(profile, events),
                }
            )

    edit_obj = _scoped(Crop, org, request.GET.get("edit", "")) if org else None
    delete_obj = _scoped(Crop, org, request.GET.get("delete", "")) if org else None
    edit_form = (
        CropEditForm(
            organization=org,
            initial={
                "facility": edit_obj.facility,
                "crop_type": edit_obj.crop_type,
                "variety": edit_obj.variety,
                "planting_date": edit_obj.planting_date,
                "expected_harvest_date": edit_obj.expected_harvest_date,
                "quantity_planted": edit_obj.quantity_planted,
                "unit": edit_obj.unit,
                "area_hectares": edit_obj.area_hectares,
                "responsible": edit_obj.responsible,
            },
        )
        if edit_obj
        else None
    )
    pick_notice = _detour_apply(request, edit_form) if edit_form is not None else ""
    return _render(
        request,
        "farm/crops.html",
        {
            "user": user,
            "entries": entries,
            "nav": "crops",
            "farms": [{"organization": m.organization} for m in memberships],
            "org": org,
            "soma_perms": access.effective_permissions(user, org) if org else frozenset(),
            "error": error,
            "edit_obj": edit_obj,
            "delete_obj": delete_obj,
            "pick_notice": pick_notice,
            "edit_form": edit_form,
        },
    )


@_kernel_console_only
def parcels(request: HttpRequest) -> HttpResponse:
    """Parcel registry lives on the Land & Map page (real Leaflet map).

    This route is kept as a compatibility redirect — the old schematic page
    drew invented geometry, which the reality rule forbids. The map shows only
    stored coordinates (docs/22).
    """
    return redirect("farm-land")


@_kernel_console_only
def inputs_catalog(request: HttpRequest) -> HttpResponse:
    """Input catalog browser (JADAM + permaculture) + real usage chart.

    The catalog itself is GLOBAL built-in master data — the same agronomy
    reference for every tenant, maintained by admins (not per-farm records).
    The editable per-farm records here are INPUT STOCK rows (a catalog material
    held at a site): create/edit/soft-delete with reason + audit, role-gated.
    """
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    from django.http import HttpResponseForbidden

    from apps.catalog.models import InputMaterial
    from apps.directory.models import InputStock
    from apps.farm import ui
    from apps.farm.forms import InputMaterialForm, InputStockForm

    org, memberships = _scope_org(request, user)
    if org is None:
        raise Http404

    error = ""
    form = InputStockForm(organization=org)
    if request.method == "POST":
        if not access.can(user, "farm.inputs.manage", org):
            return HttpResponseForbidden("role required: farm.inputs.manage (DEC-L31)")
        action = request.POST.get("action", "")
        if action == "input_stock_create":
            form = InputStockForm(request.POST, organization=org)
            if form.is_valid():
                InputStock.objects.create(
                    tenant=org.tenant,
                    organization=org,
                    material=form.cleaned_data["material"],
                    facility=form.cleaned_data["facility"],
                    quantity=form.cleaned_data["quantity"],
                    uom=form.cleaned_data["uom"],
                )
                return _back(request, org)
            error = "Please fix the input stock form."
        elif action == "input_stock_update":
            obj = _scoped(InputStock, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            form = InputStockForm(request.POST, organization=org)
            if form.is_valid():
                obj.material = form.cleaned_data["material"]
                obj.facility = form.cleaned_data["facility"]
                obj.quantity = form.cleaned_data["quantity"]
                obj.uom = form.cleaned_data["uom"]
                obj.save()
                _audit_action(user, org, "input_stock_update", obj, {"material": obj.material.code})
                return _back(request, org)
            error = "Please fix the input stock form."
        elif action == "input_stock_delete":
            obj = _scoped(InputStock, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            _soft_delete(user, org, obj, "input_stock_delete", request.POST.get("reason", ""))
            return _back(request, org)
        elif action == "material_create":
            from apps.farm.forms import InputMaterialForm

            mform = InputMaterialForm(request.POST)
            if mform.is_valid():
                obj = mform.save()
                _audit_action(user, org, "material_create", obj, {"name": obj.name})
                return _detour_return(request, obj, "material") or _back(request, org)
            error = "Please fix the material form."
        elif action == "material_update":
            from apps.farm.forms import InputMaterialForm

            obj = _catalog_ref(InputMaterial, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            mform = InputMaterialForm(request.POST, instance=obj)
            if mform.is_valid():
                obj = mform.save()
                _audit_action(user, org, "material_update", obj, {"name": obj.name})
                return _detour_return(request, obj, "material") or _back(request, org)
            error = "Please fix the material form."
        elif action == "material_delete":
            from django.db.models import ProtectedError

            obj = _catalog_ref(InputMaterial, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            try:
                obj.delete()
            except ProtectedError:
                error = "This material is referenced by stock records and cannot be removed."
            else:
                _audit_action(user, org, "material_delete", obj, {"name": obj.name})
                return _back(request, org)

    crops = Crop.objects.filter(
        organization__in=[m.organization for m in memberships], is_active=True
    )
    events = [e for crop in crops for e in ui.events_for_crop(crop)]
    usage = ui.input_usage(events)

    systems: dict[str, list] = {}
    for material in InputMaterial.objects.all():
        # get_system_display is generated by Django for choice fields (stub gap).
        systems.setdefault(
            material.get_system_display(),  # pyright: ignore[reportAttributeAccessIssue]
            [],
        ).append({"m": material, "logged": usage.get(material.code, 0)})

    edit_obj = _scoped(InputStock, org, request.GET.get("edit", ""))
    delete_obj = _scoped(InputStock, org, request.GET.get("delete", ""))
    material_edit = _catalog_ref(InputMaterial, request.GET.get("edit_material", ""))
    material_delete = _catalog_ref(InputMaterial, request.GET.get("delete_material", ""))
    edit_form = (
        InputStockForm(
            organization=org,
            initial={
                "material": edit_obj.material,
                "facility": edit_obj.facility,
                "quantity": edit_obj.quantity,
                "uom": edit_obj.uom,
            },
        )
        if edit_obj
        else None
    )
    if not (error and form.is_bound):
        form = InputStockForm(organization=org)
    pick_notice = _detour_apply(request, edit_form or form)
    return _render(
        request,
        "farm/inputs.html",
        {
            "user": user,
            "nav": "inputs",
            "org": org,
            "systems": systems,
            "usage_series": ui.input_usage_series(events),
            "farms": [{"organization": m.organization} for m in memberships],
            "stock": InputStock.objects.filter(organization=org, is_active=True).select_related(
                "material", "facility"
            ),
            "form": form,
            "pick_notice": pick_notice,
            "detour_back": request.session.get("form_detour") is not None,
            "material_form": (
                InputMaterialForm(instance=material_edit) if material_edit else InputMaterialForm()
            ),
            "material_edit": material_edit,
            "material_delete_obj": material_delete,
            "error": error,
            "edit_obj": edit_obj,
            "delete_obj": delete_obj,
            "edit_form": edit_form,
        },
    )


@_kernel_console_only
def farm_detail(request: HttpRequest, org_id: str) -> HttpResponse:
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    org = Organization.objects.filter(id=org_id, is_active=True).first()
    membership = _membership_or_none(user, org_id)
    if org is None or not access.can(user, "farm.records.read", org):
        raise Http404
    crops = Crop.objects.filter(organization=org, is_active=True).select_related("facility")
    return _render(
        request,
        "farm/farm_detail.html",
        {
            "user": user,
            "org": org,
            "membership": membership,
            "soma_perms": access.effective_permissions(user, org),
            "crops": [{"crop": crop, "counts": activity_counts(crop)} for crop in crops],
            "fields": Facility.objects.filter(organization=org),
            "members": FarmMembership.objects.filter(organization=org).select_related("user"),
        },
    )


@_kernel_console_only
def crop_create(request: HttpRequest, org_id: str) -> HttpResponse:
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    org = Organization.objects.filter(id=org_id, is_active=True).first()
    if org is None or not access.can(user, "farm.crop.manage", org):
        raise Http404
    form = CropForm(request.POST or None)
    cast(ModelChoiceField, form.fields["facility"]).queryset = Facility.objects.filter(
        organization=org, is_active=True, sector__isnull=False
    )
    cast(ModelChoiceField, form.fields["responsible"]).queryset = Personnel.objects.filter(
        organization=org, is_active=True
    )
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            create_crop(
                tenant=org.tenant,
                user=user,
                organization=org,
                facility=data["facility"],
                crop_type=data["crop_type"],
                variety=data["variety"],
                lot_ref=data["lot_ref"],
                planting_date=data["planting_date"],
                quantity_planted=data["quantity_planted"] or 0,
                unit=data["unit"] or "kg",
                area_hectares=data["area_hectares"],
                responsible=data["responsible"],
            )
        except FarmPermissionError as exc:
            return _render(
                request,
                "farm/crop_form.html",
                {
                    "form": form,
                    "org": org,
                    "error": str(exc),
                    "user": user,
                    **_crop_form_context(org, user),
                },
                status=403,
            )
        return redirect("farm-detail", org_id=org.id)
    pick_notice = _detour_apply(request, form)
    return _render(
        request,
        "farm/crop_form.html",
        {
            "form": form,
            "org": org,
            "user": user,
            "pick_notice": pick_notice,
            **_crop_form_context(org, user),
        },
    )


def _crop_form_context(org: Organization, user) -> dict:
    """Combo contents for the crop form (real master data, nothing invented)."""
    return {
        "soma_perms": access.effective_permissions(user, org),
        "sectors": Sector.objects.filter(organization=org, is_active=True),
        "facilities": Facility.objects.filter(
            organization=org, is_active=True, sector__isnull=False
        ),
        "people": Personnel.objects.filter(organization=org, is_active=True),
    }


# --- create/edit in flow (form detour) ---------------------------------------
# No form field is ever a dead end (user rule). A combo that references master
# data carries "Add new…" / "Edit selected…" buttons which POST the whole
# in-progress form to :func:`farm_detour`; the typed input is stashed in the
# session and the user lands on the REAL registry screen (Land & map registry,
# People registry … — never a reinvented screen). When the record is created or
# edited there, the user is returned to their form with every typed value
# preserved and the new record already selected and cross-referenced.

# kind -> (registry screen, its "edit this record" GET param, form field to
# select, attribute carrying the value the FORM uses for that field — blank
# means the primary key).
_DETOUR_TARGETS = {
    "area": ("farm-land", "edit_parcel", "facility", ""),
    "sector": ("farm-land", "edit_sector", "sector", ""),
    "person": ("farm-people", "edit", "responsible", ""),
    "role": ("farm-people", "edit_role", "role", ""),
    "material": ("farm-inputs", "edit_material", "material", ""),
    "metric": ("farm-sensors", "edit_metric", "sensor_type", "metric_key"),
}

#: Detour kind -> access matrix action (SFT-37 §6): a detour creates/edits
#: master data, so it is gated exactly like the registry screen it opens.
_DETOUR_ACTIONS = {
    "area": "tenant.area.register",
    "sector": "tenant.area.register",
    "person": "tenant.people.manage",
    "role": "tenant.people.manage",
    "material": "farm.inputs.manage",
    "metric": "farm.sensors.manage",
}


@_kernel_console_only
def farm_detour(request: HttpRequest, org_id: str) -> HttpResponse:
    """Stash the in-progress form and send the user to a master-data registry."""
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    org = Organization.objects.filter(id=org_id, is_active=True).first()
    if org is None:
        raise Http404
    if request.method != "POST":
        raise Http404
    detour = request.POST.get("detour", "")
    mode, _, kind = detour.partition("_")
    if mode not in {"new", "edit"} or kind not in _DETOUR_TARGETS:
        raise Http404
    need = _DETOUR_ACTIONS[kind]
    if kind in {"area", "sector"} and mode == "edit":
        need = "tenant.area.edit"
    if not access.can(user, need, org):
        raise Http404
    target_path = request.POST.get("detour_to", "")
    if not target_path.startswith("/") or "//" in target_path:
        raise Http404
    pick = _DETOUR_TARGETS[kind][2]
    data = {
        k: str(v)
        for k, v in request.POST.items()
        if k not in {"csrfmiddlewaretoken", "detour", "detour_to", "action", "org"}
    }
    url_name, edit_param, _, _ = _DETOUR_TARGETS[kind]
    next_url = reverse(url_name)
    if mode == "edit":
        current = (data.get(pick) or "").strip()
        if not current:
            mode = "new"  # nothing selected yet — create one instead
        else:
            next_url = f"{next_url}?{edit_param}={current}"
    request.session["form_detour"] = {
        "target": target_path,
        "pick": pick,
        "data": data,
        "kind": kind,
        "mode": mode,
    }
    joiner = "&" if "?" in next_url else "?"
    return redirect(f"{next_url}{joiner}org={org_id}")


@_kernel_console_only
def farm_detour_back(request: HttpRequest, org_id: str) -> HttpResponse:
    """Cancel a detour: back to the waiting form with the typed input preserved."""
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    org = Organization.objects.filter(id=org_id, is_active=True).first()
    if org is None or not access.can(user, "farm.records.read", org):
        raise Http404
    detour = request.session.pop("form_detour", None)
    if not detour:
        return redirect("farm-crops")
    return _detour_redirect(detour, picked="")


def _detour_redirect(detour: dict, picked: str) -> HttpResponseRedirect:
    from urllib.parse import urlencode

    params = dict(detour["data"])
    params["pick"] = detour["pick"]
    if picked:
        params["picked"] = picked
    joiner = "&" if "?" in detour["target"] else "?"
    return redirect(f"{detour['target']}{joiner}{urlencode(params)}")


def _detour_return(request: HttpRequest, obj, kind: str) -> HttpResponseRedirect | None:
    """After a registry create/edit: return to the waiting form, record selected.

    Returns None when no detour of this kind is pending (plain registry use) so
    the caller falls back to its normal redirect. A pending detour for another
    kind (the user is mid-form on a different screen) is left untouched."""
    detour = request.session.get("form_detour")
    if not detour or detour.get("kind") != kind:
        return None
    request.session.pop("form_detour", None)
    value_attr = _DETOUR_TARGETS[kind][3]
    picked = str(getattr(obj, value_attr)) if value_attr else str(obj.pk)
    return _detour_redirect(detour, picked=picked)


def _detour_apply(request: HttpRequest, form) -> str:
    """Re-apply a returned detour to a form: typed values preserved and the
    picked record pre-selected. Returns the banner text ('' when not returning)."""
    fields = set(form.fields)
    preserved = {k: v for k, v in request.GET.items() if k in fields}
    if preserved:
        form.initial = {**form.initial, **preserved}
    pick = request.GET.get("pick", "")
    picked = request.GET.get("picked", "")
    if pick in fields and picked:
        form.initial[pick] = picked
        return "Done — back on your form: everything you typed is preserved and the new record is selected below."
    return ""


@_kernel_console_only
def crop_detail(request: HttpRequest, crop_id: str) -> HttpResponse:
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    crop = (
        Crop.objects.filter(id=crop_id, is_active=True)
        .select_related("organization", "facility", "lot")
        .first()
    )
    if crop is None:
        raise Http404
    membership = membership_for(user, crop.organization)
    if not access.can(user, "farm.records.read", crop.organization):
        raise Http404

    error = ""
    if request.method == "POST":
        form = ActivityForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                result = log_activity(
                    crop=crop,
                    user=user,
                    kind=data["kind"],
                    when=data["when"],
                    product_name=data["product_name"],
                    quantity=data["quantity"],
                    method=data["method"],
                    water_source=data["water_source"],
                    water_quantity=data["water_quantity"],
                    notes=data["notes"],
                    submission_id=data.get("submission_id", ""),
                )
                if result.get("already_logged"):
                    # F-20: duplicate submission — visible, not silent.
                    error = (
                        "Already logged — this activity was recorded "
                        "earlier; the duplicate submission was ignored."
                    )
                    form = ActivityForm(
                        initial={"when": date.today(), "submission_id": uuid4().hex}
                    )
                else:
                    return redirect("farm-crop", crop_id=crop.id)
            except (FarmPermissionError, ValueError) as exc:
                error = str(exc)
        else:
            error = "Please fix the form fields."
    else:
        form = ActivityForm(initial={"when": date.today(), "submission_id": uuid4().hex})

    # Timeline: CTE events touching this crop's lot, oldest first.
    from apps.farm import ui

    event_ids = EventLot.objects.filter(lot=crop.lot).values_list("event_id", flat=True)
    events = Event.objects.filter(id__in=event_ids).order_by("occurred_at")

    # Crop-profile personalization (docs/22): lifecycle stepper + fitted inputs.
    profile = ui.profile_for(crop.crop_type)
    crop_events = ui.events_for_crop(crop)
    stages = ui.stage_state(profile, crop_events)
    stage = ui.current_stage(profile, crop_events)
    return _render(
        request,
        "farm/crop_detail.html",
        {
            "user": user,
            "crop": crop,
            "membership": membership,
            "counts": activity_counts(crop),
            "events": events,
            "form": form,
            "error": error,
            "profile": profile,
            "stages": stages,
            "stage": stage,
            "stage_inputs": ui.inputs_for_stage(profile, stage["key"] if stage else None),
            "stage_activities": (
                profile.stage_activities.get(stage["key"], []) if profile and stage else []
            ),
        },
    )


# --- master-data registry (docs/22: masters before processes) --------------


def _scoped_orgs(user) -> list[tuple[Organization, FarmMembership | None]]:
    """Farms in the user's scope as ``(org, membership)`` pairs.

        * every farm the user is a member of;
    * for a tenant admin (DEC-L31 R-1/R-2: tenant-scoped rows) every active
      farm of the tenant, membership or not.

    A principal with neither resolves empty — default deny (R-4)."""
    memberships = list(_memberships(user))
    rows: list[tuple[Organization, FarmMembership | None]] = [
        (m.organization, m) for m in memberships
    ]
    if getattr(user, "role", "") == "tenant_admin" and user.tenant_id:
        member_ids = {m.organization.id for m in memberships}
        rows += [
            (org, None)
            for org in Organization.objects.filter(tenant=user.tenant, is_active=True)
            if org.id not in member_ids
        ]
    return rows


def _scope_org(request: HttpRequest, user):
    """Organization in ?org= (or the tenant default farm, else first eligible)."""
    memberships = _memberships(user)
    org_id = request.GET.get("org") or request.POST.get("org")
    candidates = _scoped_orgs(user)
    if not org_id:
        # No explicit farm: prefer the tenant's default console farm (FR-SFT-116).
        default_id = getattr(getattr(user, "tenant", None), "default_organization_id", None)
        candidates.sort(key=lambda row: row[0].id != default_id)
    for org, _membership in candidates:
        if org_id and org.id != org_id:
            continue
        return org, memberships
    return None, memberships


def _odoo_probe() -> tuple[bool, str]:
    """One live Odoo connector probe for the farms screen — never raises.

    Returns ``(reachable, detail)``.  Failures are reported honestly and the
    screen still renders (contract SOMA-INT-ODOO-001 status card)."""
    from apps.odoo_bridge.client import OdooBridgeError, OdooClient

    try:
        OdooClient().login()
    except OdooBridgeError as exc:
        return False, str(exc)
    except Exception as exc:  # noqa: BLE001 — honest failure, the page must still render
        return False, f"unexpected connector error: {exc}"
    return True, "reachable"


@_kernel_console_only
def farms_registry(request: HttpRequest) -> HttpResponse:
    """The Farms screen (FR-SFT-114/115/116): create/edit/soft-delete farms,
    assign a RUC from the live SRI lookup, set the tenant default farm.

    Every mutation is matrix-gated (`apps.core.access.can`, DEC-L31),
    tenant-scoped and audited;
    the SRI lookup never stores fabricated data — fields stay empty on failure."""
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    from django.http import HttpResponseForbidden, JsonResponse

    from apps.directory.sri import SriLookupError, SriUnavailable, lookup_taxpayer
    from apps.farm.forms import FarmForm

    error = ""
    form = FarmForm()

    def _audit(action: str, org: Organization, payload: dict) -> None:
        from apps.core.models import AuditLog

        AuditLog.objects.create(
            tenant=org.tenant,
            actor=f"user:{getattr(user, 'username', '')}",
            action=action,
            target=str(org.id),
            payload=payload,
        )

    if request.method == "POST":
        action = request.POST.get("action", "")

        if action == "ruc_lookup":
            try:
                info = lookup_taxpayer(request.POST.get("ruc", ""))
            except SriLookupError as exc:
                return JsonResponse({"error": str(exc)}, status=422)
            except SriUnavailable as exc:
                return JsonResponse(
                    {"error": "SRI lookup unavailable", "detail": str(exc)}, status=502
                )
            return JsonResponse({"status": "ok", "taxpayer": info.__dict__})

        org_id = request.POST.get("id", "")
        org = Organization.objects.filter(id=org_id, is_active=True).first() if org_id else None

        if action == "farm_create":
            # DEC-L31 R-2: farms are created by the tenant admin (the New Farm
            # wizard) — and only ever inside that user's own tenant. A user
            # without a tenant (SYS ADMIN) is refused honestly instead of
            # crashing on a NULL tenant_id (the 2026-12-08 IntegrityError).
            if not access.can(user, "tenant.farm.create") or user.tenant is None:
                return HttpResponseForbidden(
                    "tenant admin role required — farms are created by the tenant admin (DEC-L31 R-2)"
                )
            form = FarmForm(request.POST)
            if form.is_valid():
                org = Organization.objects.create(
                    tenant=user.tenant,
                    name=form.cleaned_data["name"],
                    kind=form.cleaned_data["kind"],
                    description=form.cleaned_data["description"],
                )
                FarmMembership.objects.create(user=user, organization=org, role="owner")
                _audit("farm_create", org, {"name": org.name})
                return redirect(f"{request.path}?edit={org.id}")
            error = "Please fix the farm form."

        elif action == "farm_update":
            if org is None or not access.can(user, "tenant.farm.edit", org):
                return HttpResponseForbidden("role required: tenant.farm.edit (DEC-L31)")
            form = FarmForm(request.POST)
            if form.is_valid():
                org.name = form.cleaned_data["name"]
                org.kind = form.cleaned_data["kind"]
                org.description = form.cleaned_data["description"]
                org.save()
                _audit("farm_update", org, {"name": org.name})
                return redirect(request.path)
            error = "Please fix the farm form."

        elif action == "farm_delete":
            if org is None or not access.can(user, "tenant.farm.edit", org):
                return HttpResponseForbidden("role required: tenant.farm.edit (DEC-L31)")
            reason = (request.POST.get("reason", "") or "").strip()[:200]
            org.is_active = False
            org.save(update_fields=["is_active"])
            _audit("farm_delete", org, {"name": org.name, "reason": reason})
            return redirect(request.path)

        elif action == "farm_set_default":
            if org is None or not access.can(user, "tenant.farm.edit", org):
                return HttpResponseForbidden("role required: tenant.farm.edit (DEC-L31)")
            tenant = user.tenant
            if tenant is None:
                raise Http404
            tenant.default_organization = org
            tenant.save(update_fields=["default_organization"])
            _audit("farm_set_default", org, {"name": org.name})
            return redirect(request.path)

        elif action == "farm_ruc":
            if org is None or not access.can(user, "tenant.farm.edit", org):
                return HttpResponseForbidden("role required: tenant.farm.edit (DEC-L31)")
            from urllib.parse import urlencode

            from django.utils import timezone

            try:
                info = lookup_taxpayer(request.POST.get("ruc", ""))
            except (SriLookupError, SriUnavailable) as exc:
                message = (
                    str(exc)
                    if isinstance(exc, SriLookupError)
                    else f"SRI lookup unavailable — nothing stored: {exc}"
                )
                return redirect(f"{request.path}?{urlencode({'edit': org.id, 'error': message})}")
            else:
                org.ruc = info.vat
                org.legal_name = info.legal_name
                org.taxpayer_type = info.tipo_contribuyente
                org.sri_status = info.estado
                org.sri_checked_at = timezone.now()
                org.save()
                _audit("farm_ruc", org, {"ruc": info.vat, "sri_status": info.estado})
                return redirect(request.path)

        elif action == "odoo_anchor":
            if org is None or not access.can(user, "tenant.farm.edit", org):
                return HttpResponseForbidden("role required: tenant.farm.edit (DEC-L31)")
            from urllib.parse import urlencode

            from apps.odoo_bridge.client import OdooBridgeError, OdooClient
            from apps.odoo_bridge.partners import ensure_partner

            try:
                result = ensure_partner(OdooClient(), org)
            except (OdooBridgeError, ValueError) as exc:
                message = f"Odoo anchor failed — nothing stored: {exc}"
                return redirect(f"{request.path}?{urlencode({'error': message})}")
            _audit("odoo_anchor", org, {"erp_ref": result["erp_ref"]})
            message = f"Anchored to Odoo res.partner {result['erp_ref']}"
            return redirect(f"{request.path}?{urlencode({'notice': message})}")

    default_id = getattr(getattr(user, "tenant", None), "default_organization_id", None)
    error = error or request.GET.get("error", "")
    notice = request.GET.get("notice", "")
    odoo_ok, odoo_detail = _odoo_probe()
    scoped = _scoped_orgs(user)

    def _org_in_scope(org_id: str):
        return next((org for org, _m in scoped if org.id == org_id), None)

    edit_farm = _org_in_scope(request.GET.get("edit", ""))
    delete_farm = _org_in_scope(request.GET.get("delete", ""))
    farms = [
        {
            "organization": org,
            "role": m.role if m else "tenant_admin",
            "can_manage": bool(m and m.can_manage),
            "can_edit": access.can(user, "tenant.farm.edit", org),
            "is_default": org.id == default_id,
            "odoo": {"ok": odoo_ok, "detail": odoo_detail},
        }
        for org, m in scoped
    ]
    return _render(
        request,
        "farm/farms.html",
        {
            "nav": "farms",
            "farms": farms,
            "default_org_id": default_id,
            "form": form,
            "edit_farm": edit_farm,
            "edit_form": (
                FarmForm(
                    initial={
                        "name": edit_farm.name,
                        "kind": edit_farm.kind,
                        "description": edit_farm.description,
                    }
                )
                if edit_farm
                else None
            ),
            "delete_farm": delete_farm,
            "error": error,
            "notice": notice,
        },
    )


@_kernel_console_only
def land_registry(request: HttpRequest) -> HttpResponse:
    """Land & map registry: sectors, parcels, real coordinates/boundaries.

    Map = Leaflet (BSD-2) + OpenStreetMap tiles + Nominatim place search.
    Parcels appear ONLY with stored coordinates; managers georeference them
    by searching a place and digitizing the boundary — real data in, real
    data out, nothing simulated.
    """
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    from apps.directory.models import Sector
    from apps.farm.forms import ParcelForm, SectorForm

    org, memberships = _scope_org(request, user)
    if org is None:
        raise Http404

    error = ""
    if request.method == "POST":
        if request.content_type == "application/json":
            return _geo_action(request, org, user)
        action = request.POST.get("action", "")
        # R-1 (DEC-L31): area/sector registration is tenant-admin-only; edits
        # are tenant.area.edit. Hidden buttons are convenience — this is the gate.
        need = "tenant.area.register" if action.endswith("_create") else "tenant.area.edit"
        if not access.can(user, need, org):
            raise Http404
        if action == "sector_create":
            form = SectorForm(request.POST)
            if form.is_valid():
                Sector.objects.create(
                    tenant=org.tenant,
                    organization=org,
                    name=form.cleaned_data["name"],
                    code=form.cleaned_data["code"],
                    description=form.cleaned_data["description"],
                )
                return _back(request, org)
            error = "Please fix the sector form."
        elif action == "sector_update":
            obj = _scoped(Sector, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            form = SectorForm(request.POST)
            if form.is_valid():
                obj.name = form.cleaned_data["name"]
                obj.code = form.cleaned_data["code"]
                obj.description = form.cleaned_data["description"]
                obj.save()
                _audit_action(user, org, "sector_update", obj, {"name": obj.name})
                return _detour_return(request, obj, "sector") or _back(request, org)
            error = "Please fix the sector form."
        elif action == "sector_delete":
            obj = _scoped(Sector, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            _soft_delete(user, org, obj, "sector_delete", request.POST.get("reason", ""))
            return _back(request, org)
        elif action == "parcel_create":
            form = ParcelForm(request.POST, organization=org)
            if form.is_valid():
                obj = Facility.objects.create(
                    tenant=org.tenant,
                    organization=org,
                    name=form.cleaned_data["name"],
                    code=form.cleaned_data["code"],
                    area_type=form.cleaned_data["area_type"] or "crop",
                    sector=form.cleaned_data["sector"],
                    area_hectares=form.cleaned_data["area_hectares"],
                    soil_type=form.cleaned_data["soil_type"],
                    water_source=form.cleaned_data["water_source"],
                )
                return _detour_return(request, obj, "area") or _back(request, org)
            error = "Please fix the parcel form."
        elif action == "parcel_update":
            obj = _scoped(Facility, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            form = ParcelForm(request.POST, organization=org)
            if form.is_valid():
                obj.name = form.cleaned_data["name"]
                obj.code = form.cleaned_data["code"]
                # Keep the stored type when the field is absent (non-destructive).
                obj.area_type = form.cleaned_data["area_type"] or obj.area_type
                obj.sector = form.cleaned_data["sector"]
                obj.area_hectares = form.cleaned_data["area_hectares"]
                obj.soil_type = form.cleaned_data["soil_type"]
                obj.water_source = form.cleaned_data["water_source"]
                obj.save()
                _audit_action(user, org, "parcel_update", obj, {"name": obj.name})
                return _detour_return(request, obj, "area") or _back(request, org)
            error = "Please fix the parcel form."
        elif action == "parcel_delete":
            obj = _scoped(Facility, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            _soft_delete(user, org, obj, "parcel_delete", request.POST.get("reason", ""))
            return _back(request, org)

    parcels = (
        Facility.objects.filter(organization=org, is_active=True)
        .select_related("sector")
        .order_by("name")
    )

    def _type_fields(p: Facility) -> dict:
        info = area_type_info(p.area_type)
        return {"area_type": info.code, "type_label": info.label, "color": info.color}

    geo = [
        {
            "id": p.id,
            "name": p.name,
            "code": p.code,
            "sector": p.sector.name if p.sector and p.sector.is_active else "",
            **_type_fields(p),
            "lat": float(p.latitude) if p.latitude is not None else None,
            "lng": float(p.longitude) if p.longitude is not None else None,
            "area": str(p.area_hectares) if p.area_hectares is not None else "",
            "soil": p.soil_type,
            "water": p.water_source,
            "boundary": p.boundary or None,
        }
        for p in parcels
    ]
    present_codes = {p.area_type for p in parcels}
    area_legend = [
        {"code": t.code, "label": t.label, "color": t.color, "icon": t.icon}
        for t in AREA_TYPES
        if t.code in present_codes
    ]

    from apps.sensors.models import Sensor

    sensor_geo = []
    sensors_qs = Sensor.objects.filter(organization=org, is_active=True).select_related(
        "sensor_type", "facility"
    )
    for s in sensors_qs:
        if s.location_lat is None or s.location_lng is None:
            continue
        latest = {}
        for r in s.readings.order_by("metric", "-ts"):
            latest.setdefault(r.metric, r.value)
        sensor_geo.append(
            {
                "id": s.id,
                "name": s.name,
                "external_id": s.external_id,
                "metric": s.sensor_type.name,
                "unit": s.unit,
                "section": s.facility.name if s.facility else "",
                "lat": float(s.location_lat),
                "lng": float(s.location_lng),
                "online": s.is_online,
                "latest": latest,
            }
        )

    edit_sector = _scoped(Sector, org, request.GET.get("edit_sector", ""))
    delete_sector = _scoped(Sector, org, request.GET.get("delete_sector", ""))
    edit_parcel = _scoped(Facility, org, request.GET.get("edit_parcel", ""))
    delete_parcel = _scoped(Facility, org, request.GET.get("delete_parcel", ""))
    parcel_form = ParcelForm(organization=org)
    parcel_edit_form = (
        ParcelForm(
            organization=org,
            initial={
                "name": edit_parcel.name,
                "code": edit_parcel.code,
                "area_type": edit_parcel.area_type,
                "sector": edit_parcel.sector,
                "area_hectares": edit_parcel.area_hectares,
                "soil_type": edit_parcel.soil_type,
                "water_source": edit_parcel.water_source,
            },
        )
        if edit_parcel
        else None
    )
    pick_notice = _detour_apply(request, parcel_edit_form or parcel_form)
    return _render(
        request,
        "farm/land.html",
        {
            "user": user,
            "nav": "land",
            "org": org,
            "farms": [{"organization": m.organization} for m in memberships],
            "parcels": parcels,
            "geo": geo,
            "area_legend": area_legend,
            "sensor_geo": sensor_geo,
            "farm_geo": {
                "id": org.id,
                "name": org.name,
                "boundary": org.boundary or None,
                "area": str(org.area_hectares) if org.area_hectares is not None else "",
                "lat": float(org.latitude) if org.latitude is not None else None,
                "lng": float(org.longitude) if org.longitude is not None else None,
            },
            "sectors": Sector.objects.filter(organization=org, is_active=True),
            "sector_form": SectorForm(),
            "parcel_form": parcel_form,
            "pick_notice": pick_notice,
            "detour_back": request.session.get("form_detour") is not None,
            "edit_sector": edit_sector,
            "delete_sector": delete_sector,
            "edit_parcel": edit_parcel,
            "delete_parcel": delete_parcel,
            "sector_edit_form": (
                SectorForm(
                    initial={
                        "name": edit_sector.name,
                        "code": edit_sector.code,
                        "description": edit_sector.description,
                    }
                )
                if edit_sector
                else None
            ),
            "parcel_edit_form": parcel_edit_form,
            "error": error,
        },
    )


def _geo_action(request: HttpRequest, org, user) -> HttpResponse:
    """Dispatch map JSON actions: save/clear geometry, clear a sensor pin.

    Manager only. All are NON-DESTRUCTIVE map edits — they store or clear real
    coordinates/boundaries and never delete rows. (Record deletion is soft-
    delete + reason + audit — a separate feature epic.)"""
    import json

    from django.http import JsonResponse

    if not access.can(user, "tenant.area.edit", org):
        return JsonResponse({"detail": "tenant area role required (DEC-L31 R-1)"}, status=403)
    try:
        body = json.loads(request.body or "{}")
    except ValueError:
        return JsonResponse({"detail": "invalid JSON"}, status=400)

    action = body.get("action")
    if action == "geo_save":
        return _geo_save(body, org)
    if action == "geo_clear":
        return _geo_clear(body, org)
    if action == "sensor_clear_pos":
        return _sensor_clear_pos(body, org)
    return JsonResponse({"detail": "unknown action"}, status=400)


def _geo_save(body, org):
    """Store a real map position/boundary for a SECTION (Facility) or the whole
    FARM (Organization). The area is COMPUTED from the drawn geometry — never
    accepted as an invented number (docs/22)."""
    from django.http import JsonResponse

    from apps.farm import ui

    boundary = body.get("boundary") or {}
    lat, lng = body.get("lat"), body.get("lng")
    if boundary and (
        not isinstance(boundary, dict) or boundary.get("type") not in ("Polygon", "MultiPolygon")
    ):
        return JsonResponse({"detail": "boundary must be GeoJSON Polygon/MultiPolygon"}, status=400)
    centroid = ui.geom_centroid(boundary) if boundary else None

    def _apply(obj):
        if boundary:
            obj.boundary = boundary
            obj.area_hectares = ui.polygon_area_hectares(boundary)
        if lat is not None:
            obj.latitude = round(float(lat), 6)
        elif centroid:
            obj.latitude = centroid[0]
        if lng is not None:
            obj.longitude = round(float(lng), 6)
        elif centroid:
            obj.longitude = centroid[1]
        obj.save()

    # Whole-farm outline.
    if body.get("organization_id") == org.id:
        _apply(org)
        return JsonResponse(
            {
                "ok": True,
                "target": "farm",
                "area_hectares": str(org.area_hectares),
                "lat": org.latitude,
                "lng": org.longitude,
            }
        )

    # A section / parcel.
    facility = Facility.objects.filter(id=body.get("facility_id"), organization=org).first()
    if facility is None:
        return JsonResponse({"detail": "parcel not found"}, status=404)
    _apply(facility)
    return JsonResponse(
        {
            "ok": True,
            "target": "section",
            "area_hectares": str(facility.area_hectares),
            "lat": facility.latitude,
            "lng": facility.longitude,
        }
    )


def _geo_clear(body, org):
    """Clear stored geometry from a SECTION or the FARM. The record is KEPT
    (never removed from the tables); only the drawn shape/position is cleared."""
    from django.http import JsonResponse

    if body.get("organization_id") == org.id:
        org.boundary = {}
        org.area_hectares = None
        org.latitude = None
        org.longitude = None
        org.save()
        return JsonResponse({"ok": True, "target": "farm", "cleared": True})

    facility = Facility.objects.filter(id=body.get("facility_id"), organization=org).first()
    if facility is None:
        return JsonResponse({"detail": "parcel not found"}, status=404)
    facility.boundary = {}
    facility.area_hectares = None
    facility.latitude = None
    facility.longitude = None
    facility.save()
    return JsonResponse({"ok": True, "target": "section", "cleared": True})


def _sensor_clear_pos(body, org):
    """Remove a sensor's map pin (clear its coordinates). The sensor record is
    KEPT; only the pin/position is cleared."""
    from django.http import JsonResponse

    from apps.sensors.models import Sensor

    sensor = Sensor.objects.filter(id=body.get("sensor_id"), organization=org).first()
    if sensor is None:
        return JsonResponse({"detail": "sensor not found"}, status=404)
    sensor.location_lat = None
    sensor.location_lng = None
    sensor.save()
    return JsonResponse({"ok": True, "target": "sensor", "cleared": True})


@_kernel_console_only
def people_registry(request: HttpRequest) -> HttpResponse:
    """People registry (persona master) + role catalog."""
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    from apps.directory.models import Personnel
    from apps.farm.forms import PersonnelForm, RoleForm

    org, memberships = _scope_org(request, user)
    if org is None:
        raise Http404

    error = ""
    if request.method == "POST":
        if not access.can(user, "tenant.people.manage", org):
            raise Http404
        action = request.POST.get("action", "")
        if action == "person_update":
            obj = _scoped(Personnel, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            form = PersonnelForm(request.POST)
            if form.is_valid():
                obj.full_name = form.cleaned_data["full_name"]
                obj.employee_code = form.cleaned_data["employee_code"]
                obj.role = form.cleaned_data["role"]
                obj.phone = form.cleaned_data["phone"]
                obj.email = form.cleaned_data["email"]
                obj.save()
                _audit_action(user, org, "person_update", obj, {"name": obj.full_name})
                return _detour_return(request, obj, "person") or _back(request, org)
            error = "Please fix the person form."
        elif action == "person_delete":
            obj = _scoped(Personnel, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            _soft_delete(user, org, obj, "person_delete", request.POST.get("reason", ""))
            return _back(request, org)
        elif action == "role_create":
            form = RoleForm(request.POST)
            if form.is_valid():
                obj = PersonRole.objects.create(**form.cleaned_data)
                _audit_action(user, org, "role_create", obj, {"name": obj.name})
                return _detour_return(request, obj, "role") or _back(request, org)
            error = "Please fix the role form."
        elif action == "role_update":
            obj = _catalog_ref(PersonRole, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            form = RoleForm(request.POST, instance=obj)
            if form.is_valid():
                obj = form.save()
                _audit_action(user, org, "role_update", obj, {"name": obj.name})
                return _detour_return(request, obj, "role") or _back(request, org)
            error = "Please fix the role form."
        elif action == "role_delete":
            obj = _catalog_ref(PersonRole, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            _audit_action(user, org, "role_delete", obj, {"name": obj.name})
            obj.delete()
            return _back(request, org)
        else:
            form = PersonnelForm(request.POST)
            if form.is_valid():
                obj = Personnel.objects.create(
                    tenant=org.tenant,
                    organization=org,
                    full_name=form.cleaned_data["full_name"],
                    employee_code=form.cleaned_data["employee_code"],
                    role=form.cleaned_data["role"],
                    phone=form.cleaned_data["phone"],
                    email=form.cleaned_data["email"],
                )
                _audit_action(user, org, "person_create", obj, {"name": obj.full_name})
                return _detour_return(request, obj, "person") or _back(request, org)
            error = "Please fix the person form."

    edit_obj = _scoped(Personnel, org, request.GET.get("edit", ""))
    delete_obj = _scoped(Personnel, org, request.GET.get("delete", ""))
    edit_role = _catalog_ref(PersonRole, request.GET.get("edit_role", ""))
    delete_role = _catalog_ref(PersonRole, request.GET.get("delete_role", ""))
    form = PersonnelForm()
    edit_form = (
        PersonnelForm(
            initial={
                "full_name": edit_obj.full_name,
                "employee_code": edit_obj.employee_code,
                "role": edit_obj.role,
                "phone": edit_obj.phone,
                "email": edit_obj.email,
            }
        )
        if edit_obj
        else None
    )
    pick_notice = _detour_apply(request, edit_form or form)
    return _render(
        request,
        "farm/people.html",
        {
            "user": user,
            "nav": "people",
            "org": org,
            "farms": [{"organization": m.organization} for m in memberships],
            "people": Personnel.objects.filter(organization=org, is_active=True).select_related(
                "role", "user"
            ),
            "roles": PersonRole.objects.all(),
            "form": form,
            "pick_notice": pick_notice,
            "detour_back": request.session.get("form_detour") is not None,
            "role_form": RoleForm(
                initial=(
                    {
                        "code": edit_role.code,
                        "name": edit_role.name,
                        "description": edit_role.description,
                    }
                    if edit_role
                    else None
                )
            ),
            "role_edit": edit_role,
            "role_delete_obj": delete_role,
            "error": error,
            "edit_obj": edit_obj,
            "delete_obj": delete_obj,
            "edit_form": edit_form,
        },
    )


@_kernel_console_only
def resources_registry(request: HttpRequest) -> HttpResponse:
    """Resource registry: machinery, irrigation, vehicles, storage, sensors."""
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    from apps.directory.models import Resource
    from apps.farm.forms import ResourceForm

    org, memberships = _scope_org(request, user)
    if org is None:
        raise Http404

    error = ""
    form = ResourceForm(organization=org)
    if request.method == "POST":
        if not access.can(user, "farm.resources.manage", org):
            raise Http404
        action = request.POST.get("action", "")
        if action == "resource_update":
            obj = _scoped(Resource, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            form = ResourceForm(request.POST, organization=org)
            if form.is_valid():
                obj.name = form.cleaned_data["name"]
                obj.code = form.cleaned_data["code"]
                obj.category = form.cleaned_data["category"] or "other"
                obj.status = form.cleaned_data["status"] or "available"
                obj.facility = form.cleaned_data["facility"]
                obj.notes = form.cleaned_data["notes"]
                obj.save()
                _audit_action(user, org, "resource_update", obj, {"name": obj.name})
                return _back(request, org)
            error = "Please fix the resource form."
        elif action == "resource_delete":
            obj = _scoped(Resource, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            _soft_delete(user, org, obj, "resource_delete", request.POST.get("reason", ""))
            return _back(request, org)
        else:
            form = ResourceForm(request.POST, organization=org)
            if form.is_valid():
                Resource.objects.create(
                    tenant=org.tenant,
                    organization=org,
                    name=form.cleaned_data["name"],
                    code=form.cleaned_data["code"],
                    category=form.cleaned_data["category"] or "other",
                    status=form.cleaned_data["status"] or "available",
                    facility=form.cleaned_data["facility"],
                    notes=form.cleaned_data["notes"],
                )
                return _back(request, org)
            error = "Please fix the resource form."

    edit_obj = _scoped(Resource, org, request.GET.get("edit", ""))
    delete_obj = _scoped(Resource, org, request.GET.get("delete", ""))
    edit_form = (
        ResourceForm(
            organization=org,
            initial={
                "name": edit_obj.name,
                "code": edit_obj.code,
                "category": edit_obj.category,
                "status": edit_obj.status,
                "facility": edit_obj.facility,
                "notes": edit_obj.notes,
            },
        )
        if edit_obj
        else None
    )
    if not (error and form.is_bound):
        form = ResourceForm(organization=org)
    pick_notice = _detour_apply(request, edit_form or form)
    return _render(
        request,
        "farm/resources.html",
        {
            "user": user,
            "nav": "resources",
            "org": org,
            "farms": [{"organization": m.organization} for m in memberships],
            "resources": Resource.objects.filter(organization=org, is_active=True).select_related(
                "facility"
            ),
            "form": form,
            "pick_notice": pick_notice,
            "error": error,
            "edit_obj": edit_obj,
            "delete_obj": delete_obj,
            "edit_form": edit_form,
        },
    )


@_kernel_console_only
def sensors_registry(request: HttpRequest) -> HttpResponse:
    """Sensor registry: place devices on sections, view live readings.

    Registration issues the device push token ONCE (shown once, hash-only in
    the DB). Readings come from real device captures — nothing simulated.
    """
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    from apps.farm.forms import SensorForm
    from apps.sensors import services as sensor_services
    from apps.sensors.models import Sensor
    from apps.sensors.services import SensorError

    org, memberships = _scope_org(request, user)
    if org is None:
        raise Http404

    error = ""
    new_token = request.session.pop("sensor_device_token", None)
    form = SensorForm(organization=org)
    if request.method == "POST":
        if not access.can(user, "farm.sensors.manage", org):
            raise Http404
        action = request.POST.get("action", "")
        if action == "sensor_update":
            obj = _scoped(Sensor, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            from apps.farm.forms import SensorEditForm

            form = SensorEditForm(request.POST, organization=org)
            if form.is_valid():
                obj.name = form.cleaned_data["name"]
                obj.facility = form.cleaned_data["facility"]
                obj.status = form.cleaned_data["status"]
                obj.save()
                _audit_action(user, org, "sensor_update", obj, {"name": obj.name})
                return _back(request, org)
            error = "Please fix the sensor form."
        elif action == "sensor_delete":
            obj = _scoped(Sensor, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            _soft_delete(user, org, obj, "sensor_delete", request.POST.get("reason", ""))
            return _back(request, org)
        elif action == "metric_create":
            from apps.farm.forms import SensorTypeForm

            mform = SensorTypeForm(request.POST)
            if mform.is_valid():
                obj = mform.save()
                _audit_action(user, org, "metric_create", obj, {"name": obj.name})
                return _detour_return(request, obj, "metric") or _back(request, org)
            error = "Please fix the metric form."
        elif action == "metric_update":
            from apps.farm.forms import SensorTypeForm
            from apps.sensors.models import SensorType

            obj = _catalog_ref(SensorType, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            mform = SensorTypeForm(request.POST, instance=obj)
            if mform.is_valid():
                obj = mform.save()
                _audit_action(user, org, "metric_update", obj, {"name": obj.name})
                return _detour_return(request, obj, "metric") or _back(request, org)
            error = "Please fix the metric form."
        elif action == "metric_delete":
            from django.db.models import ProtectedError

            from apps.sensors.models import SensorType

            obj = _catalog_ref(SensorType, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            try:
                obj.delete()
            except ProtectedError:
                error = "This metric is referenced by registered sensors and cannot be removed."
            else:
                _audit_action(user, org, "metric_delete", obj, {"name": obj.name})
                return _back(request, org)
        else:
            form = SensorForm(request.POST, organization=org)
            if form.is_valid():
                facility = form.cleaned_data.get("facility")
                try:
                    _, token = sensor_services.register_sensor(
                        tenant=org.tenant,
                        organization=org,
                        external_id=form.cleaned_data["external_id"],
                        name=form.cleaned_data["name"],
                        sensor_type_code=form.cleaned_data["sensor_type"],
                        facility_id=facility.id if facility else None,
                    )
                    request.session["sensor_device_token"] = token
                    return _back(request, org)
                except SensorError as exc:
                    error = str(exc)
            else:
                error = "Please fix the sensor form."

    sensors = []
    for s in Sensor.objects.filter(organization=org, is_active=True).select_related(
        "sensor_type", "facility"
    ):
        latest_map = {}
        for r in s.readings.order_by("metric", "-ts"):
            latest_map.setdefault(r.metric, r)
        sensors.append({"sensor": s, "latest": latest_map})

    from apps.farm.forms import SensorEditForm, SensorTypeForm
    from apps.sensors.models import SensorType

    edit_obj = _scoped(Sensor, org, request.GET.get("edit", ""))
    delete_obj = _scoped(Sensor, org, request.GET.get("delete", ""))

    def _metric_by_ref(ref: str):
        """A metric reference is its PK or its metric_key (the form's value)."""
        ref = (ref or "").strip()
        if not ref:
            return None
        if ref.isdigit():
            obj = SensorType.objects.filter(pk=int(ref)).first()
            if obj is not None:
                return obj
        return SensorType.objects.filter(metric_key=ref).first()

    metric_edit = _metric_by_ref(request.GET.get("edit_metric", ""))
    metric_delete = _metric_by_ref(request.GET.get("delete_metric", ""))
    edit_form = (
        SensorEditForm(
            organization=org,
            initial={
                "name": edit_obj.name,
                "facility": edit_obj.facility,
                "status": edit_obj.status,
            },
        )
        if edit_obj
        else None
    )
    if not (error and form.is_bound):
        form = SensorForm(organization=org)
    pick_notice = _detour_apply(request, edit_form or form)
    return _render(
        request,
        "farm/sensors.html",
        {
            "user": user,
            "nav": "sensors",
            "org": org,
            "farms": [{"organization": m.organization} for m in memberships],
            "sensors": sensors,
            "form": form,
            "pick_notice": pick_notice,
            "detour_back": request.session.get("form_detour") is not None,
            "metric_form": (
                SensorTypeForm(instance=metric_edit) if metric_edit else SensorTypeForm()
            ),
            "metric_edit": metric_edit,
            "metric_delete_obj": metric_delete,
            "metrics": SensorType.objects.all(),
            "error": error,
            "new_token": new_token,
            "edit_obj": edit_obj,
            "delete_obj": delete_obj,
            "edit_form": edit_form,
        },
    )


@_kernel_console_only
def sensor_readings_json(request: HttpRequest, sensor_id: str) -> HttpResponse:
    """Recent readings for the sensor read-modal (session-auth, org-scoped)."""
    from django.http import JsonResponse

    user = _current_user(request)
    if user is None:
        return JsonResponse({"detail": "auth required"}, status=401)
    org, _ = _scope_org(request, user)
    from apps.sensors.models import Sensor, SensorReading

    s = Sensor.objects.filter(id=sensor_id, organization=org).first()
    if s is None:
        return JsonResponse({"detail": "sensor not found"}, status=404)
    qs = SensorReading.objects.filter(sensor=s).order_by("-ts")
    if request.GET.get("metric"):
        qs = qs.filter(metric=request.GET["metric"])
    try:
        limit = min(max(int(request.GET.get("limit", 50)), 1), 1000)
    except ValueError:
        limit = 50
    rows = [
        {"metric": r.metric, "value": r.value, "ts": r.ts.isoformat(), "quality": r.quality}
        for r in qs[:limit]
    ]
    return JsonResponse({"sensor": s.external_id, "name": s.name, "readings": rows})


# --- SYS ADMIN tenant wizard (WS-PROD) --------------------------------------


def sysadmin_wizard_redirect(request: HttpRequest) -> HttpResponse:
    """Old URL — the company wizard lives in SomaNetworkCore now (DEC-L29)."""
    return redirect("core-wizard", permanent=True)


def sysadmin_wizard(request: HttpRequest) -> HttpResponse:
    """Tenant creation / re-edit wizard — the company-driven provisioning flow.

    RUC + company data (live SRI lookup) → industry → vertical details (multi-crop,
    cannabis license types, THC thresholds) → modules + features → users → save
    (provisioning runs). No dead ends: typed values survive every navigation and
    lookup detour; everything is editable after creation (the wizard reopens with
    the CURRENT values and re-provisions idempotently, audited).
    """
    from django.http import HttpResponse as _HttpResponse

    from apps.agri.crop_packs import CANNABIS_SEGMENTS, CROP_SYSTEMS
    from apps.core.features import FEATURE_MEANING
    from apps.core.provisioning import ProvisioningError, provision_company
    from apps.directory.capability import license_requirements
    from apps.directory.verticals import VERTICALS
    from apps.farm import wizard

    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    if not access.can(user, "platform.company.create"):
        return _HttpResponse("SYS ADMIN only — this wizard provisions whole tenants.", status=403)

    state = request.session.get(wizard.SESSION_KEY)
    if not isinstance(state, dict):
        state = wizard.empty_state()

    org_id = (request.GET.get("org") or "").strip()
    if org_id:
        org = Organization.objects.filter(id=org_id).first()
        if org is not None:
            state = wizard.state_from_org(org)  # reopen with the CURRENT values
            request.session[wizard.SESSION_KEY] = state

    error = ""
    report = None
    lookup_message = ""
    lookup_facts: list[tuple[str, str]] = []
    goto = "company"

    if request.method == "POST":
        goto = (request.POST.get("goto") or "company").strip() or "company"
        state = wizard.merge_post(state, request.POST)
        request.session[wizard.SESSION_KEY] = state
        action = (request.POST.get("action") or "").strip()
        if action == "lookup_ruc":
            state, lookup_message, lookup_facts = wizard.lookup_ruc(state)
            request.session[wizard.SESSION_KEY] = state
        elif (request.POST.get("save") or "").strip():
            try:
                spec = wizard.build_spec(state, actor=f"user:{user.username}")
                result = provision_company(spec)
            except (ProvisioningError, ValueError) as exc:
                error = str(exc)  # nothing provisioned — typed values stay below
            else:
                invite = result.invite
                report = {
                    "title": "PROVISIONED" if result.created else "RE-PROVISIONED (idempotent)",
                    "legal_name": result.organization.legal_name or result.organization.name,
                    "ruc": result.organization.ruc,
                    "tenant": f"{result.tenant.name} ({result.tenant.slug})",
                    "changes": list(result.changes),
                    "owner": result.owner.username if result.owner is not None else "",
                    "invite_mode": invite.mode if invite is not None else "",
                    "invite_detail": (
                        invite.detail
                        if invite is not None
                        else "no new user was created — no credential hand-off"
                    ),
                    "invite_error": invite.error if invite is not None else "",
                    "delivery_policy": (
                        "Credential delivery: real SMTP when SOMA_SMTP_* is configured; console "
                        "fallback when not (documented, OI-1); a configured-but-failing relay "
                        "FAILS CLOSED — success is never faked."
                    ),
                }
                state = wizard.state_from_org(result.organization)
                request.session[wizard.SESSION_KEY] = state

    segment_labels = {
        "hemp": "Hemp — fiber / grain / CBD chains (hmp_*)",
        "medicinal": "Medicinal — controlled environment (can_*)",
        "adult_use": "Adult-use — controlled environment (can_*)",
    }
    thc_defaults = {"hemp": "0.3", "medicinal": "1.0", "adult_use": "1.0"}
    ctx = {
        "user": user,
        "nav": "wizard",
        "goto": goto,
        "state": state,
        "verticals": VERTICALS,
        "crop_options": [
            {"key": key, "name": CROP_SYSTEMS[key].name}
            for key in wizard.WIZARD_CROPS
            if key in CROP_SYSTEMS
        ],
        "segment_options": [
            {
                "key": segment,
                "label": segment_labels.get(segment, segment),
                "checked": segment in (state.get("segments") or []),
            }
            for segment in CANNABIS_SEGMENTS
        ],
        "license_rows": wizard.license_rows(state),
        "thc_rows": [
            {
                "segment": segment,
                "label": segment_labels.get(segment, segment),
                "value": (state.get("thc") or {}).get(segment, ""),
                "default": thc_defaults.get(segment, ""),
            }
            for segment in CANNABIS_SEGMENTS
        ],
        "feature_rows": [
            {
                "key": key,
                "name": key.upper(),
                "meaning": FEATURE_MEANING[key],
                "enabled": bool((state.get("features") or {}).get(key)),
            }
            for key in wizard.WIZARD_FEATURES
        ],
        "capability_rows": license_requirements(crop_key="cannabis"),
        "lookup_message": lookup_message,
        "lookup_facts": lookup_facts,
        "error": error,
        "report": report,
    }
    return _render(request, "farm/sysadmin_wizard.html", ctx)
