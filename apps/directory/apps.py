# SPDX-License-Identifier: Apache-2.0
from django.apps import AppConfig


class DirectoryConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.directory"
    label = "directory"
    verbose_name = "SomaDirectory (orgs, facilities, licenses)"
