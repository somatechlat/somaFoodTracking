# SPDX-License-Identifier: Apache-2.0
"""Sensor write path: registration (issue device token once) + reading capture."""
from __future__ import annotations

from datetime import UTC, datetime

from django.db import transaction
from django.utils import timezone

from apps.core.models import Tenant
from apps.directory.models import Facility, Organization
from apps.sensors.models import Sensor, SensorReading, SensorType


class SensorError(ValueError):
    """Raised for invalid sensor / reading input (mapped to 4xx by the API)."""


def _aware(ts) -> datetime:
    if ts is None:
        return timezone.now()
    if isinstance(ts, datetime):
        return ts if timezone.is_aware(ts) else timezone.make_aware(ts, UTC)
    try:
        parsed = datetime.fromisoformat(str(ts))
    except ValueError as exc:
        raise SensorError("ts must be ISO-8601") from exc
    return parsed if timezone.is_aware(parsed) else timezone.make_aware(parsed, UTC)


def _hash_token(token: str) -> str:
    from django.contrib.auth.hashers import make_password

    return make_password(token)


def verify_token(sensor: Sensor, token: str) -> bool:
    """Constant-time check of a presented device token against the stored hash."""
    from django.contrib.auth.hashers import check_password

    if not token or not sensor.auth_token_hash:
        return False
    return check_password(token, sensor.auth_token_hash)


def register_sensor(
    *,
    tenant: Tenant,
    organization: Organization,
    external_id: str,
    name: str,
    sensor_type_code: str,
    unit: str = "",
    facility_id: str | None = None,
    location_lat=None,
    location_lng=None,
    metadata: dict | None = None,
) -> tuple[Sensor, str]:
    """Create a sensor and issue its device push token (returned ONCE)."""
    from secrets import token_urlsafe

    if Sensor.objects.filter(external_id=external_id).exists():
        raise SensorError("external_id already registered")
    from django.db.models import Q

    stype = SensorType.objects.filter(
        Q(code=sensor_type_code) | Q(metric_key=sensor_type_code), is_active=True
    ).first()
    if stype is None:
        raise SensorError(f"unknown sensor_type '{sensor_type_code}'")
    facility = None
    if facility_id:
        facility = Facility.objects.filter(id=facility_id, organization=organization).first()
        if facility is None:
            raise SensorError("facility not found in this organization")
    token = f"sft_{token_urlsafe(24)}"
    sensor = Sensor.objects.create(
        tenant=tenant,
        organization=organization,
        facility=facility,
        external_id=external_id,
        name=name,
        sensor_type=stype,
        unit=unit or stype.unit,
        location_lat=location_lat,
        location_lng=location_lng,
        metadata=metadata or {},
        auth_token_hash=_hash_token(token),
    )
    return sensor, token


@transaction.atomic
def store_reading(
    *, sensor: Sensor, values: dict, ts=None, quality: str = SensorReading.QUALITY_OK
) -> list[SensorReading]:
    """Record one observation row per metric; advances last_seen_at."""
    if not isinstance(values, dict) or not values:
        raise SensorError("values must be a non-empty {metric: number} map")
    if quality not in {
        SensorReading.QUALITY_OK,
        SensorReading.QUALITY_SUSPECT,
        SensorReading.QUALITY_BAD,
    }:
        raise SensorError("quality must be ok|suspect|bad")
    moment = _aware(ts)
    rows: list[SensorReading] = []
    for metric, value in values.items():
        if not isinstance(metric, str) or not metric:
            raise SensorError("metric keys must be non-empty strings")
        try:
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise SensorError(f"value for '{metric}' must be numeric") from exc
        rows.append(
            SensorReading(
                tenant=sensor.tenant,
                sensor=sensor,
                ts=moment,
                metric=metric,
                value=number,
                quality=quality,
            )
        )
    SensorReading.objects.bulk_create(rows)
    sensor.last_seen_at = timezone.now()
    sensor.save(update_fields=["last_seen_at"])
    return rows


def rotate_token(*, sensor: Sensor) -> str:
    """Issue a new device token (returned ONCE); the old token stops working."""
    from secrets import token_urlsafe

    token = f"sft_{token_urlsafe(24)}"
    sensor.auth_token_hash = _hash_token(token)
    sensor.save(update_fields=["auth_token_hash"])
    return token
