# SPDX-License-Identifier: Apache-2.0
"""OutboxEvent — the transactional outbox table (docs/30 §3.1.6, §4).

`OutboxEvent.emit(...)` is the single write path for domain events: it writes a
Postgres row INSIDE the caller's transaction and touches no broker. The domain
change and its event commit together — the transactional-outbox guarantee. The
dispatcher (`apps.events.dispatcher`) relays rows to Kafka at-least-once and
consumers deduplicate by the event id, which is also the Kafka message key.

`id` is the event id AND the idempotency key: emitting the same id twice keeps
the first row (no duplicated history), and a republished row always carries the
same message key so redelivery is harmless for consumers.
"""
from __future__ import annotations

import uuid

from django.db import models
from django.utils import timezone

from apps.core.models import Tenant


class OutboxEvent(models.Model):
    """One domain event awaiting (or finished with) publication to Kafka."""

    STATUS_PENDING = "pending"
    STATUS_PUBLISHED = "published"
    STATUS_DEAD = "dead"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending (not yet acknowledged by the broker)"),
        (STATUS_PUBLISHED, "Published (broker ack)"),
        (STATUS_DEAD, "Dead (retry budget exhausted, sent to the DLQ)"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        Tenant, null=True, blank=True, on_delete=models.CASCADE, related_name="outbox_events"
    )
    # Django creates the FK attname at runtime; declared for type checkers.
    tenant_id: str | None
    ruc = models.CharField(max_length=13, blank=True, default="")
    aggregate_type = models.CharField(max_length=50)
    aggregate_id = models.CharField(max_length=64)
    event_type = models.CharField(max_length=100)
    payload = models.JSONField(default=dict)
    headers = models.JSONField(default=dict)
    occurred_at = models.DateTimeField()
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING)
    #: Publish attempts made so far (success or failure). A failure moves the
    #: row to `dead` once attempts reaches SOMA_OUTBOX_MAX_ATTEMPTS.
    attempts = models.PositiveIntegerField(default=0)
    last_error = models.TextField(blank=True, default="")
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    #: Earliest time the dispatcher may try again (exponential backoff).
    next_attempt_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["created_at"]
        verbose_name_plural = "outbox events"
        indexes = [
            # Dispatcher scan (docs/30 §3.1.6): pending rows due by time.
            models.Index(fields=["status", "next_attempt_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.event_type} {self.aggregate_type}/{self.aggregate_id} [{self.status}]"

    @property
    def partition_key(self) -> str:
        """Kafka partition placement key: tenant/RUC (docs/30 §2 — per-tenant ordering)."""
        return f"{self.tenant_id or 'system'}/{self.ruc or '-'}"

    @classmethod
    def emit(
        cls,
        *,
        tenant: Tenant | None,
        aggregate_type: str,
        aggregate_id: str,
        event_type: str,
        payload: dict | None = None,
        ruc: str = "",
        headers: dict | None = None,
        occurred_at=None,
        event_id: uuid.UUID | None = None,
    ) -> OutboxEvent:
        """Record a domain event (rows only — never a broker call).

        Call this inside the transaction that performs the domain write; both
        commit together. Re-emitting an already known `event_id` returns the
        existing row unchanged (idempotent write path).
        """
        event_id = event_id or uuid.uuid4()
        row, _created = cls.objects.get_or_create(
            id=event_id,
            defaults={
                "tenant": tenant,
                "ruc": ruc,
                "aggregate_type": aggregate_type,
                "aggregate_id": str(aggregate_id),
                "event_type": event_type,
                "payload": payload or {},
                "headers": headers or {},
                "occurred_at": occurred_at or timezone.now(),
            },
        )
        return row
