# SPDX-License-Identifier: Apache-2.0
from django.apps import AppConfig


class InteropConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.interop"
    label = "interop"
    verbose_name = "Interop (inspect, outbox, ledger adapters)"
