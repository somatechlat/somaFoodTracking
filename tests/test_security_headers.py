# SPDX-License-Identifier: Apache-2.0
"""Security-header middleware tests (SFT-09 §5, docs/16 Annex A A.8.20/A.8.26).

Every response must carry the hardening headers; HSTS only when not DEBUG.
"""
from __future__ import annotations

from django.test import Client, override_settings


class TestSecurityHeaders:
    def _assert_common(self, res) -> None:
        assert res["X-Content-Type-Options"] == "nosniff"
        assert res["X-Frame-Options"] == "DENY"
        assert res["Referrer-Policy"] == "strict-origin-when-cross-origin"
        csp = res["Content-Security-Policy"]
        assert "default-src 'self'" in csp
        assert "frame-ancestors 'none'" in csp
        assert "base-uri 'self'" in csp

    def test_landing_page_headers(self, tenant, db):
        res = Client().get("/")
        assert res.status_code == 200
        self._assert_common(res)

    def test_farm_login_headers(self, db):
        res = Client().get("/farm/login")
        assert res.status_code == 200
        self._assert_common(res)

    def test_api_response_headers(self, db, api_key):
        res = Client().get("/api/v1/config/event-types", HTTP_AUTHORIZATION=f"Bearer {api_key}")
        self._assert_common(res)

    @override_settings(DEBUG=False)
    def test_hsts_when_not_debug(self, db):
        res = Client().get("/farm/login")
        assert res["Strict-Transport-Security"] == "max-age=31536000; includeSubDomains"

    @override_settings(DEBUG=True)
    def test_no_hsts_in_debug(self, db):
        res = Client().get("/farm/login")
        assert "Strict-Transport-Security" not in res

    def test_csp_allows_portal_inline_styles_and_fonts(self, tenant, db):
        """Portal/farm templates use style= attributes and Google Fonts (base.html)."""
        csp = Client().get("/")["Content-Security-Policy"]
        assert "style-src" in csp
        assert "'unsafe-inline'" in csp
        assert "https://fonts.googleapis.com" in csp
        assert "https://fonts.gstatic.com" in csp
