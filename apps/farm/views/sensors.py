# SPDX-License-Identifier: Apache-2.0
"""Sensor registry views: device placement, metrics and live readings."""
from __future__ import annotations

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect

from apps.core import access
from apps.portal.console import (
    current_console_user as _current_user,
)
from apps.portal.console import (
    render_console as _render,
)

from ._common import (
    _audit_action,
    _back,
    _catalog_ref,
    _kernel_console_only,
    _scope_org,
    _scoped,
    _soft_delete,
)
from .detour import _detour_apply, _detour_return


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
