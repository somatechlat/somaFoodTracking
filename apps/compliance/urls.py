# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from apps.compliance import views

urlpatterns = [
    path("compliance/plan/<str:org_id>", views.plan_view, name="compliance-plan"),
    path("compliance/plan/<str:org_id>/fda-spreadsheet", views.fda_download,
         name="compliance-fda"),
]
