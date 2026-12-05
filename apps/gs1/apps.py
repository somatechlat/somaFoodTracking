# SPDX-License-Identifier: Apache-2.0
"""Django app config for the GS1 layer."""
from django.apps import AppConfig


class Gs1Config(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.gs1"
    verbose_name = "GS1 (GTIN / GLN / SSCC, EPCIS, Digital Link)"
