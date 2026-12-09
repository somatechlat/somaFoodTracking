# SPDX-License-Identifier: Apache-2.0
"""URL routing: SomaCommon API (SFT-07) + admin + schema."""
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    # i18n (SFT-38): Django's built-in set_language view for the EN | ES switcher
    # (one documented single-line addition — the rest of this file is not agent-B scope).
    path("i18n/", include("django.conf.urls.i18n")),
    path("api/v1/", include("apps.traceability.api.urls")),
    path("api/v1/", include("apps.interop.api.urls")),
    path("api/v1/", include("apps.portal.api.urls")),
    path("api/v1/", include("apps.ai.api.urls")),
    path("api/v1/", include("apps.sensors.api_urls")),
    path("api/v1/", include("apps.compliance.api_urls")),
    path("", include("apps.gs1.urls")),
    path("", include("apps.networkcore.urls")),  # /core/… kernel console (DEC-L29)
    path("", include("apps.farm.urls")),
    path("", include("apps.ai.urls")),  # agent settings console (DEC-L28)
    path("", include("apps.compliance.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
    # TrustQR web journey + landing (portal) — keep last so /api/ and /admin/ win.
    path("", include("apps.portal.urls")),
]
