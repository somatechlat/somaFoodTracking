# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from apps.farm import views

urlpatterns = [
    path("farm/login", views.farm_login, name="farm-login"),
    path("farm/logout", views.farm_logout, name="farm-logout"),
    path("farm/", views.dashboard, name="farm-dashboard"),
    path("farm/farm/<str:org_id>", views.farm_detail, name="farm-detail"),
    path("farm/farm/<str:org_id>/crops/new", views.crop_create, name="farm-crop-create"),
    path("farm/crop/<str:crop_id>", views.crop_detail, name="farm-crop"),
]
