# SPDX-License-Identifier: Apache-2.0
"""SomaInspect middleware (FR-SFT-49, SFT-07 §7) — API traffic capture & correlation.

Responsibilities:
- ensure every request carries an `X-Correlation-ID` (incoming value or generated);
- mirror it on the response for client-side trace stitching;
- emit a structured access log line (method, path, status, correlation id) that the
  inspect pipeline can tail without touching payloads (privacy: SEC-SFT-05).
"""
from __future__ import annotations

import logging
import time
import uuid

from django.conf import settings
from django.http import HttpRequest, HttpResponse

logger = logging.getLogger("soma.inspect")

CORRELATION_HEADER = "X-Correlation-ID"


class InspectMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        correlation_id = request.headers.get(CORRELATION_HEADER) or uuid.uuid4().hex
        request.correlation_id = correlation_id  # type: ignore[attr-defined]

        # Dev CORS for the Flutter web client (one codebase served on :8080).
        # Pinned allowlist (architect F-22) — an unknown Origin gets no CORS headers.
        origin = request.headers.get("Origin")
        cors = {}
        if origin and settings.ENV == "dev" and origin in settings.SOMA["DEV_CORS_ORIGINS"]:
            cors = {
                "Access-Control-Allow-Origin": origin,
                "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS",
                "Access-Control-Allow-Headers": "Authorization, Content-Type, X-Tenant, "
                "X-Correlation-ID, Idempotency-Key",
            }
            if request.method == "OPTIONS":
                response = HttpResponse(status=204)
                for key, value in cors.items():
                    response[key] = value
                response[CORRELATION_HEADER] = correlation_id
                return response

        started = time.monotonic()
        response = self.get_response(request)
        elapsed_ms = (time.monotonic() - started) * 1000

        response[CORRELATION_HEADER] = correlation_id
        for key, value in cors.items():
            response[key] = value
        logger.info(
            "inspect method=%s path=%s status=%s duration_ms=%.1f correlation_id=%s",
            request.method,
            request.path,
            response.status_code,
            elapsed_ms,
            correlation_id,
        )
        return response
