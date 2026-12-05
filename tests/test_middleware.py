# SPDX-License-Identifier: Apache-2.0
"""Middleware regression tests — InspectMiddleware dev CORS (SFT-07 §7).

The browser sends an Origin header on same-site POSTs; that path must never
crash (regression: settings.SOMA_ENV AttributeError on /farm/login).
"""
from __future__ import annotations

from django.test import Client


class TestInspectMiddleware:
    def test_origin_request_gets_cors_and_no_crash(self, db):
        client = Client()
        res = client.get("/farm/login", HTTP_ORIGIN="http://localhost:8080")
        assert res.status_code == 200
        assert res["Access-Control-Allow-Origin"] == "http://localhost:8080"
        assert "X-Correlation-ID" in res

    def test_login_post_with_origin_does_not_500(self, db):
        client = Client()
        res = client.post("/farm/login",
                          {"username": "nobody", "password": "wrong"},
                          HTTP_ORIGIN="http://localhost:8080")
        assert res.status_code == 200  # re-rendered form with error, not a 500
        assert res["Access-Control-Allow-Origin"] == "http://localhost:8080"

    def test_options_preflight(self, db):
        client = Client()
        res = client.options("/api/v1/config/event-types", HTTP_ORIGIN="http://localhost:8080")
        assert res.status_code == 204
        assert res["Access-Control-Allow-Methods"].startswith("GET")


class TestCorsAllowlistF22:
    def test_unknown_origin_gets_no_cors_headers(self, db):
        client = Client()
        res = client.get("/farm/login", HTTP_ORIGIN="https://evil.example.com")
        assert res.status_code == 200
        assert "Access-Control-Allow-Origin" not in res

    def test_allowlisted_origin_still_works(self, db):
        client = Client()
        res = client.get("/farm/login", HTTP_ORIGIN="http://localhost:8080")
        assert res["Access-Control-Allow-Origin"] == "http://localhost:8080"
