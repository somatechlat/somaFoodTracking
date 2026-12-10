"""Runtime-config regressions (SFT-38 deploy fixes).

Two production bugs must never return:
1. CSRF_COOKIE_HTTPONLY hid the CSRF cookie from the SPA clients — every
   soma-console write (wizard lookup/save, settings, language) 403'd silently.
2. The Odoo SRI endpoint pointed at localhost inside the sft-* containers
   (connection refused); SOMA_ODOO_URL overrides it per environment.
"""

from __future__ import annotations

import json

from django.conf import settings


def _secrets_dict() -> dict:
    return {
        "SECRET_KEY": "test-secret",
        "DATABASE": {
            "HOST": "localhost",
            "PORT": "5432",
            "NAME": "soma",
            "USER": "soma",
            "PASSWORD": "soma",
        },
        "REDIS_URL": "redis://localhost:6379/0",
        "AI_API_KEY": "test-key",
        "BRIDGE_WEBHOOK_URL": "https://example.invalid/hook",
        "ODOO": {"URL": "http://localhost:8069", "DB": "odooec", "USER": "admin", "PASSWORD": "x"},
    }


class TestCsrfCookieSpaContract:
    def test_csrf_cookie_is_readable_by_spa_clients(self):
        # The double-submit pattern requires JS read access (soma-console
        # api.ts / Inertia xsrf read document.cookie).
        assert settings.CSRF_COOKIE_HTTPONLY is False

    def test_spa_cookie_name_matches_django_setting(self):
        # soma-console hardcodes "csrftoken" — pin the contract on both sides.
        assert settings.CSRF_COOKIE_NAME == "csrftoken"


class TestOdooUrlEnvOverride:
    def test_file_value_used_without_env(self, tmp_path, monkeypatch):
        monkeypatch.delenv("SOMA_ODOO_URL", raising=False)
        path = tmp_path / "secrets.json"
        path.write_text(json.dumps(_secrets_dict()), encoding="utf-8")
        from somafoodtracking.secrets_loader import load_secrets

        data = load_secrets(path)
        assert data["ODOO"]["URL"] == "http://localhost:8069"

    def test_env_overrides_file_value(self, tmp_path, monkeypatch):
        monkeypatch.setenv("SOMA_ODOO_URL", "http://host.docker.internal:8069")
        path = tmp_path / "secrets.json"
        path.write_text(json.dumps(_secrets_dict()), encoding="utf-8")
        from somafoodtracking.secrets_loader import load_secrets

        data = load_secrets(path)
        assert data["ODOO"]["URL"] == "http://host.docker.internal:8069"
        # The rest of the block is untouched.
        assert data["ODOO"]["DB"] == "odooec"

    def test_env_creates_block_when_absent(self, tmp_path, monkeypatch):
        monkeypatch.setenv("SOMA_ODOO_URL", "http://host.docker.internal:8069")
        payload = _secrets_dict()
        del payload["ODOO"]
        path = tmp_path / "secrets.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        from somafoodtracking.secrets_loader import load_secrets

        data = load_secrets(path)
        assert data["ODOO"]["URL"] == "http://host.docker.internal:8069"
