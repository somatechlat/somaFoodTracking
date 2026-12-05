# SPDX-License-Identifier: Apache-2.0
"""Cache-backed login rate limiting (SFT-09 §3/§5, Annex A A.8.16).

Simple, dependency-free brute-force protection for password logins: failed
attempts are counted per (username, client IP) in the shared cache; once the
threshold is reached the identity is locked until the window expires. A
successful login clears the counter. The cache backend is configured in
settings (local-memory in dev/tests, Redis in staging/prod).
"""
from __future__ import annotations

from django.core.cache import cache

LOGIN_MAX_ATTEMPTS = 5
LOGIN_WINDOW_S = 15 * 60  # lockout window measured from the last failed attempt

_PREFIX = "soma-login-attempts"


def attempt_cache_key(username: str, ip: str) -> str:
    return f"{_PREFIX}:{username}:{ip}"


def _count(username: str, ip: str) -> int:
    return int(cache.get(attempt_cache_key(username, ip), 0) or 0)


def login_blocked(username: str, ip: str) -> bool:
    """True when this (username, IP) has exhausted its failed attempts."""
    return _count(username, ip) >= LOGIN_MAX_ATTEMPTS


def record_failed_login(username: str, ip: str) -> int:
    """Count one failed attempt; returns the running total for this window."""
    key = attempt_cache_key(username, ip)
    count = _count(username, ip) + 1
    cache.set(key, count, timeout=LOGIN_WINDOW_S)
    return count


def clear_login_attempts(username: str, ip: str) -> None:
    """Called on successful authentication — resets the window."""
    cache.delete(attempt_cache_key(username, ip))
