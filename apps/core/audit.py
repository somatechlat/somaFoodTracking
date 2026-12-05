# SPDX-License-Identifier: Apache-2.0
"""Audit trail write path (FR-SFT-42, SEC-SFT-10, G-SEC-02).

Every mutating request (POST/PUT/PATCH/DELETE) is recorded in `AuditLog`:
who (actor), what (method + path), outcome (status), tenant, correlation id.
Privacy (SEC-SFT-05): request BODIES are NEVER read or stored — the audit
records metadata only, so credentials cannot leak into the trail.
"""
from __future__ import annotations

import logging

from django.http import HttpRequest, HttpResponse

from apps.core.models import AuditLog

logger = logging.getLogger(__name__)

MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


class AuditMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        if request.method in MUTATING_METHODS:
            try:
                self._record(request, response)
            except Exception:  # noqa: BLE001 — auditing must never break a request
                logger.exception("Audit write failed for %s %s",
                                 request.method, request.path)
        return response

    @staticmethod
    def _actor_user(request: HttpRequest):
        """The human behind the request: Django user, else console session user."""
        user = getattr(request, "user", None)
        if user is not None and getattr(user, "is_authenticated", False):
            return user
        from apps.portal.console import current_console_user

        return current_console_user(request)

    @classmethod
    def _actor(cls, request: HttpRequest) -> str:
        auth = getattr(request, "auth", None)
        cred_prefix = getattr(auth, "prefix", None)
        if cred_prefix:
            return f"api_key:{cred_prefix}"
        user = cls._actor_user(request)
        username = getattr(user, "username", "")
        return f"user:{username}" if username else "anonymous"

    def _record(self, request: HttpRequest, response: HttpResponse) -> None:
        auth = getattr(request, "auth", None)
        user = self._actor_user(request)
        tenant = (getattr(auth, "tenant", None)
                  or getattr(user, "tenant", None))
        AuditLog.objects.create(
            tenant=tenant,
            actor=self._actor(request),
            action=f"{request.method} {request.path}",
            target=request.path,
            payload={"status": response.status_code},
            correlation_id=str(getattr(request, "correlation_id", "")),
        )
