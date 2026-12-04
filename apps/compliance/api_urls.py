# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from apps.compliance.api import FDASpreadsheetView

urlpatterns = [
    path("compliance/fda-spreadsheet", FDASpreadsheetView.as_view(), name="api-fda-spreadsheet"),
]
