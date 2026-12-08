# SPDX-License-Identifier: Apache-2.0
"""Sensor capture + query API (SomaFood native).

Device push (``POST /api/v1/sensors/{external_id}/readings``) authenticates with
the sensor's own device token (``Authorization: Bearer <token>``) so field
gateways need no user account. Provisioning + query use the standard machine
scopes (``sensors:write`` / ``sensors:read``) or a signed-in session. Errors
follow RFC 9457 problem+json (SFT-07 §5).
"""
from __future__ import annotations

from datetime import UTC

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.api import resolve_tenant
from apps.identity.permissions import (
    SCOPE_SENSORS_READ,
    SCOPE_SENSORS_WRITE,
    ScopePermission,
)
from apps.sensors import services
from apps.sensors.models import Sensor, SensorReading
from apps.sensors.services import SensorError, verify_token


def _problem(
    code: str, title: str, status_code: int, detail: str = "", errors: list | None = None
) -> Response:
    return Response(
        {
            "type": f"https://somafoodtracking.problems/{code}",
            "title": title,
            "status": status_code,
            "detail": detail,
            "errors": errors or [],
        },
        status=status_code,
        content_type="application/problem+json",
    )


def _sensor_payload(s: Sensor) -> dict:
    return {
        "id": s.id,
        "external_id": s.external_id,
        "name": s.name,
        "sensor_type": s.sensor_type.metric_key,
        "unit": s.unit,
        "status": s.status,
        "organization_id": s.organization_id,
        "facility_id": s.facility_id,
        "location_lat": float(s.location_lat) if s.location_lat is not None else None,
        "location_lng": float(s.location_lng) if s.location_lng is not None else None,
        "last_seen_at": s.last_seen_at.isoformat() if s.last_seen_at else None,
        "is_online": s.is_online,
        "metadata": s.metadata,
    }


def _reading_payload(r: SensorReading) -> dict:
    return {"metric": r.metric, "value": r.value, "ts": r.ts.isoformat(), "quality": r.quality}


class SensorListCreateView(APIView):
    permission_classes = [IsAuthenticated, ScopePermission]
    required_scope = SCOPE_SENSORS_WRITE

    def initial(self, request, *args, **kwargs):
        self.required_scope = SCOPE_SENSORS_READ if request.method == "GET" else SCOPE_SENSORS_WRITE
        super().initial(request, *args, **kwargs)

    @extend_schema(summary="List sensors (filter by organization/facility/type/status)")
    def get(self, request: Request) -> Response:
        tenant = resolve_tenant(request)
        qs = Sensor.objects.filter(tenant=tenant).select_related("sensor_type")
        org_id = request.query_params.get("organization_id")
        if org_id:
            qs = qs.filter(organization_id=org_id)
        if request.query_params.get("facility_id"):
            qs = qs.filter(facility_id=request.query_params["facility_id"])
        if request.query_params.get("sensor_type"):
            qs = qs.filter(sensor_type__metric_key=request.query_params["sensor_type"])
        if request.query_params.get("status"):
            qs = qs.filter(status=request.query_params["status"])
        return Response([_sensor_payload(s) for s in qs])

    @extend_schema(summary="Register a sensor (returns the device token ONCE)")
    def post(self, request: Request) -> Response:
        from apps.directory.models import Organization

        tenant = resolve_tenant(request)
        if tenant is None:
            return _problem(
                "tenant-required",
                "Tenant could not be resolved",
                400,
                "Provide the X-Tenant header when more than one tenant exists.",
            )
        data = request.data
        if not isinstance(data, dict):
            return _problem(
                "bad-payload", "Invalid payload", 422, "The body must be a JSON object."
            )
        required = ("external_id", "name", "sensor_type", "organization_id")
        missing = [k for k in required if not data.get(k)]
        if missing:
            return _problem(
                "missing-fields", "Missing fields", 422, errors=[{"field": f} for f in missing]
            )
        org = get_object_or_404(Organization, id=data["organization_id"], tenant=tenant)
        try:
            sensor, token = services.register_sensor(
                tenant=tenant,
                organization=org,
                external_id=data["external_id"],
                name=data["name"],
                sensor_type_code=data["sensor_type"],
                unit=data.get("unit", ""),
                facility_id=data.get("facility_id"),
                location_lat=data.get("location_lat"),
                location_lng=data.get("location_lng"),
                metadata=data.get("metadata"),
            )
        except SensorError as exc:
            return _problem("invalid-sensor", "Invalid sensor", 422, str(exc))
        return Response(
            {"sensor": _sensor_payload(sensor), "device_token": token},
            status=status.HTTP_201_CREATED,
        )


