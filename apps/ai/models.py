# SPDX-License-Identifier: Apache-2.0
"""AI interaction audit trail (SEC-SFT-10: every agent call is attributable).

Only prompt *digests* are stored (no raw PII at rest); `context_id` keeps the
Agent Zero conversation continuity per (capability, subject).
"""
from __future__ import annotations

from django.db import models

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id


def _gen_ai_id() -> str:
    return prefixed_id("ai")


class AIInteraction(models.Model):
    id = models.CharField(primary_key=True, max_length=40, default=_gen_ai_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="ai_interactions")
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
