# SPDX-License-Identifier: Apache-2.0
"""URL routing for the GS1 layer (REQ-7 export API, REQ-8 Digital Link resolver).

Mounted at the site root via ``somafoodtracking/urls.py``; full paths are kept
here so the shared URLconf only needs one ``include`` line.
"""
from django.urls import path

from apps.gs1 import views

urlpatterns = [
    path("api/v1/gs1/epcis/<str:lot_ref>", views.EpcisExportView.as_view(),
         name="gs1-epcis-export"),
    path("api/v1/gs1/identifiers", views.IdentifiersView.as_view(),
         name="gs1-identifiers"),
    # GS1 Digital Link resolver: https://host/id/01/{gtin}/10/{lot} (REQ-8).
    path("id/<path:dl_path>", views.digital_link_redirect, name="gs1-digital-link"),
]
