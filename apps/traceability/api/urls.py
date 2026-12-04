# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from apps.traceability.api.views import (
    EventCollection,
    EventStatusView,
    EventTypesView,
    LotJourneyView,
)

urlpatterns = [
    path("config/event-types", EventTypesView.as_view(), name="config-event-types"),
    path("events", EventCollection.as_view(), name="events-collection"),
    path("events/<str:event_id>/status", EventStatusView.as_view(), name="event-status"),
    path("lots/<str:lot_ref>/journey", LotJourneyView.as_view(), name="lot-journey"),
]
