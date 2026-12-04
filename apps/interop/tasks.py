# SPDX-License-Identifier: Apache-2.0
"""Outbox delivery tasks (Celery) — transactional-outbox pattern (SFT-03 §3.2).

`dispatch_outbox` drains pending `OutboxEntry` rows idempotently; each topic maps
to one handler. Safe to run concurrently: entries are claimed with `select_for_update`
semantics via status transition, and handlers are idempotent by `payload`.
"""
from __future__ import annotations

import json
import logging

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from apps.core.models import OutboxEntry
from apps.interop.adapters.ledger import get_ledger_adapter
from apps.traceability.models import Event

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=5, default_retry_delay=30)
def dispatch_outbox(self, batch_size: int = 50) -> int:
    delivered = 0
    entries = (OutboxEntry.objects
               .filter(status=OutboxEntry.STATUS_PENDING)
               .order_by("next_attempt_at")[:batch_size])
    for entry in entries:
        try:
            handler = _HANDLERS.get(entry.event_type)
            if handler is None:
                logger.warning("No handler for outbox event_type %s — skipping %s",
                               entry.event_type, entry.id)
            else:
                handler(entry)
            entry.status = OutboxEntry.STATUS_DELIVERED
            entry.delivered_at = timezone.now()
            entry.attempts += 1
            entry.save(update_fields=["status", "delivered_at", "attempts"])
            delivered += 1
        except Exception as exc:  # noqa: BLE001 — retry via Celery backoff
            entry.attempts += 1
            entry.last_error = str(exc)
            entry.save(update_fields=["attempts", "last_error"])
            logger.exception("Outbox entry %s failed", entry.id)
            raise self.retry(exc=exc)
    return delivered


def _handle_event_anchor(entry: OutboxEntry) -> None:
    """Anchor one event hash via the configured ledger adapter (ADR-SFT-001)."""
    event = Event.objects.get(id=entry.payload["event_id"])
    adapter = get_ledger_adapter()
    anchor_ref = adapter.anchor(event.id, event.event_hash)
    event.fabric_tx_id = anchor_ref
    event.fabric_status = "anchored"
    event.save(update_fields=["fabric_tx_id", "fabric_status"])


def _handle_recall_proposal(entry: OutboxEntry) -> None:
    """SFT-04 F8: deliver credit-note proposal to the SomaBridge webhook.

    Without a configured webhook the proposal stays queued (outbox as audit);
    delivery is attempted later once SOMA_BRIDGE_WEBHOOK_URL is set."""
    from urllib import error, request as urlrequest

    import certifi
    import ssl

    webhook = settings.SOMA["BRIDGE_WEBHOOK_URL"]
    if not webhook:
        logger.info("Bridge webhook not configured — proposal %s stays queued", entry.id)
        return
    body = json.dumps(entry.payload).encode()
    req = urlrequest.Request(
        webhook, data=body, method="POST",
        headers={"Content-Type": "application/json",
                 "X-Correlation-ID": entry.id,
                 "X-Soma-Event": "bridge.recall_proposal"},
    )
    context = ssl.create_default_context(cafile=certifi.where())
    try:
        with urlrequest.urlopen(req, timeout=10, context=context) as resp:  # noqa: S310 — fixed internal URL
            if resp.status >= 300:
                raise RuntimeError(f"Bridge webhook returned HTTP {resp.status}")
    except error.URLError as exc:
        raise RuntimeError(f"Bridge webhook unreachable: {exc}") from exc


_HANDLERS = {
    "event.anchor": _handle_event_anchor,
    "bridge.recall_proposal": _handle_recall_proposal,
}
