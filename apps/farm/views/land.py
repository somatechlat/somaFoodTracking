# SPDX-License-Identifier: Apache-2.0
"""Land & map registry views: sectors, parcels and real map geometry actions."""
from __future__ import annotations

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect

from apps.core import access
from apps.directory.area_types import AREA_TYPES, area_type_info
from apps.directory.models import Facility
from apps.portal.console import (
    current_console_user as _current_user,
)
from apps.portal.console import (
    render_console as _render,
)

from ._common import (
    _audit_action,
    _back,
    _kernel_console_only,
    _scope_org,
    _scoped,
    _soft_delete,
)
from .detour import _detour_apply, _detour_return


@_kernel_console_only
def parcels(request: HttpRequest) -> HttpResponse:
    """Parcel registry lives on the Land & Map page (real Leaflet map).

    This route is kept as a compatibility redirect — the old schematic page
    drew invented geometry, which the reality rule forbids. The map shows only
    stored coordinates (docs/22).
    """
    return redirect("farm-land")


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
