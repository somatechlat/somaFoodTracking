# SPDX-License-Identifier: Apache-2.0
"""Incremental SomaFood → Voyant reading sync (VOYANT-INT-SOMAFOOD-1.0).

Groups captured readings into Voyant's bulk shape and pushes them. Registration
is idempotent (a device already in Voyant is refetched, never duplicated), and
Voyant upserts readings, so a retry is safe. The per-sensor watermark
(``Sensor.voyant_synced_at``) bounds each run. Only real captured rows are
sent — nothing synthesised.
"""
from __future__ import annotations

import logging
from collections import defaultdict

from django.utils import timezone

from apps.sensors.models import Sensor, SensorReading
from apps.sensors.voyant import VoyantClient

log = logging.getLogger(__name__)

CHUNK = 500


def _batch_rows(sensor: Sensor, readings) -> list[dict]:
    """Group a sensor's reading rows into Voyant's {values, ts} batch items."""
    by_ts: dict = defaultdict(dict)
    quality: dict = {}
    for r in readings:
        by_ts[r.ts.isoformat()][r.metric] = r.value
        quality[r.ts.isoformat()] = r.quality
    return [
        {"external_id": sensor.external_id, "ts": ts, "values": values, "quality": quality[ts]}
        for ts, values in by_ts.items()
    ]


def sync_sensor_to_voyant(sensor: Sensor, client: VoyantClient) -> int:
    """Ensure the device is registered in Voyant, then push its new readings."""
    client.register_sensor(
        external_id=sensor.external_id,
        name=sensor.name,
        sensor_type=sensor.sensor_type.metric_key,
        unit=sensor.unit,
        location_lat=float(sensor.location_lat) if sensor.location_lat is not None else None,
        location_lng=float(sensor.location_lng) if sensor.location_lng is not None else None,
        farm_ref=sensor.organization_id,
        section_ref=sensor.facility_id or "",
        metadata={"soma_sensor_id": sensor.id},
    )

    qs = SensorReading.objects.filter(sensor=sensor).order_by("ts")
    if sensor.voyant_synced_at:
        qs = qs.filter(ts__gt=sensor.voyant_synced_at)

    sent = 0
    max_ts = sensor.voyant_synced_at
    batch: list[dict] = []
    for r in qs:
        batch.extend(_batch_rows(sensor, [r]))
        if len(batch) >= CHUNK:
            client.push_readings(batch)
            sent += len(batch)
            batch = []
    if batch:
        client.push_readings(batch)
        sent += len(batch)

    last = qs.order_by("-ts").first()
    if last and (max_ts is None or last.ts > max_ts):
        max_ts = last.ts
    if max_ts:
        sensor.voyant_synced_at = max_ts
        sensor.save(update_fields=["voyant_synced_at"])
    return sent


def sync_all_to_voyant(organization=None) -> dict:
    """Sync every active sensor (optionally one farm). Returns real counts."""
    client = VoyantClient.from_settings()
    qs = Sensor.objects.filter(is_active=True).select_related("sensor_type")
    if organization is not None:
        qs = qs.filter(organization=organization)
    total = 0
    synced = 0
    for sensor in qs:
        total += sync_sensor_to_voyant(sensor, client)
        synced += 1
    log.info("Voyant sync complete: %s sensor(s), %s reading(s)", synced, total)
    return {"sensors": synced, "readings": total, "synced_at": timezone.now().isoformat()}
