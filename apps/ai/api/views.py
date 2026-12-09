# SPDX-License-Identifier: Apache-2.0
"""SOMA AI API — the four intelligence endpoints, served by the real Agent Zero
agent (ADR-SFT-006). 503 problem+json when the agent is unreachable — never
fabricated output."""
from __future__ import annotations

from typing import TYPE_CHECKING

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.ai import service
from apps.ai.adapters import AgentUnavailable
from apps.identity.permissions import SCOPE_AI_USE

if TYPE_CHECKING:
    from apps.core.models import Tenant


def _tenant(request: Request) -> Tenant:
    # Tenant pinned to the caller's credential (architect F-01).
    from apps.core.api import TenantUnresolvable, resolve_tenant

    tenant = resolve_tenant(request)
    if tenant is None:
        raise TenantUnresolvable()
    return tenant


def _actor(request: Request) -> str:
    return str(getattr(request.user, "username", "") or "")


def _unavailable(exc: AgentUnavailable) -> Response:
    return Response(
        {
            "type": "https://somafoodtracking.problems/ai-unavailable",
            "title": "SOMA AI agent unavailable",
            "status": 503,
            "detail": str(exc),
            "errors": [
                {
                    "code": "agent_unreachable",
                    "message": "The Agent Zero agent could not be reached. "
                    "No fabricated answer is returned.",
                }
            ],
        },
        status=status.HTTP_503_SERVICE_UNAVAILABLE,
        content_type="application/problem+json",
    )


class AssistCaptureView(APIView):
    required_scope = SCOPE_AI_USE
    """POST /ai/assist-capture — free text -> agent-proposed CTE envelope."""

    @extend_schema(request=dict, responses={200: dict}, description="AI-assisted event capture")
    def post(self, request: Request) -> Response:
        tenant = _tenant(request)
        body = request.data if isinstance(request.data, dict) else {}
        try:
            result = service.assist_capture(
                tenant,
                str(body.get("free_text", "")),
                str(body.get("cte_type", "")),
                actor=_actor(request),
            )
        except AgentUnavailable as exc:
            return _unavailable(exc)
        return Response(result)


class LotStoryView(APIView):
    required_scope = SCOPE_AI_USE
    """POST /ai/lot-story — consumer narrative for one lot (TrustQR)."""

    @extend_schema(request=dict, responses={200: dict}, description="AI product story")
    def post(self, request: Request) -> Response:
        tenant = _tenant(request)
        body = request.data if isinstance(request.data, dict) else {}
        try:
            result = service.lot_story(tenant, str(body.get("lot_ref", "")), actor=_actor(request))
        except AgentUnavailable as exc:
            return _unavailable(exc)
        return Response(result)


class RecallRiskView(APIView):
    required_scope = SCOPE_AI_USE
    """POST /ai/recall-risk — risk assessment for a recall."""

    @extend_schema(request=dict, responses={200: dict}, description="AI recall risk analysis")
    def post(self, request: Request) -> Response:
        tenant = _tenant(request)
        body = request.data if isinstance(request.data, dict) else {}
        try:
            result = service.recall_risk(
                tenant, str(body.get("recall_id", "")), actor=_actor(request)
            )
        except AgentUnavailable as exc:
            return _unavailable(exc)
        return Response(result)


class AskView(APIView):
    required_scope = SCOPE_AI_USE
    """POST /ai/ask — natural-language Q&A over traceability data (multi-turn via context)."""

    @extend_schema(request=dict, responses={200: dict}, description="AI traceability Q&A")
    def post(self, request: Request) -> Response:
        tenant = _tenant(request)
        body = request.data if isinstance(request.data, dict) else {}
        try:
            result = service.ask(
                tenant,
                str(body.get("question", "")),
                str(body.get("lot_ref", "")),
                actor=_actor(request),
            )
        except AgentUnavailable as exc:
            return _unavailable(exc)
        return Response(result)


class ChatResetView(APIView):
    required_scope = SCOPE_AI_USE
    """POST /ai/session/reset — "Clear chat history" (agent settings button).

    DEC-L28: the ONLY way the user's persistent chat is cleared. Removes the
    whole conversation locally and on the agent; honest `closed_remote_pending`
    when the agent is unreachable (retried automatically).
    """

    @extend_schema(
        request=dict,
        responses={200: dict},
        description="Clear the user's whole SOMA AI chat history",
    )
    def post(self, request: Request) -> Response:
        tenant = _tenant(request)
        try:
            result = service.reset_session(tenant, actor=_actor(request))
        except AgentUnavailable as exc:
            return _unavailable(exc)
        return Response(result)


class AskEndView(ChatResetView):
    """POST /ai/ask/end — legacy alias of /ai/session/reset (DEC-L28).

    One chat per tenant+user means there is no per-thread teardown anymore:
    this clears the user's whole chat history, exactly like the settings button.
    """