class SensorDetailView(APIView):
    permission_classes = [IsAuthenticated, ScopePermission]
    required_scope = SCOPE_SENSORS_READ

    def initial(self, request, *args, **kwargs):
        self.required_scope = SCOPE_SENSORS_READ if request.method == "GET" else SCOPE_SENSORS_WRITE
        super().initial(request, *args, **kwargs)

    @extend_schema(summary="Sensor detail")
    def get(self, request: Request, external_id: str) -> Response:
        tenant = resolve_tenant(request)
        s = get_object_or_404(Sensor, external_id=external_id, tenant=tenant)
        return Response(_sensor_payload(s))

    @extend_schema(summary="Rotate the device token (returns the new token ONCE)")
    def post(self, request: Request, external_id: str) -> Response:
        tenant = resolve_tenant(request)
        s = get_object_or_404(Sensor, external_id=external_id, tenant=tenant)
        return Response(
            {"external_id": s.external_id, "device_token": services.rotate_token(sensor=s)}
        )


class ReadingView(APIView):
    """``GET``  …/readings?from&to&metric&limit  — query (scope/session).
    ``POST`` …/readings                          — device push (device token)."""

    required_scope = SCOPE_SENSORS_READ

    def initialize_request(self, request, *args, **kwargs):
        self._method = request.method  # get_authenticators runs before self.request binds
        return super().initialize_request(request, *args, **kwargs)

    def get_authenticators(self):
        if getattr(self, "_method", "") == "POST":
            return []  # device token is checked inline
        return super().get_authenticators()

    def get_permissions(self):
        if self.request.method == "POST":
            return []  # device push: token = credential
        return [IsAuthenticated(), ScopePermission()]

    @extend_schema(summary="Push a reading (Authorization: Bearer <device token>)")
    def post(self, request: Request, external_id: str) -> Response:
        auth = request.headers.get("Authorization", "")
        token = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
        s = Sensor.objects.filter(external_id=external_id, is_active=True).first()
        if s is None:
            return _problem("unknown-sensor", "Unknown sensor", 404)
        if not verify_token(s, token):
            return _problem("bad-token", "Invalid device token", 401)
        data = request.data
        if not isinstance(data, dict):
            return _problem(
                "bad-payload", "Invalid payload", 422, "The body must be a JSON object."
            )
        values = data.get("values")
        if not isinstance(values, dict) or not values:
            return _problem(
                "bad-payload",
                "Invalid payload",
                422,
                "values must be a non-empty {metric: number} map",
            )
        try:
            rows = services.store_reading(
                sensor=s,
                values=values,
                ts=data.get("ts"),
                quality=data.get("quality", SensorReading.QUALITY_OK),
            )
        except SensorError as exc:
            return _problem("bad-payload", "Invalid payload", 422, str(exc))
        return Response(
            {
                "sensor": s.external_id,
                "count": len(rows),
                "stored": [_reading_payload(r) for r in rows],
            },
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(summary="Query readings (from/to/metric/limit, newest first)")
    def get(self, request: Request, external_id: str) -> Response:
        tenant = resolve_tenant(request)
        s = get_object_or_404(Sensor, external_id=external_id, tenant=tenant)
        qs = SensorReading.objects.filter(sensor=s)
        if request.query_params.get("metric"):
            qs = qs.filter(metric=request.query_params["metric"])
        if request.query_params.get("from"):
            qs = qs.filter(ts__gte=_aware(request.query_params["from"]))
        if request.query_params.get("to"):
            qs = qs.filter(ts__lte=_aware(request.query_params["to"]))
        limit = min(max(int(request.query_params.get("limit", 100)), 1), 10000)
        return Response(
            {"sensor": s.external_id, "readings": [_reading_payload(r) for r in qs[:limit]]}
        )


class ReadingLatestView(APIView):
    permission_classes = [IsAuthenticated, ScopePermission]
    required_scope = SCOPE_SENSORS_READ

    @extend_schema(summary="Latest value per metric")
    def get(self, request: Request, external_id: str) -> Response:
        tenant = resolve_tenant(request)
        s = get_object_or_404(Sensor, external_id=external_id, tenant=tenant)
        latest = []
        for metric in s.readings.values_list("metric", flat=True).distinct():
            r = s.readings.filter(metric=metric).order_by("-ts").first()
            if r:
                latest.append({"metric": metric, **_reading_payload(r)})
        return Response({"sensor": s.external_id, "latest": latest})


def _aware(value):
    from datetime import datetime

    from django.utils import timezone

    try:
        dt = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return dt if timezone.is_aware(dt) else timezone.make_aware(dt, UTC)
