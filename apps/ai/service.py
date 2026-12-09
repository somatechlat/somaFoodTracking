# SPDX-License-Identifier: Apache-2.0
"""SOMA AI service — capabilities over one persistent chat per tenant+user.

DEC-L28 (owner, 2026-12-08): TENANT + USER, one open chat per pair. Every turn
of every capability reuses the user's single Agent Zero conversation, so the
agent accumulates all information and help given to that user. The ONLY way the
chat is cleared is the user pressing "Clear chat history" (agent settings) —
`reset_session`, mirrored by the legacy `end_conversation`. Nothing here deletes
a chat after a reply and nothing expires silently.

Honesty rules (unchanged, ADR-SFT-006): the agent is real (agente.soma.lat);
unreachable => `AgentUnavailable`, never fabricated output. Each call carries
the dedicated `somafoodtracking` agent profile.
"""
from __future__ import annotations

import hashlib
import logging
import time

from django.conf import settings
from django.db import transaction

from apps.ai.adapters import AgentUnavailable, get_agent_client
from apps.ai.models import AIChatSession, AIInteraction
from apps.core.models import Tenant

logger = logging.getLogger(__name__)

AGENT_PROFILE = "somafoodtracking"  # the dedicated profile (see ADR-SFT-006)
DEFAULT_LIFETIME_HOURS = 24.0

GUIDANCE = (
    "You are SOMA AI, the intelligence layer of SomaFoodTracking (by somatech.dev), "
    "a farm-to-fork food traceability platform (CTE/KDE, GS1, recall management, "
    "cannabis seed-to-sale overlays). Be precise, factual and concise. "
    "Never invent traceability data; say explicitly when data is missing. "
    "You may use your tools and internet access to verify facts."
)


# --- the user's single chat window (DEC-L28) ---------------------------------
def _locked_open_session(tenant: Tenant, actor: str) -> AIChatSession:
    """The (only) open chat for this tenant+user, created on first use.

    Row-locked so concurrent turns for the same user serialize into the window
    in order — one conversation, never interleaved duplicates.
    """
    session = (
        AIChatSession.objects.select_for_update()
        .filter(tenant=tenant, actor=actor, status=AIChatSession.OPEN)
        .first()
    )
    return session or AIChatSession.objects.create(tenant=tenant, actor=actor)


def _flush_pending_terminations(client) -> None:
    """Retry agent-side deletions that failed at 'Clear chat history' time.

    Honest recovery, never silent loss: the chat was already cleared locally;
    this completes the remote half as soon as the agent is reachable again.
    """
    pending = AIChatSession.objects.filter(
        remote_cleanup_pending=True, status=AIChatSession.CLOSED
    ).exclude(context_id="")
    for session in pending:
        try:
            client.terminate_chat(session.context_id)
        except AgentUnavailable:
            continue  # still unreachable — stays pending, retried next time
        session.remote_cleanup_pending = False
        session.save(update_fields=["remote_cleanup_pending"])


def _engage(
    tenant: Tenant,
    capability: str,
    subject: str,
    actor: str,
    task: str,
    lifetime_hours: float = DEFAULT_LIFETIME_HOURS,
) -> dict:
    """One real conversation turn inside the user's persistent chat window.

    The window is reused across turns and capabilities (DEC-L28). The agent's
    returned `context_id` is always persisted — if the agent rotates or forgets
    the window, we follow it honestly instead of assuming.
    """
    client = get_agent_client()
    _flush_pending_terminations(client)
    message = f"{GUIDANCE}\n\n---\nTask ({capability}): {task}"
    started = time.monotonic()
    session: AIChatSession | None = None
    try:
        with transaction.atomic():
            session = _locked_open_session(tenant, actor)
            reply = client.send_message(
                message,
                context_id=session.context_id,
                lifetime_hours=lifetime_hours,
                project_name=settings.SOMA.get("AI_PROJECT_NAME", "somafoodtracking"),
                agent_profile=AGENT_PROFILE,
            )
            session.context_id = reply.context_id  # rotation/expiry handled
            session.turn_count += 1
            session.save(update_fields=["context_id", "turn_count", "last_used_at"])
            response = reply.response
            new_context = reply.context_id
    except AgentUnavailable:
        latency_ms = int((time.monotonic() - started) * 1000)
        if session is not None and not AIChatSession.objects.filter(pk=session.pk).exists():
            # The failed turn rolled back the window it had just opened — the
            # audit must never reference a session that never committed.
            session = None
        _audit(tenant, capability, subject, actor, message, "", False, latency_ms, session)
        raise
    latency_ms = int((time.monotonic() - started) * 1000)
    _audit(
        tenant,
        capability,
        subject,
        actor,
        message,
        new_context,
        True,
        latency_ms,
        session,
    )
    return {
        "status": "ok",
        "capability": capability,
        "subject": subject,
        "response": response,
        "context_id": new_context,
        "session_id": session.id,
    }


