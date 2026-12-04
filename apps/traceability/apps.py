# SPDX-License-Identifier: Apache-2.0
from django.apps import AppConfig


class TraceabilityConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.traceability"
    label = "traceability"
    verbose_name = "Traceability (CTE/KDE, lots, genealogy)"
