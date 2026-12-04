# SPDX-License-Identifier: Apache-2.0
from django.apps import AppConfig


class TrustConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.trust"
    label = "trust"
    verbose_name = "Vendor trust network & DPP"
