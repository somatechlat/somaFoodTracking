# SPDX-License-Identifier: Apache-2.0
"""Sensor masters + timeseries capture (SomaFood native).

Capture lives in SomaFood so the platform works standalone (readings feed
traceability and the sensor UI immediately); the Voyant connector syncs the
same rows onward for analytics. Metric keys follow the shared catalog
(``soil_moisture``, ``air_temperature`` …) so SomaFood and Voyant speak the
same language. Nothing here is invented — every reading is a real device
observation recorded at capture time.
"""
from __future__ import annotations

from django.db import models
from django.utils import timezone

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id


def _gen_sensor_id() -> str:
    return prefixed_id("sens")


def _gen_reading_id() -> str:
    return prefixed_id("read")


class SensorType(models.Model):
    """Catalog of measured metrics — shared keys across SomaFood + Voyant."""

    code = models.SlugField(max_length=64, unique=True)
    name = models.CharField(max_length=120)
    metric_key = models.CharField(
        max_length=64, help_text='Canonical metric key devices report (e.g. "soil_moisture")'
    )
    unit = models.CharField(max_length=32, help_text='e.g. "%", "degC", "mm"')
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.metric_key})"


class Sensor(models.Model):
    """A physical device/probe placed on a farm section (Facility)."""

    STATUS_ACTIVE = "active"
    STATUS_INACTIVE = "inactive"
    STATUS_CALIBRATING = "calibrating"
    STATUS_DECOMMISSIONED = "decommissioned"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_INACTIVE, "Inactive"),
        (STATUS_CALIBRATING, "Calibrating"),
        (STATUS_DECOMMISSIONED, "Decommissioned"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_sensor_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sensors")
    organization = models.ForeignKey(
        "directory.Organization", on_delete=models.CASCADE, related_name="sensors"
    )
    facility = models.ForeignKey(
        "directory.Facility",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="sensors",
        help_text="Section (planting area) the sensor is placed on",
    )
    external_id = models.CharField(
        max_length=128,
        unique=True,
        help_text="Device hardware id / EUI (unique across the platform)",
    )
    name = models.CharField(max_length=160)
    sensor_type = models.ForeignKey(SensorType, on_delete=models.PROTECT, related_name="sensors")
    unit = models.CharField(max_length=32, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    location_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    location_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    auth_token_hash = models.CharField(
        max_length=128,
        blank=True,
        help_text="Hash of the device push token — the plaintext is shown once at creation",
    )
    last_seen_at = models.DateTimeField(null=True, blank=True)
    voyant_synced_at = models.DateTimeField(
        null=True, blank=True, help_text="Watermark: readings up to here have been synced to Voyant"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Django creates these at runtime; declared here so type checkers see them:
    # FK attname accessors and the SensorReading reverse manager ("readings").
    organization_id: str
    facility_id: str | None
    readings: models.Manager[SensorReading]

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["organization", "facility"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.external_id})"

    @property
    def is_online(self) -> bool:
        """Seen in the last 24h (a real observation window, not a guess)."""
        if self.last_seen_at is None:
            return False
        return (timezone.now() - self.last_seen_at).total_seconds() < 86400


class SensorReading(models.Model):
    """One captured observation (timeseries row)."""

    QUALITY_OK = "ok"
    QUALITY_SUSPECT = "suspect"
    QUALITY_BAD = "bad"
    QUALITY_CHOICES = [
        (QUALITY_OK, "OK"),
        (QUALITY_SUSPECT, "Suspect"),
        (QUALITY_BAD, "Bad"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_reading_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sensor_readings")
    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name="readings")
    ts = models.DateTimeField(db_index=True, help_text="Observation timestamp (UTC)")
    metric = models.CharField(max_length=64, db_index=True)
    value = models.FloatField()
    quality = models.CharField(max_length=10, choices=QUALITY_CHOICES, default=QUALITY_OK)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-ts"]
        indexes = [
            models.Index(fields=["sensor", "ts"]),
            models.Index(fields=["sensor", "metric", "ts"]),
        ]

    def __str__(self) -> str:
        return (
            f"{self.sensor.external_id} {self.metric}={self.value} @ {self.ts:%Y-%m-%dT%H:%M:%SZ}"
        )
