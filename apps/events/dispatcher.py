# SPDX-License-Identifier: Apache-2.0
"""Outbox dispatcher — the Postgres -> Kafka relay (docs/30 §3.1.6, §4).

Semantics:
  * Rows are claimed with `select_for_update(skip_locked=True)`, so parallel
    workers never double-publish a row.
  * A row is marked `published` ONLY after the broker acknowledged the produce.
    If the process dies between ack and commit the row is republished with the
    SAME message key (the event id) and consumers dedupe — at-least-once on the
    wire, effective exactly-once on read models (docs/30 §3.1.6).
  * Failures retry with exponential backoff (`backoff_seconds`) up to
    SOMA_OUTBOX_MAX_ATTEMPTS; the row then becomes `dead` and is produced to
    `soma.events.dlq` together with the error. If even the DLQ produce fails,
    the failure is appended to `last_error` and the complete payload stays in
    the row — never silent loss.

Topic model and placement rules: see `apps.events.kafka_client` (ONE topic
`soma.events` + `soma.events.dlq`, event_type in headers; message key = event
id; partition derived from the tenant/RUC partition key).
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.events import kafka_client
from apps.events.kafka_client import partition_for  # re-export: placement API
from apps.events.models import OutboxEvent

__all__ = [
    "DispatchResult",
    "backoff_seconds",
    "dispatch_pending",
    "dlq_envelope",
    "event_envelope",
    "message_key",
    "partition_for",
]

#: Oversized payloads are referenced in the DLQ notice instead of copied, so
#: the notice stays within the broker's message limit. The complete payload
#: always remains in the outbox row (`outbox_ref` = the event id).
DLQ_PAYLOAD_INLINE_BYTES = 256 * 1024


@dataclass(frozen=True)
class DispatchResult:
    """Honest outcome counters for one dispatcher run."""

    published: int
    retried: int
    dead: int


def backoff_seconds(attempts: int, base_s: float) -> float:
    """Exponential backoff for the next try: base * 2**(attempts-1)."""
    if attempts < 1:
        raise ValueError(f"attempts must be >= 1, got {attempts}")
    return base_s * (2 ** (attempts - 1))


def message_key(event: OutboxEvent) -> bytes:
    """Kafka message key = event id (the consumer-side idempotency key)."""
    return str(event.id).encode("utf-8")


def event_envelope(event: OutboxEvent) -> dict[str, Any]:
    """The Kafka message value for a domain event (self-describing envelope)."""
    return {
        "event_id": str(event.id),
        "event_type": event.event_type,
        "aggregate_type": event.aggregate_type,
        "aggregate_id": event.aggregate_id,
        "tenant_id": event.tenant_id,
        "ruc": event.ruc,
        "occurred_at": event.occurred_at.isoformat(),
        "payload": event.payload,
        "headers": event.headers,
    }


def event_headers(event: OutboxEvent) -> dict[str, str]:
    """Kafka headers: caller headers first, reserved keys always authoritative."""
    headers = {str(k): str(v) for k, v in (event.headers or {}).items()}
    headers.update(
        {
            "event_id": str(event.id),
            "event_type": event.event_type,
            "aggregate_type": event.aggregate_type,
            "aggregate_id": event.aggregate_id,
            "tenant_id": event.tenant_id or "system",
            "ruc": event.ruc,
            "occurred_at": event.occurred_at.isoformat(),
        }
    )
    return headers


def dlq_envelope(event: OutboxEvent, error: str) -> dict[str, Any]:
    """DLQ notice: the error plus the event; oversize payloads become a pointer."""
    payload_json = json.dumps(event.payload, sort_keys=True).encode("utf-8")
    truncated = len(payload_json) > DLQ_PAYLOAD_INLINE_BYTES
    return {
        "event_id": str(event.id),
        "event_type": event.event_type,
        "tenant_id": event.tenant_id,
        "ruc": event.ruc,
        "aggregate_type": event.aggregate_type,
        "aggregate_id": event.aggregate_id,
        "occurred_at": event.occurred_at.isoformat(),
        "partition_key": event.partition_key,
        "attempts": event.attempts,
        "error": error,
        "failed_at": timezone.now().isoformat(),
        "payload": None if truncated else event.payload,
        "payload_truncated": truncated,
        "payload_sha256": hashlib.sha256(payload_json).hexdigest(),
        "payload_bytes": len(payload_json),
        "outbox_ref": str(event.id),
    }


def dispatch_pending(
    *, batch_size: int | None = None, config: Mapping[str, Any] | None = None
) -> DispatchResult:
    """Relay due pending rows to Kafka. Safe to run concurrently (row locks)."""
    cfg: Mapping[str, Any] = config if config is not None else settings.SOMA_EVENTS
    limit = int(batch_size if batch_size is not None else cfg["OUTBOX_BATCH_SIZE"])
    now = timezone.now()

    producer = kafka_client.build_producer(cfg)
    prep_error: Exception | None = None
    try:
        kafka_client.ensure_topics(cfg)
    except kafka_client.KafkaUnavailable as exc:
        # Honest degradation: every due row still gets a real attempt and an
        # honest error; nothing is skipped or silently marked published.
        prep_error = exc

    due_ids = list(
        OutboxEvent.objects.filter(status=OutboxEvent.STATUS_PENDING, next_attempt_at__lte=now)
        .order_by("next_attempt_at", "created_at")
        .values_list("id", flat=True)[:limit]
    )

    published = retried = dead = 0
    for event_id in due_ids:
        with transaction.atomic():
            event = (
                OutboxEvent.objects.select_for_update(skip_locked=True)
                .filter(id=event_id, status=OutboxEvent.STATUS_PENDING)
                .first()
            )
            if event is None:
                continue  # claimed by another worker
            try:
                if prep_error is not None:
                    raise kafka_client.PublishError(f"Kafka unavailable: {prep_error}")
                kafka_client.publish(
                    cfg,
                    topic=str(cfg["KAFKA_EVENTS_TOPIC"]),
                    key=message_key(event),
                    value=json.dumps(event_envelope(event)).encode("utf-8"),
                    headers=event_headers(event),
                    partition_key=event.partition_key,
                    producer=producer,
                )
            except kafka_client.PublishError as exc:
                event.attempts += 1
                event.last_error = str(exc)
                if event.attempts >= int(cfg["OUTBOX_MAX_ATTEMPTS"]):
                    event.status = OutboxEvent.STATUS_DEAD
                    event.last_error = _publish_dead_letter(cfg, producer, event, str(exc))
                    dead += 1
                else:
                    event.next_attempt_at = timezone.now() + timedelta(
                        seconds=backoff_seconds(event.attempts, float(cfg["OUTBOX_BACKOFF_BASE_S"]))
                    )
                    retried += 1
                event.save(update_fields=["status", "attempts", "last_error", "next_attempt_at"])
            else:
                event.status = OutboxEvent.STATUS_PUBLISHED
                event.published_at = timezone.now()
                event.attempts += 1
                event.last_error = ""
                event.save(update_fields=["status", "published_at", "attempts", "last_error"])
                published += 1
    return DispatchResult(published=published, retried=retried, dead=dead)


def _publish_dead_letter(
    cfg: Mapping[str, Any], producer: Any, event: OutboxEvent, error: str
) -> str:
    """Produce the DLQ notice; record a DLQ failure honestly on top of the error."""
    try:
        kafka_client.publish(
            cfg,
            topic=str(cfg["KAFKA_DLQ_TOPIC"]),
            key=message_key(event),
            value=json.dumps(dlq_envelope(event, error)).encode("utf-8"),
            headers={
                "event_id": str(event.id),
                "event_type": event.event_type,
                "x-dlq": "true",
                "x-dlq-attempts": str(event.attempts),
            },
            partition_key=event.partition_key,
            producer=producer,
        )
    except kafka_client.PublishError as dlq_exc:
        return f"{error} | DLQ publish failed: {dlq_exc}"
    return error
