# SPDX-License-Identifier: Apache-2.0
"""Security headers middleware (SFT-09 §5, docs/16 Annex A A.8.20/A.8.26).

Applied to every response:
- ``X-Content-Type-Options: nosniff``      — no MIME sniffing;
- ``X-Frame-Options: DENY``               — no framing (clickjacking);
- ``Referrer-Policy: strict-origin-when-cross-origin``;
- ``Content-Security-Policy``             — server-rendered portal baseline:
  self-hosted content, inline styles (portal/farm templates use ``style=``
  attributes and one inline theme script — see docs/16 A.8.28 for the residual
  risk and the nonce-based tightening plan), Google Fonts explicitly allowed,
  no framing, no external base/form targets;
- ``Strict-Transport-Security``           — only when not DEBUG (production
  TLS posture, SFT-09 §6).
"""
from __future__ import annotations

import os

from django.conf import settings
from django.http import HttpRequest, HttpResponse

# The farm map renders OpenStreetMap raster tiles (``img``) and geocodes place
# names via Nominatim (``fetch``/XHR). A pure ``'self'`` CSP silently blocks
# both, so the map draws no tiles and search fails. Allow exactly those hosts
# (least privilege) and let deployments extend via env.
_MAP_IMG_SRCS = os.environ.get(
    "SOMA_CSP_MAP_IMG_SRCS",
    "https://tile.openstreetmap.org https://*.tile.openstreetmap.org "
    "https://basemaps.cartocdn.com https://*.basemaps.cartocdn.com "
    "https://tile.openstreetmap.fr https://*.tile.openstreetmap.fr",
)
_MAP_CONNECT_SRCS = os.environ.get(
    "SOMA_CSP_MAP_CONNECT_SRCS",
    "https://nominatim.openstreetmap.org",
)

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    f"img-src 'self' data: {_MAP_IMG_SRCS}; "
    f"connect-src 'self' {_MAP_CONNECT_SRCS}; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)

HSTS_VALUE = "max-age=31536000; includeSubDomains"


class SecurityHeadersMiddleware:
    """First in MIDDLEWARE so its response phase runs last and wins."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        response["X-Content-Type-Options"] = "nosniff"
        response["X-Frame-Options"] = "DENY"
        response["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
        if not settings.DEBUG:
            response["Strict-Transport-Security"] = HSTS_VALUE
        return response
