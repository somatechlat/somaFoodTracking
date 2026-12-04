# SPDX-License-Identifier: Apache-2.0
from django.apps import AppConfig


class FarmConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.farm"
    label = "farm"
    verbose_name = "SomaFarm (crop lifecycle console)"
