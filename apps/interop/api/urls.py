# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from apps.interop.api.views import BridgeIngestView, HealthView

urlpatterns = [
    path("health", HealthView.as_view(), name="health"),
    path("bridge/documents", BridgeIngestView.as_view(), name="bridge-ingest"),
]
