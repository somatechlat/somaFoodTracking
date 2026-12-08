# SPDX-License-Identifier: Apache-2.0
"""Traceability persistence — CTE events, lots, genealogy (SFT-06 §2/§4, FR-SFT-03).

The `Event` row is the hash-chained baseline record (ADR-SFT-001 track A).
`raw_envelope` preserves the submitted document; chain fields hold the audit chain.
"""
from __future__ import annotations

from django.db import models

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id


def _gen_evl_id() -> str:
    return prefixed_id("evl")


def _gen_evt_id() -> str:
    return prefixed_id("evt")


def _gen_lot_id() -> str:
    return prefixed_id("lot")


def _gen_rel_id() -> str:
    return prefixed_id("rel")


class Lot(models.Model):
    """A traceable batch / product lot — the node of the genealogy graph (FR-SFT-03)."""

    STATUS_ACTIVE = "active"
    STATUS_CONSUMED = "consumed"
    STATUS_TRANSFORMED = "transformed"
    STATUS_SPLIT = "split"
    STATUS_MERGED = "merged"
    STATUS_RECALLED = "recalled"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_CONSUMED, "Consumed"),
        (STATUS_TRANSFORMED, "Transformed"),
        (STATUS_SPLIT, "Split"),
        (STATUS_MERGED, "Merged"),
        (STATUS_RECALLED, "Recalled"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_lot_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="lots")
    lot_ref = models.CharField(max_length=128, help_text="External lot identifier (KDE batch/lot)")
    product = models.ForeignKey(
        "catalog.ProductProfile",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="lots",
    )
    variety = models.ForeignKey(
        "catalog.Variety", null=True, blank=True, on_delete=models.SET_NULL, related_name="lots"
    )
    organization = models.ForeignKey(
        "directory.Organization",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="lots",
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    quantity = models.DecimalField(max_digits=16, decimal_places=4, null=True, blank=True)
    unit = models.CharField(max_length=20, blank=True)
    attributes = models.JSONField(default=dict, blank=True)

    # Django creates these at runtime; declared for type checkers: the FK
    # attname accessor and the EventLot reverse manager ("event_lots").
    product_id: str | None
    event_lots: models.Manager[EventLot]
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["tenant", "lot_ref"], name="uniq_lot_ref")]

    def __str__(self) -> str:
        return self.lot_ref


class LotRelation(models.Model):
    """Genealogy edge: `child` derives from `parent` via one transformation event (FR-SFT-05)."""

    REL_TRANSFORMATION = "transformation"
    REL_SPLIT = "split"
    REL_MERGE = "merge"
    REL_CHOICES = [
        (REL_TRANSFORMATION, "Transformation"),
        (REL_SPLIT, "Split"),
        (REL_MERGE, "Merge"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_rel_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="lot_relations")
    parent = models.ForeignKey(Lot, on_delete=models.CASCADE, related_name="children")
    child = models.ForeignKey(Lot, on_delete=models.CASCADE, related_name="parents")
    relation = models.CharField(max_length=20, choices=REL_CHOICES, default=REL_TRANSFORMATION)
    event = models.ForeignKey(
        "traceability.Event",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="lot_relations",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["parent", "child", "relation"], name="uniq_lot_relation"
            )
        ]


class Event(models.Model):
    """One hash-chained CTE record (NFR-SFT-11). Chain links are per-tenant (GENESIS = 64 zeros)."""

    STATUS_ACCEPTED = "accepted"
    STATUS_VALIDATED = "validated"
    STATUS_RECORDED = "recorded"
    STATUS_ANCHORED = "anchored"
    STATUS_CONFIRMED = "confirmed"
    STATUS_REJECTED = "rejected"
    STATUS_QUARANTINED = "quarantined"
    STATUS_CHOICES = [
        (STATUS_ACCEPTED, "Accepted"),
        (STATUS_VALIDATED, "Validated"),
        (STATUS_RECORDED, "Recorded"),
        (STATUS_ANCHORED, "Anchored"),
        (STATUS_CONFIRMED, "Confirmed"),
        (STATUS_REJECTED, "Rejected"),
        (STATUS_QUARANTINED, "Quarantined"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_evt_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="events")
    cte_type = models.CharField(max_length=40)
    occurred_at = models.DateTimeField()
    recorded_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACCEPTED)

    kdes = models.JSONField(default=dict, blank=True)
    raw_envelope = models.JSONField(default=dict)
    source = models.JSONField(default=dict, blank=True)

    organization = models.ForeignKey(
        "directory.Organization",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="events",
    )
    facility = models.ForeignKey(
        "directory.Facility",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="events",
    )

    # hash chain (per tenant)
    prev_hash = models.CharField(max_length=64)
    event_hash = models.CharField(max_length=64, unique=True)
    chain_index = models.PositiveBigIntegerField(default=0)

    # ledger anchoring (ADR-SFT-001 track B)
    fabric_tx_id = models.CharField(max_length=128, blank=True)
    fabric_status = models.CharField(max_length=20, blank=True)

    correlation_id = models.CharField(max_length=64, blank=True)
    idempotency_key = models.CharField(max_length=128, blank=True, db_index=True)
    external_ref = models.CharField(max_length=128, blank=True)
    warnings = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["-recorded_at"]
        indexes = [
            models.Index(fields=["tenant", "cte_type", "-occurred_at"]),
            models.Index(fields=["tenant", "idempotency_key"]),
            # REQ-26 query paths (architect F-18): chain-head lookup orders by
            # chain_index; journeys order by occurred_at across CTE types.
            models.Index(fields=["tenant", "chain_index"]),
            models.Index(fields=["tenant", "occurred_at"]),
        ]
        constraints = [
            # Chain integrity (architect F-02): one event per (tenant, chain_index);
            # concurrent appends can never fork the hash chain.
            models.UniqueConstraint(
                fields=["tenant", "chain_index"], name="uniq_tenant_chain_index"
            ),
            # Idempotency (architect F-04): a key replays at most one event per
            # tenant. Partial: events recorded without a key are unconstrained.
            models.UniqueConstraint(
                fields=["tenant", "idempotency_key"],
                condition=~models.Q(idempotency_key=""),
                name="uniq_tenant_idem_key",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.id} [{self.cte_type}] {self.status}"


class EventLot(models.Model):
    """Input/output lot link of one event (FR-SFT-05 conservation checks)."""

    SIDE_INPUT = "input"
    SIDE_OUTPUT = "output"
    SIDE_CHOICES = [(SIDE_INPUT, "Input"), (SIDE_OUTPUT, "Output")]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_evl_id, editable=False)
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="event_lots")
    lot = models.ForeignKey(Lot, on_delete=models.CASCADE, related_name="event_lots")
    side = models.CharField(max_length=10, choices=SIDE_CHOICES)
    quantity = models.DecimalField(max_digits=16, decimal_places=4, null=True, blank=True)
    unit = models.CharField(max_length=20, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["event", "lot", "side"], name="uniq_event_lot_side")
        ]
