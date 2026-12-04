# SPDX-License-Identifier: Apache-2.0
"""Celery application — transactional outbox dispatch (SFT-03 §3.2)."""
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "somafoodtracking.settings")

app = Celery("somafoodtracking")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
