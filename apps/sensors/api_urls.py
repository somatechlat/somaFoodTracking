# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from apps.sensors.api import (
    ReadingLatestView,
    ReadingView,
    SensorDetailView,
    SensorListCreateView,
)

urlpatterns = [
    path("sensors", SensorListCreateView.as_view(), name="sensors-list"),
    path("sensors/<str:external_id>", SensorDetailView.as_view(), name="sensor-detail"),
    path(
        "sensors/<str:external_id>/rotate-token", SensorDetailView.as_view(), name="sensor-rotate"
    ),
    path("sensors/<str:external_id>/readings", ReadingView.as_view(), name="sensor-readings"),
    path(
        "sensors/<str:external_id>/readings/latest",
        ReadingLatestView.as_view(),
        name="sensor-latest",
    ),
]
