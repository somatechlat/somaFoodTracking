# SPDX-License-Identifier: Apache-2.0
"""Celery entry points for the event outbox pump (runs in sft-worker / sft-beat).

The beat schedule (`somafoodtracking/settings.py`) calls `dispatch_outbox` every
minute so the transactional outbox is drained continuously. The management
command `dispatch_outbox` runs the same dispatcher by hand.
"""
from __future__ import annotations

from celery import shared_task

from apps.events.dispatcher import dispatch_pending


@shared_task
def dispatch_outbox(batch_size: int | None = None) -> dict:
    """Drain due OutboxEvent rows to Kafka (at-least-once; consumers dedupe)."""
    result = dispatch_pending(batch_size=batch_size)
    return {"published": result.published, "retried": result.retried, "dead": result.dead}
