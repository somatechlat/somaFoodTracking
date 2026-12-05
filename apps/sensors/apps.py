# SPDX-License-Identifier: Apache-2.0
from django.apps import AppConfig


class SensorsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.sensors"
    label = "sensors"
    verbose_name = "SomaSensors (device capture + timeseries)"
