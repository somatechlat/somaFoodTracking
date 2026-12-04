# SPDX-License-Identifier: Apache-2.0
"""Recall services — bridge proposals (SFT-04 F8). Propose only; never issue
fiscal documents from Soma (ADR-SFT-003)."""
from __future__ import annotations

from apps.core.models import OutboxEntry
from apps.recall.models import Recall


def propose_credit_note(recall: Recall) -> OutboxEntry:
    """Queue a credit-note *proposal* for the Odoo bridge (F8)."""
    lots = list(recall.lots.values("lot_ref", "quantity", "unit"))
    return OutboxEntry.objects.create(
        tenant=recall.tenant,
        event_type="bridge.recall_proposal",
        payload={
            "recall_id": recall.id,
            "title": recall.title,
            "severity": recall.severity,
            "reason": recall.reason,
            "lots": lots,
            "action": "credit_note_proposal",
        },
    )
