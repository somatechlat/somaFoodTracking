# SPDX-License-Identifier: Apache-2.0
"""Farm console views — multi-farm, multi-user crop lifecycle (session auth).

Access model: every view checks the user's `FarmMembership` for the farm in the
URL. Managers/owners create crops and fields; workers log activities; viewers
read. All activity writes real CTE events (farm.services).
"""
from __future__ import annotations

from datetime import date

from django.contrib.auth.hashers import check_password
from django.http import Http404, HttpRequest, HttpResponse
from uuid import uuid4

from django.shortcuts import redirect, render

from apps.directory.models import Facility, Organization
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
from apps.traceability.models import Event, EventLot


# --- session auth (password path for the console; OIDC lands at P2) ----------
from apps.core.ratelimit import (  # brute-force protection (SFT-09 §5)
    clear_login_attempts,
    login_blocked,
    record_failed_login,
)
from apps.portal.console import (  # noqa: E402 — shared console glue
    current_console_user as _current_user,
    render_console as _render,
)


def _client_ip(request: HttpRequest) -> str:
    """Best-effort client IP: first X-Forwarded-For hop, else REMOTE_ADDR."""
    forwarded = request.headers.get("X-Forwarded-For", "")
    return forwarded.split(",")[0].strip() or (request.META.get("REMOTE_ADDR") or "")


def farm_login(request: HttpRequest) -> HttpResponse:
    if _current_user(request) is not None:
        return redirect("farm-dashboard")
    form = LoginForm(request.POST or None)
    error = ""
    if request.method == "POST":
        # Brute-force protection (SFT-09 §5): lock the username+IP pair after
        # repeated failures; a successful login resets the window.
        username = (request.POST.get("username") or "").strip()
        ip = _client_ip(request)
        if login_blocked(username, ip):
            return _render(request, "farm/login.html", {
                "form": form, "user": None,
                "error": "Too many failed login attempts. Try again in a few minutes.",
            }, status=429)
        if form.is_valid():
            user = SomaUser.objects.filter(
                username=form.cleaned_data["username"], is_active=True).first()
            if user is not None and check_password(form.cleaned_data["password"], user.password):
                clear_login_attempts(username, ip)
                request.session.cycle_key()  # F-10: prevent session fixation
                request.session["farm_user_id"] = user.id
                return redirect("farm-dashboard")
            record_failed_login(username, ip)
            error = "Invalid username or password."
    return _render(request, "farm/login.html", {"form": form, "error": error, "user": None})


def farm_logout(request: HttpRequest) -> HttpResponse:
    request.session.pop("farm_user_id", None)
    return redirect("farm-login")


def _memberships(user: SomaUser):
    return (FarmMembership.objects.filter(user=user, organization__is_active=True)
            .select_related("organization"))


def _membership_or_none(user: SomaUser, org_id: str) -> FarmMembership | None:
    org = Organization.objects.filter(id=org_id, is_active=True).first()
    if org is None:
        return None
    return membership_for(user, org)


# --- views -------------------------------------------------------------------

def dashboard(request: HttpRequest) -> HttpResponse:
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    memberships = _memberships(user)
    farms = []
    for membership in memberships:
        farms.append({
            "organization": membership.organization,
            "role": membership.role,
            "crops": Crop.objects.filter(organization=membership.organization)
                                 .select_related("facility"),
            "members": FarmMembership.objects.filter(
                organization=membership.organization).select_related("user"),
        })
    return _render(request, "farm/dashboard.html",
                   {"user": user, "farms": farms, "nav": "farm"})


def farm_detail(request: HttpRequest, org_id: str) -> HttpResponse:
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    membership = _membership_or_none(user, org_id)
    if membership is None:
        raise Http404
    org = membership.organization
    crops = Crop.objects.filter(organization=org).select_related("facility")
    return _render(request, "farm/farm_detail.html", {
        "user": user, "org": org, "membership": membership,
        "crops": [{"crop": crop, "counts": activity_counts(crop)} for crop in crops],
        "fields": Facility.objects.filter(organization=org),
        "members": FarmMembership.objects.filter(organization=org).select_related("user"),
    })


def crop_create(request: HttpRequest, org_id: str) -> HttpResponse:
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    membership = _membership_or_none(user, org_id)
    if membership is None or not membership.can_manage:
        raise Http404
    org = membership.organization
    form = CropForm(request.POST or None)
    form.fields["facility"].queryset = Facility.objects.filter(organization=org)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            create_crop(
                tenant=org.tenant, user=user, organization=org,
                facility=data["facility"], crop_type=data["crop_type"],
                variety=data["variety"], lot_ref=data["lot_ref"],
                planting_date=data["planting_date"],
                quantity_planted=data["quantity_planted"] or 0,
                unit=data["unit"] or "kg",
                area_hectares=data["area_hectares"],
            )
        except FarmPermissionError as exc:
            return _render(request, "farm/crop_form.html",
                           {"form": form, "org": org, "error": str(exc), "user": user}, status=403)
        return redirect("farm-detail", org_id=org.id)
    return _render(request, "farm/crop_form.html", {"form": form, "org": org, "user": user})


def crop_detail(request: HttpRequest, crop_id: str) -> HttpResponse:
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    crop = Crop.objects.filter(id=crop_id).select_related(
        "organization", "facility", "lot").first()
    if crop is None:
        raise Http404
    membership = membership_for(user, crop.organization)
    if membership is None:
        raise Http404

    error = ""
    if request.method == "POST":
        form = ActivityForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                result = log_activity(
                    crop=crop, user=user, kind=data["kind"], when=data["when"],
                    product_name=data["product_name"], quantity=data["quantity"],
                    method=data["method"], water_source=data["water_source"],
                    water_quantity=data["water_quantity"], notes=data["notes"],
                    submission_id=data.get("submission_id", ""),
                )
                if result.get("already_logged"):
                    # F-20: duplicate submission — visible, not silent.
                    error = ("Already logged — this activity was recorded "
                             "earlier; the duplicate submission was ignored.")
                    form = ActivityForm(initial={"when": date.today(),
                                                 "submission_id": uuid4().hex})
                else:
                    return redirect("farm-crop", crop_id=crop.id)
            except (FarmPermissionError, ValueError) as exc:
                error = str(exc)
        else:
            error = "Please fix the form fields."
    else:
        form = ActivityForm(initial={"when": date.today(),
                                     "submission_id": uuid4().hex})

    # Timeline: CTE events touching this crop's lot, oldest first.
    event_ids = EventLot.objects.filter(lot=crop.lot).values_list("event_id", flat=True)
    events = Event.objects.filter(id__in=event_ids).order_by("occurred_at")
    return _render(request, "farm/crop_detail.html", {
        "user": user, "crop": crop, "membership": membership,
        "counts": activity_counts(crop), "events": events,
        "form": form, "error": error,
    })
