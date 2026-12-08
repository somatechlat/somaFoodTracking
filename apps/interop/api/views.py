# SPDX-License-Identifier: Apache-2.0
"""Interop API views (SFT-07 §7) + SomaBridge ingest (SFT-04 F1..F6)."""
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

from apps.identity.permissions import SCOPE_BRIDGE_INGEST
from apps.interop.bridge.mapping import map_document
from apps.traceability.application.record_event import (
    EventValidationError,
    record_event,
)


class HealthView(APIView):
    """Liveness/readiness probe for the SomaCommon API surface."""

    authentication_classes: Sequence[type[BaseAuthentication]] = []
    permission_classes: Sequence[_PermissionClass] = []

    @extend_schema(responses={200: dict}, description="Service health")
    def get(self, request: Request) -> Response:
        return Response({"status": "ok", "service": "somafoodtracking"})


class BridgeIngestView(APIView):
    """POST /bridge/documents — SomaBridge pushes normalized Odoo documents here.

    Idempotent per (source_model, source_id, write_date, envelope position): the
    document key is suffixed per envelope (architect F-19) so a multi-envelope
    mapping can never collapse its events into one. Auth: bridge machine
    credential (SEC-SFT-02); tenant comes from the credential only (F-01).
    """

    required_scope = SCOPE_BRIDGE_INGEST

    @extend_schema(
        request=dict,
        responses={202: dict},
        description="Ingest Odoo documents -> CTE events (SFT-04 F1..F6)",
    )
    def post(self, request: Request) -> Response:
        # Tenant pinned to the caller's credential (architect F-01).
        from apps.core.api import resolve_tenant

        tenant = resolve_tenant(request)
        if tenant is None:
            return Response(
                {
                    "type": "https://somafoodtracking.problems/tenant-required",
                    "title": "Tenant could not be resolved",
                    "status": 400,
                    "detail": "Use a tenant-scoped bridge credential or X-Tenant.",
                    "errors": [],
                },
                status=status.HTTP_400_BAD_REQUEST,
                content_type="application/problem+json",
            )

        body = request.data
        documents = body.get("documents") if isinstance(body, dict) else None
        if documents is None:
            documents = [body] if isinstance(body, dict) else list(body)

        results = []
        for doc in documents:
            mapping = map_document(doc, tenant_slug=tenant.slug)
            entry = {
                "source_model": doc.get("source_model", ""),
                "source_id": doc.get("source_id"),
                "idempotency_key": mapping.idempotency_key,
                "events": [],
                "references": mapping.references,
            }
            for idx, envelope in enumerate(mapping.envelopes):
                # Per-envelope idempotency key (architect F-19): one document can
                # map to several CTE events — each must replay independently.
                envelope_key = f"{mapping.idempotency_key}:{idx}:{envelope.cte_type}"
                try:
                    recorded = record_event(
                        envelope,
                        late_skew_hours=settings.SOMA["LATE_EVENT_SKEW_HOURS"],
                        tolerance_pct=settings.SOMA["QTY_TOLERANCE_PCT"],
                        idempotency_key=envelope_key,
                    )
                    entry["events"].append(
                        {
                            "event_id": recorded.event_id,
                            "status": recorded.status,
                            "cte_type": envelope.cte_type,
                        }
                    )
                except EventValidationError as exc:
                    entry["events"].append(
                        {
                            "cte_type": envelope.cte_type,
                            "status": "rejected",
                            "errors": [
                                {"code": i.code, "field": i.field} for i in exc.result.errors
                            ],
                        }
                    )
            results.append(entry)

        return Response(
            {"accepted": len(results), "results": results}, status=status.HTTP_202_ACCEPTED
        )
