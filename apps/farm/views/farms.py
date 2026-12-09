# SPDX-License-Identifier: Apache-2.0
"""Farm registry: the Farms screen + per-farm detail."""
from __future__ import annotations

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect

from apps.core import access
from apps.directory.models import Facility, Organization
from apps.farm.models import Crop, FarmMembership
from apps.farm.services import activity_counts
from apps.portal.console import (
    current_console_user as _current_user,
)
from apps.portal.console import (
    render_console as _render,
)

from ._common import _kernel_console_only, _membership_or_none, _scoped_orgs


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
