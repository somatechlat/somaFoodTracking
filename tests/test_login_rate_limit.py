# SPDX-License-Identifier: Apache-2.0
"""Login rate-limiting tests (SFT-09 §3/§5, docs/16 Annex A A.8.16).

Brute-force protection on `apps.farm.views.farm_login`: after N failed
attempts within the lockout window the username+IP is locked — even the
correct password is refused until the window expires — and a successful
login resets the counter. Session-auth behavior must stay intact.
"""
from __future__ import annotations

from django.core.cache import cache
from django.test import Client

from apps.core.ratelimit import (
    LOGIN_MAX_ATTEMPTS,
    attempt_cache_key,
    clear_login_attempts,
    login_blocked,
    record_failed_login,
)


def _make_user(username: str, password: str):
    from django.contrib.auth.hashers import make_password

    from apps.identity.models import SomaUser

    return SomaUser.objects.create(username=username, password=make_password(password))


class TestRateLimitUnit:
    def test_not_blocked_below_threshold(self, db):
        for _ in range(LOGIN_MAX_ATTEMPTS - 1):
            record_failed_login("bob", "127.0.0.1")
        assert not login_blocked("bob", "127.0.0.1")

    def test_blocked_at_threshold(self, db):
        for _ in range(LOGIN_MAX_ATTEMPTS):
            record_failed_login("bob", "127.0.0.1")
        assert login_blocked("bob", "127.0.0.1")

    def test_attempts_are_isolated_per_identity(self, db):
        for _ in range(LOGIN_MAX_ATTEMPTS):
            record_failed_login("bob", "127.0.0.1")
        assert login_blocked("bob", "127.0.0.1")
        assert not login_blocked("alice", "127.0.0.1")
        assert not login_blocked("bob", "10.0.0.9")

    def test_clear_resets_counter(self, db):
        for _ in range(LOGIN_MAX_ATTEMPTS):
            record_failed_login("bob", "127.0.0.1")
        clear_login_attempts("bob", "127.0.0.1")
        assert not login_blocked("bob", "127.0.0.1")


class TestLoginViewRateLimit:
    def test_lockout_after_repeated_failures_even_with_correct_password(self, db):
        _make_user("carol", "good-pass")
        client = Client()
        for _ in range(LOGIN_MAX_ATTEMPTS):
            res = client.post("/farm/login", {"username": "carol", "password": "wrong"})
            assert res.status_code == 200  # re-rendered form with error
        # now locked: the correct password must be refused too
        res = client.post("/farm/login", {"username": "carol", "password": "good-pass"})
        assert res.status_code == 429
        # es-LA is the default locale (DEC-L35): the lockout must be explained in Spanish
        assert b"Demasiados intentos" in res.content, "lockout must be explained to the user"
        assert b"Too many" not in res.content
        assert client.session.get("farm_user_id") is None

    def test_successful_login_resets_counter(self, db):
        _make_user("dave", "good-pass")
        client = Client()
        for _ in range(LOGIN_MAX_ATTEMPTS - 1):
            client.post("/farm/login", {"username": "dave", "password": "wrong"})
        res = client.post("/farm/login", {"username": "dave", "password": "good-pass"})
        assert res.status_code == 302, "valid credentials must still log in below threshold"
        # failures restart from zero after the successful login
        client2 = Client()
        for _ in range(LOGIN_MAX_ATTEMPTS - 1):
            res = client2.post("/farm/login", {"username": "dave", "password": "wrong"})
            assert res.status_code == 200
        assert not login_blocked("dave", "127.0.0.1")

    def test_get_requests_are_not_counted(self, db):
        _make_user("erin", "good-pass")
        client = Client()
        for _ in range(LOGIN_MAX_ATTEMPTS + 2):
            assert client.get("/farm/login").status_code == 200
        res = client.post("/farm/login", {"username": "erin", "password": "good-pass"})
        assert res.status_code == 302

    def test_lockout_state_is_cache_backed(self, db):
        """The lockout must use the shared cache, not request-local state."""
        for _ in range(LOGIN_MAX_ATTEMPTS):
            record_failed_login("frank", "127.0.0.1")
        assert cache.get(attempt_cache_key("frank", "127.0.0.1")) == LOGIN_MAX_ATTEMPTS
