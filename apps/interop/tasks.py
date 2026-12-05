# SPDX-License-Identifier: Apache-2.0
"""Outbox delivery tasks (Celery) — transactional-outbox pattern (SFT-03 §3.2).

`dispatch_outbox` drains due `OutboxEntry` rows. Concurrency-safe (architect F-07):
each entry is claimed with `select_for_update(skip_locked=True)` and moved to
STATUS_RUNNING before its handler runs, so parallel workers never double-deliver.
Failures back off per entry (no batch-wide retry storm) and dead-letter after
MAX_ATTEMPTS — one poison entry cannot block the rest of the batch.
"""
from __future__ import annotations

import json
import logging
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.core.models import OutboxEntry
from apps.interop.adapters.ledger import get_ledger_adapter
from apps.traceability.models import Event

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 8
BACKOFF_BASE_S = 30


class PermanentOutboxFailure(Exception):
    """Handler failure that must not be retried (entry dead-letters immediately)."""


@shared_task(bind=True, max_retries=5, default_retry_delay=30)
def dispatch_outbox(self, batch_size: int = 50) -> int:
    delivered = 0
    now = timezone.now()
    due_ids = list(
        OutboxEntry.objects
        .filter(status__in=[OutboxEntry.STATUS_PENDING, OutboxEntry.STATUS_FAILED],
                next_attempt_at__lte=now)
        .order_by("next_attempt_at")
        .values_list("id", flat=True)[:batch_size]
    )
    for entry_id in due_ids:
        # Claim the entry under a row lock; skip_locked lets parallel workers
        # take other rows instead of double-processing this one (F-07).
        with transaction.atomic():
            entry = (OutboxEntry.objects
                     .select_for_update(skip_locked=True)
                     .filter(id=entry_id,
                             status__in=[OutboxEntry.STATUS_PENDING,
                                         OutboxEntry.STATUS_FAILED])
                     .first())
            if entry is None:
                continue  # claimed by another worker
            entry.status = OutboxEntry.STATUS_RUNNING
            entry.save(update_fields=["status"])

        try:
            handler = _HANDLERS.get(entry.event_type)
            if handler is None:
                raise PermanentOutboxFailure(
                    f"No handler for outbox event_type {entry.event_type}")
            handler(entry)
            entry.status = OutboxEntry.STATUS_DELIVERED
            entry.delivered_at = timezone.now()
            entry.attempts += 1
            entry.save(update_fields=["status", "delivered_at", "attempts"])
            delivered += 1
        except PermanentOutboxFailure as exc:
            entry.attempts += 1
            entry.status = OutboxEntry.STATUS_DEAD
            entry.last_error = str(exc)
            entry.save(update_fields=["status", "attempts", "last_error"])
            logger.error("Outbox entry %s dead (permanent failure): %s", entry.id, exc)
        except Exception as exc:  # noqa: BLE001 — per-entry backoff, batch continues
            entry.attempts += 1
            entry.last_error = str(exc)
            if entry.attempts >= MAX_ATTEMPTS:
                entry.status = OutboxEntry.STATUS_DEAD
            else:
                entry.status = OutboxEntry.STATUS_FAILED
                entry.next_attempt_at = timezone.now() + timedelta(
                    seconds=BACKOFF_BASE_S * (2 ** (entry.attempts - 1)))
            entry.save(update_fields=["status", "attempts", "last_error",
                                      "next_attempt_at"])
            logger.exception("Outbox entry %s failed (attempt %d)",
                             entry.id, entry.attempts)
    return delivered


def _handle_event_anchor(entry: OutboxEntry) -> None:
    """Anchor one event hash via the configured ledger adapter (ADR-SFT-001).

    Honest status only (architect F-05): `anchored` is written solely when the
    adapter returned a real anchor reference. If the configured track cannot
    anchor yet (Fabric SDK pending, R-SFT-013), the event is marked
    `anchor_unavailable` — never `anchored` — and the entry dead-letters with
    the reason recorded.
    """
    event = Event.objects.get(id=entry.payload["event_id"])
    adapter = get_ledger_adapter()
    try:
        anchor_ref = adapter.anchor(event.id, event.event_hash)
    except NotImplementedError as exc:
        event.fabric_status = "anchor_unavailable"
        event.save(update_fields=["fabric_status"])
        raise PermanentOutboxFailure(str(exc)) from exc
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
        # Honest deferral (F-07 semantics): NOT delivered — raise so the entry
        # backs off and is retried once SOMA_BRIDGE_WEBHOOK_URL is configured.
        raise RuntimeError("Bridge webhook not configured — proposal stays queued")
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
