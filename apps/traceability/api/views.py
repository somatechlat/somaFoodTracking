# SPDX-License-Identifier: Apache-2.0
"""Traceability API views — Event Collection, Configuration and Journey endpoints.

Contract: SFT-07 §3. Errors follow RFC 9457 problem+json (SFT-07 §5).
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.authentication import BaseAuthentication
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

if TYPE_CHECKING:
    from rest_framework.permissions import _PermissionClass

from apps.core.models import Tenant
from apps.identity.permissions import SCOPE_EVENTS_READ, SCOPE_EVENTS_WRITE
from apps.traceability.application.record_event import (
    EventValidationError,
    record_event,
)
from apps.traceability.domain.catalog import kde_profile
from apps.traceability.domain.events import EventEnvelope
from apps.traceability.models import Event, EventLot, Lot


def _problem(
    code: str, title: str, status_code: int, detail: str = "", errors: list | None = None
) -> Response:
    return Response(
        {
            "type": f"https://somafoodtracking.problems/{code}",
            "title": title,
            "status": status_code,
            "detail": detail,
            "errors": errors or [],
        },
        status=status_code,
        content_type="application/problem+json",
    )


def _tenant_from_request(request: Request) -> Tenant | None:
    # Tenant is pinned to the caller's credential/session (architect F-01):
    # a contradicting X-Tenant header raises 403 TenantMismatch.
    from apps.core.api import resolve_tenant

    return resolve_tenant(request)


class EventTypesView(APIView):
    """CTE/KDE catalog — drives the dynamic capture forms (SFT-07 §3)."""

    authentication_classes: Sequence[type[BaseAuthentication]] = []
    permission_classes: Sequence[_PermissionClass] = []

    @extend_schema(responses={200: dict}, description="CTE types with required KDEs")
    def get(self, request: Request) -> Response:
        return Response({"event_types": kde_profile()})


class EventCollection(APIView):
    """POST /events — record one CTE event (202 Accepted, FR-SFT-01)."""

    required_scope = SCOPE_EVENTS_WRITE

    @extend_schema(request=dict, responses={202: dict}, description="Record a CTE event")
    def post(self, request: Request) -> Response:
        tenant = _tenant_from_request(request)
        if tenant is None:
            return _problem(
                "tenant-required",
                "Tenant could not be resolved",
                400,
                "Provide the X-Tenant header when more than one tenant exists.",
            )

        body = request.data if isinstance(request.data, dict) else {}
        envelope = EventEnvelope(
            tenant_slug=tenant.slug,
            cte_type=str(body.get("cte_type", "")),
            occurred_at=str(body.get("occurred_at", "")),
            kdes=body.get("kdes") or {},
            inputs=tuple(body.get("inputs") or ()),
            outputs=tuple(body.get("outputs") or ()),
            source=body.get("source") or {},
            external_ref=str(body.get("external_ref", "")),
            correlation_id=request.headers.get("X-Correlation-ID", ""),
        )
        try:
            result = record_event(
                envelope,
                late_skew_hours=settings.SOMA["LATE_EVENT_SKEW_HOURS"],
                tolerance_pct=settings.SOMA["QTY_TOLERANCE_PCT"],
                idempotency_key=request.headers.get("Idempotency-Key", ""),
            )
        except EventValidationError as exc:
            return _problem(
                "event-validation",
                "Event failed validation",
                422,
                errors=[
                    {"code": i.code, "field": i.field, "message": i.message}
                    for i in exc.result.errors
                ],
            )
        except Tenant.DoesNotExist:
            return _problem("tenant-not-found", "Unknown tenant", 404)

        return Response(
            {
                "event_id": result.event_id,
                "status": result.status,
                "event_hash": result.event_hash,
                "warnings": list(result.warnings),
            },
            status=status.HTTP_202_ACCEPTED,
        )


class EventStatusView(APIView):
    """GET /events/{id}/status — async lifecycle (accepted → … → confirmed, SFT-07 §3).

    Authenticated and tenant-scoped (architect F-03): an event of another
    tenant is indistinguishable from a missing one (404).
    """

    required_scope = SCOPE_EVENTS_READ

    @extend_schema(responses={200: dict}, description="Event processing status")
    def get(self, request: Request, event_id: str) -> Response:
        tenant = _tenant_from_request(request)
        if tenant is None:
            return _problem(
                "tenant-required",
                "Tenant could not be resolved",
                400,
                "Provide the X-Tenant header when more than one tenant exists.",
            )
        event = Event.objects.filter(tenant=tenant, id=event_id).first()
        if event is None:
            return _problem("event-not-found", "Unknown event", 404)
        return Response(
            {
                "event_id": event.id,
                "status": event.status,
                "event_hash": event.event_hash,
                "fabric_status": event.fabric_status,
                "warnings": event.warnings or [],
            }
        )


class LotJourneyView(APIView):
    """GET /lots/{lot_ref}/journey — genealogy timeline behind a QR scan (FR-SFT-11).

    Consumer-facing: KDES are summarized and redaction-safe (FR-SFT-16).
    Anonymous by design (a scanned QR has no credential); machine callers must
    carry `events:read` (ScopePermission).
    """

    required_scope = SCOPE_EVENTS_READ

    authentication_classes: Sequence[type[BaseAuthentication]] = []
    permission_classes: Sequence[_PermissionClass] = []

    @extend_schema(responses={200: dict}, description="Redacted product journey for one lot")
    def get(self, request: Request, lot_ref: str) -> Response:
        tenant = _tenant_from_request(request)
        if tenant is None:
            return _problem("tenant-required", "Tenant could not be resolved", 400)
        lot = Lot.objects.filter(tenant=tenant, lot_ref=lot_ref).first()
        if lot is None:
            return _problem(
                "lot-not-found", "Unknown lot", 404, f"No lot '{lot_ref}' for this tenant."
            )

        event_lots = (
            EventLot.objects.filter(lot=lot).select_related("event").order_by("event__occurred_at")
        )
        events = []
        for link in event_lots:
            event = link.event
            events.append(
                {
                    "event_id": event.id,
                    "cte_type": event.cte_type,
                    "label": (
                        event.get_cte_type_display()  # pyright: ignore[reportAttributeAccessIssue]
                        if hasattr(event, "get_cte_type_display")
                        else event.cte_type
                    ),
                    "occurred_at": event.occurred_at.isoformat(),
                    "organization": event.organization.name if event.organization else "",
                    "location": event.facility.name if event.facility else "",
                    "summary": _redacted_summary(event.kdes),
                    "side": link.side,
                }
            )
        return Response(
            {
                "lot_ref": lot.lot_ref,
                "product": lot.product.name if lot.product else "",
                "events": events,
            }
        )


from apps.traceability.domain.redaction import redact_kdes


def _redacted_summary(kdes: dict) -> dict:
    """Consumer-safe KDE subset (FR-SFT-16): drop personnel/commercial identifiers."""
    return redact_kdes(kdes)
