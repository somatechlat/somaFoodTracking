# SPDX-License-Identifier: Apache-2.0
"""SOMA AI services — the platform's intelligence, delivered by the real Agent Zero
agent (agente.soma.lat, ADR-SFT-006).

Design rules:
- The agent is a full Agent Zero agent (tools, internet, memory). Its guidance is
  embedded in the message; it may use its own tools to look facts up.
- Conversations continue via Agent Zero `context_id`: one durable context per
  (capability, subject, actor) is reused until its `lifetime_hours` TTL expires
  (never shared between actors — architect F-14).
- **No invented output, ever**: if the agent cannot be reached the caller gets an
  honest `AgentUnavailable` and the UI shows a real error state.
"""
from __future__ import annotations

import hashlib
import logging
import time

from django.conf import settings

from apps.ai.adapters import AgentUnavailable, get_agent_client
from apps.ai.models import AIInteraction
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


def _last_context(tenant: Tenant, capability: str, subject: str, actor: str = "") -> str:
    # Scoped per actor (architect F-14): two users asking about the same subject
    # must never share one agent chat history.
    row = (
        AIInteraction.objects.filter(
            tenant=tenant,
            capability=capability,
            subject=subject,
            actor=actor,
            context_id__gt="",
            ok=True,
        )
        .order_by("-created_at")
        .first()
    )
    return row.context_id if row else ""


def _engage(
    tenant: Tenant,
    capability: str,
    subject: str,
    actor: str,
    task: str,
    lifetime_hours: float = DEFAULT_LIFETIME_HOURS,
    keep_chat: bool = False,
) -> dict:
    """One real conversation turn with the SOMA AI agent. Returns an honest result dict.

    Chat hygiene (perfect interaction management): one-shot capabilities delete
    their agent chat right after the reply (`keep_chat=False`) so the agent's
    history stays clean; only multi-turn conversations keep a context, and the
    caller must close them via `end_conversation` when done.
    """
    client = get_agent_client()
    context_id = _last_context(tenant, capability, subject, actor) if keep_chat else ""
    message = f"{GUIDANCE}\n\n---\nTask ({capability}): {task}"
    started = time.monotonic()
    try:
        reply = client.send_message(
            message,
            context_id=context_id,
            lifetime_hours=lifetime_hours,
            project_name=settings.SOMA.get("AI_PROJECT_NAME", "somafoodtracking"),
            agent_profile=AGENT_PROFILE,
        )
        ok = True
        response = reply.response
        new_context = reply.context_id
    except AgentUnavailable:
        latency_ms = int((time.monotonic() - started) * 1000)
        _audit(tenant, capability, subject, actor, message, context_id, False, latency_ms)
        raise
    latency_ms = int((time.monotonic() - started) * 1000)
    _audit(
        tenant,
        capability,
        subject,
        actor,
        message,
        new_context if keep_chat else "",
        ok,
        latency_ms,
    )
    if not keep_chat:
        # One-shot: the chat is not needed anymore — delete it from the agent.
        try:
            client.terminate_chat(new_context)
        except AgentUnavailable:
            logger.warning("Could not delete one-shot chat %s (agent busy)", new_context)
        new_context = ""
    return {
        "status": "ok",
        "capability": capability,
        "subject": subject,
        "response": response,
        "context_id": new_context,
    }


def _audit(
    tenant: Tenant,
    capability: str,
    subject: str,
    actor: str,
    message: str,
    context_id: str,
    ok: bool,
    latency_ms: int,
) -> None:
    AIInteraction.objects.create(
        tenant=tenant,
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
    # Multi-turn: the chat is kept for follow-ups — close it with end_conversation().
    return _engage(tenant, "ask", subject, actor, task, keep_chat=True)


def end_conversation(tenant: Tenant, lot_ref: str = "", actor: str = "") -> dict:
    """Delete the ask conversation from the agent — call when the Q&A is over.

    Perfect interaction management (ADR-SFT-006): no unneeded chats are left in
    the agent's history.
    """
    subject = lot_ref or "general"
    context_id = _last_context(tenant, "ask", subject, actor)
    if not context_id:
        return {"status": "no_conversation", "subject": subject}
    get_agent_client().terminate_chat(context_id)
    AIInteraction.objects.filter(
        tenant=tenant,
        capability="ask",
        subject=subject,
        actor=actor,
        context_id=context_id,
    ).update(context_id="")
    return {"status": "deleted", "subject": subject}
