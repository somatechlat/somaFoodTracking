# SPDX-License-Identifier: Apache-2.0
"""API plumbing: RFC 9457 problem+json errors (FR-SFT-51) and cursor pagination (SFT-07 §2)."""
from __future__ import annotations

from typing import TYPE_CHECKING

from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.pagination import CursorPagination as DrfCursorPagination
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import exception_handler

if TYPE_CHECKING:
    from apps.core.models import Tenant


class TenantMismatch(APIException):
    """X-Tenant contradicts the caller's own tenant (architect finding F-01)."""

    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "X-Tenant does not match the tenant of the presented credential."
    default_code = "tenant-mismatch"


class TenantUnresolvable(APIException):
    """No tenant could be resolved for the request (e.g. several active tenants
    and no explicit X-Tenant)."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = (
        "Tenant could not be resolved. Provide the X-Tenant header when more than one "
        "tenant exists."
    )
    default_code = "tenant-required"


def resolve_tenant(request: Request) -> Tenant | None:
    """Resolve the request tenant, pinned to the caller's identity (F-01).

    A machine credential (Bearer) or a console session is always bound to its
    own tenant: an X-Tenant header that contradicts it is rejected with 403.
    Anonymous callers (public TrustQR journeys) may address a tenant explicitly,
    or fall back to the single active tenant.
    """
    from apps.core.models import Tenant

    auth = getattr(request, "auth", None)
    bound = getattr(auth, "tenant", None)
    if bound is None:
        bound = getattr(getattr(request, "user", None), "tenant", None)
    slug = (request.headers.get("X-Tenant") or request.query_params.get("tenant") or "").strip()
    if bound is not None:
        if slug and slug != bound.slug:
            raise TenantMismatch()
        return bound
    if slug:
        return Tenant.objects.filter(slug=slug, is_active=True).first()
    tenants = list(Tenant.objects.filter(is_active=True))
    return tenants[0] if len(tenants) == 1 else None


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
        errors = [
            {"field": k, "messages": v if isinstance(v, list) else [v]} for k, v in detail.items()
        ]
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
