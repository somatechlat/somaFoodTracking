# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from apps.portal import views

urlpatterns = [
    path("", views.landing, name="portal-landing"),
    path("t/<str:lot_ref>", views.journey, name="portal-journey"),
    path("t/<str:lot_ref>/story", views.story, name="portal-story"),
    path("qr/<str:lot_ref>", views.qr, name="portal-qr"),
]
