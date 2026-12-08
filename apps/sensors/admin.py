# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin

from apps.sensors.models import Sensor, SensorReading, SensorType


@admin.register(SensorType)
class SensorTypeAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "metric_key", "unit", "is_active")
    search_fields = ("code", "name", "metric_key")


@admin.register(Sensor)
class SensorAdmin(admin.ModelAdmin):
    list_display = (
        "external_id",
        "name",
        "sensor_type",
        "status",
        "organization",
        "facility",
        "last_seen_at",
        "is_active",
    )
    list_filter = ("status", "sensor_type", "is_active")
    search_fields = ("external_id", "name")
    readonly_fields = ("auth_token_hash",)


@admin.register(SensorReading)
class SensorReadingAdmin(admin.ModelAdmin):
    list_display = ("sensor", "metric", "value", "quality", "ts")
    list_filter = ("metric", "quality")
    readonly_fields = ("id", "tenant", "sensor", "ts", "metric", "value", "quality")
