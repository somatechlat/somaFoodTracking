# SPDX-License-Identifier: Apache-2.0
from django.apps import AppConfig


class RecallConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.recall"
    label = "recall"
    verbose_name = "Recall management"
