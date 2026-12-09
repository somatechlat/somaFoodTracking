# SPDX-License-Identifier: Apache-2.0
"""Crop views: registry cards, create form and crop detail timeline."""
from __future__ import annotations

from datetime import date
from typing import cast
from uuid import uuid4

from django.forms import ModelChoiceField
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect

from apps.core import access
from apps.directory.models import Facility, Organization, Personnel, Sector
from apps.farm.forms import ActivityForm, CropForm
from apps.farm.models import Crop
from apps.farm.services import (
    FarmPermissionError,
    activity_counts,
    create_crop,
    log_activity,
    membership_for,
)
from apps.portal.console import (
    current_console_user as _current_user,
)
from apps.portal.console import (
    render_console as _render,
)
from apps.traceability.models import Event, EventLot

from ._common import (
    _audit_action,
    _back,
    _kernel_console_only,
    _scope_org,
    _scoped,
    _soft_delete,
)
from .detour import _detour_apply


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