def reset_session(tenant: Tenant, actor: str) -> dict:
    """'Clear chat history' (the agent-settings button) — the ONLY clear path.

    Removes the user's whole conversation: locally (window closed) and on the
    agent (chat terminated). If the agent is unreachable at that moment, the
    local clear still happens (the user's intent is binding) and the remote
    deletion is honestly reported as pending — retried on the next turn.
    """
    try:
        client = get_agent_client()
    except AgentUnavailable:
        client = None  # no key configured — the LOCAL clear still honours intent
    with transaction.atomic():
        session = (
            AIChatSession.objects.select_for_update()
            .filter(tenant=tenant, actor=actor, status=AIChatSession.OPEN)
            .first()
        )
        if session is None:
            return {"status": "no_conversation", "actor": actor}
        previous_context = session.context_id
        session.status = AIChatSession.CLOSED
        if not previous_context:
            # No agent-side chat exists (window opened but never reached the
            # agent) — there is nothing to delete remotely.
            session.save(update_fields=["status", "last_used_at"])
            return {
                "status": "deleted",
                "actor": actor,
                "previous_context_id": previous_context,
            }
        try:
            if client is None:
                raise AgentUnavailable("no agent client configured")
            client.terminate_chat(previous_context)
        except AgentUnavailable:
            session.remote_cleanup_pending = True
            session.save(update_fields=["status", "remote_cleanup_pending", "last_used_at"])
            return {
                "status": "closed_remote_pending",
                "actor": actor,
                "previous_context_id": previous_context,
                "detail": "Chat cleared locally; agent-side deletion is pending and will be "
                "retried automatically.",
            }
        session.save(update_fields=["status", "last_used_at"])
    return {"status": "deleted", "actor": actor, "previous_context_id": previous_context}


def end_conversation(tenant: Tenant, lot_ref: str = "", actor: str = "") -> dict:
    """Legacy API shape — now exactly `reset_session` (DEC-L28).

    One chat per tenant+user means there is no per-thread teardown anymore:
    this clears the user's whole chat history, same as the settings button.
    """
    return reset_session(tenant, actor)


def _audit(
    tenant: Tenant,
    capability: str,
    subject: str,
    actor: str,
    message: str,
    context_id: str,
    ok: bool,
    latency_ms: int,
    session: AIChatSession | None = None,
) -> None:
    AIInteraction.objects.create(
        tenant=tenant,
        session=session,
        capability=capability,
        subject=subject,
        actor=actor,
        prompt_digest=hashlib.sha256(message.encode()).hexdigest(),
        context_id=context_id,
        model="agent-zero",
        ok=ok,
        latency_ms=latency_ms,
    )


# --- capability 1: assisted capture -----------------------------------------
def assist_capture(tenant: Tenant, free_text: str, cte_type: str = "", actor: str = "") -> dict:
    """Operator describes the event in free text → the agent proposes the envelope."""
    task = (
        f"Operator capture assistance. CTE type: {cte_type or 'infer from the notes'}. "
        f"Operator notes: '{free_text}'. "
        "Read the traceability CTE/KDE catalog of this platform, then return ONLY a "
        'JSON object: {{"cte_type": ..., "kdes": {{...}}}} filling every required KDE. '
        "If information is missing, put null values and list what the operator must supply."
    )
    return _engage(tenant, "assist_capture", cte_type or "general", actor, task)


# --- capability 2: consumer product story ------------------------------------
def lot_story(tenant: Tenant, lot_ref: str, actor: str = "") -> dict:
    """Consumer narrative for the TrustQR journey — grounded in real recorded events."""
    from apps.traceability.models import EventLot, Lot

    lot = Lot.objects.filter(tenant=tenant, lot_ref=lot_ref).first()
    if lot is None:
        return {
            "status": "not_found",
            "subject": lot_ref,
            "response": f"No traceability data for lot '{lot_ref}'.",
            "context_id": "",
        }
    facts = []
    for link in (
        EventLot.objects.filter(lot=lot).select_related("event").order_by("event__occurred_at")
    ):
        e = link.event
        facts.append(
            f"{e.cte_type} @ {e.occurred_at:%Y-%m-%d %H:%M} UTC "
            f"(recorded {e.recorded_at:%Y-%m-%d}, status {e.status})"
        )
    fact_block = "\n".join(facts) or "no recorded events"
    task = (
        f"Write a warm, honest 3-sentence consumer-facing product story for lot "
        f"{lot_ref} ({lot.product.name if lot.product else 'product'}). Use ONLY these "
        f"verified events and do not embellish:\n{fact_block}"
    )
    return _engage(tenant, "lot_story", lot_ref, actor, task)


# --- capability 3: recall risk analysis ---------------------------------------
def recall_risk(tenant: Tenant, recall_id: str, actor: str = "") -> dict:
    from apps.recall.models import Recall

    recall = Recall.objects.filter(tenant=tenant, id=recall_id).first()
    if recall is None:
        return {
            "status": "not_found",
            "subject": recall_id,
            "response": f"No recall '{recall_id}'.",
            "context_id": "",
        }
    lots = ", ".join(recall.lots.values_list("lot_ref", flat=True)) or "none linked"
    task = (
        f"Recall risk assessment. Title: {recall.title}. Severity: {recall.severity}. "
        f"Reason: {recall.reason}. Lots linked: {lots}. "
        "Provide: (1) blast radius across the supply chain, (2) likely affected "
        "channels/markets, (3) three concrete next actions ranked by urgency."
    )
    return _engage(tenant, "recall_risk", recall_id, actor, task)


# --- capability 4: traceability Q&A -------------------------------------------
def ask(tenant: Tenant, question: str, lot_ref: str = "", actor: str = "") -> dict:
    subject = lot_ref or "general"
    task = f"Answer this traceability question: {question}"
    if lot_ref:
        task += f" (Context lot: {lot_ref} — you may use your tools to inspect its journey.)"
    # The chat is the user's persistent window (DEC-L28): follow-ups naturally
    # continue here; only "Clear chat history" starts a new conversation.
    return _engage(tenant, "ask", subject, actor, task)
