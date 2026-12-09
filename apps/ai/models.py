# SPDX-License-Identifier: Apache-2.0
"""AI chat sessions + interaction audit trail (SEC-SFT-10: every agent call is
attributable).

DEC-L28 (owner, 2026-12-08): TENANT + USER, one open chat per pair — a single
living Agent Zero conversation reused every turn and every capability,
accumulating everything the agent has told and helped that user with. The chat
is cleared ONLY when the user presses "Clear chat history" (the agent-settings
button); nothing else deletes or expires it on our side.

Only prompt *digests* are stored in the audit trail (no raw PII at rest).
"""
from __future__ import annotations

from django.db import models

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id


def _gen_ai_id() -> str:
    return prefixed_id("ai")


def _gen_session_id() -> str:
    return prefixed_id("ais")


class AIChatSession(models.Model):
    """The user's single open chat window with SOMA AI (one per tenant+actor)."""

    OPEN = "open"
    CLOSED = "closed"

    id = models.CharField(primary_key=True, max_length=40, default=_gen_session_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="ai_chat_sessions")
    actor = models.CharField(
        max_length=200,
        help_text="User identity (or scan:<visitor> for consumer TrustQR chats)",
    )
    context_id = models.CharField(
        max_length=64, blank=True, help_text="Agent Zero chat window (persisted across turns)"
    )
    status = models.CharField(
        max_length=16, choices=[(OPEN, "open"), (CLOSED, "closed")], default=OPEN
    )
    turn_count = models.PositiveIntegerField(default=0)
    remote_cleanup_pending = models.BooleanField(
        default=False,
        help_text="Chat was cleared locally but the agent-side deletion still has to succeed",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-last_used_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "actor"],
                condition=models.Q(status="open"),
                name="one_open_ai_chat_per_tenant_actor",
            )
        ]
        indexes = [models.Index(fields=["tenant", "actor", "status"])]


class AIInteraction(models.Model):
    id = models.CharField(primary_key=True, max_length=40, default=_gen_ai_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="ai_interactions")
    session = models.ForeignKey(
        AIChatSession,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="interactions",
    )
    capability = models.CharField(
        max_length=40, help_text="assist_capture | lot_story | recall_risk | ask"
    )
    subject = models.CharField(
        max_length=128, blank=True, help_text="CTE type / lot ref / recall id"
    )
    actor = models.CharField(max_length=200, blank=True)
    prompt_digest = models.CharField(
        max_length=64, blank=True, help_text="SHA-256 of message (no raw PII at rest)"
    )
    context_id = models.CharField(
        max_length=64, blank=True, help_text="Agent Zero chat context (continuity)"
    )
    model = models.CharField(max_length=80, default="agent-zero")
    ok = models.BooleanField(default=True)
    latency_ms = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["tenant", "capability", "subject", "-created_at"])]
