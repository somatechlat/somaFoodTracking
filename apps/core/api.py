# SPDX-License-Identifier: Apache-2.0
"""API plumbing: RFC 9457 problem+json errors (FR-SFT-51) and cursor pagination (SFT-07 §2)."""
from __future__ import annotations

from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.pagination import CursorPagination as DrfCursorPagination
from rest_framework.response import Response
from rest_framework.views import exception_handler


class CursorPagination(DrfCursorPagination):
    """Cursor-based pagination on the ULID primary key — stable ordering."""

    ordering = "id"
    cursor_query_param = "cursor"
    page_size_query_param = "limit"


def problem_exception_handler(exc, context):
    """Render DRF exceptions as RFC 9457 problem+json documents."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    detail = exc.detail if isinstance(exc, APIException) else str(exc)
    errors = []
    if isinstance(detail, dict):
        errors = [{"field": k, "messages": v if isinstance(v, list) else [v]} for k, v in detail.items()]
        title = "Request validation failed"
    else:
        title = detail if isinstance(detail, str) else "Request failed"
        detail = title

    body = {
        "type": "https://somafoodtracking.problems/request-error",
        "title": title,
        "status": response.status_code,
        "detail": detail if isinstance(detail, str) else "",
        "errors": errors,
    }
    response = Response(body, status=response.status_code, content_type="application/problem+json")
    if response.status_code == status.HTTP_406_NOT_ACCEPTABLE:
        response["Content-Type"] = "application/problem+json"
    return response
