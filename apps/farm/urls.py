# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from apps.farm import views

urlpatterns = [
    path("farm/login", views.farm_login, name="farm-login"),
    path("farm/logout", views.farm_logout, name="farm-logout"),
    path("farm/", views.dashboard, name="farm-dashboard"),
    path("farm/land", views.land_registry, name="farm-land"),
    path("farm/people", views.people_registry, name="farm-people"),
    path("farm/resources", views.resources_registry, name="farm-resources"),
    path("farm/sensors", views.sensors_registry, name="farm-sensors"),
    path(
        "farm/sensors/<str:sensor_id>/readings",
        views.sensor_readings_json,
        name="farm-sensor-readings",
    ),
    path("farm/crops", views.crops_index, name="farm-crops"),
    # DEC-L29: the company wizard lives in SomaNetworkCore (/core/wizard); the
    # old URL redirects there permanently so no bookmark dies.
    path(
        "farm/sysadmin/wizard",
        views.sysadmin_wizard_redirect,
        name="farm-sysadmin-wizard",
    ),
    path("farm/parcels", views.parcels, name="farm-parcels"),
    path("farm/inputs", views.inputs_catalog, name="farm-inputs"),
    path("farm/farms", views.farms_registry, name="farm-farms"),
    path("farm/farm/<str:org_id>", views.farm_detail, name="farm-detail"),
    path("farm/farm/<str:org_id>/crops/new", views.crop_create, name="farm-crop-create"),
    path("farm/farm/<str:org_id>/detour", views.farm_detour, name="farm-detour"),
    path("farm/farm/<str:org_id>/detour/back", views.farm_detour_back, name="farm-detour-back"),
    path("farm/crop/<str:crop_id>", views.crop_detail, name="farm-crop"),
]
