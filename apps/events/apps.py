# SPDX-License-Identifier: Apache-2.0
from django.apps import AppConfig


class EventsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.events"
    label = "events"
    verbose_name = "SomaEvents (transactional outbox -> Kafka)"
