# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from apps.portal.api.views import BrandingView

urlpatterns = [
    path("config/branding", BrandingView.as_view(), name="config-branding"),
]
