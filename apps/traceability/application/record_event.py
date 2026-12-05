# SPDX-License-Identifier: Apache-2.0
"""Traceability application services — orchestration without framework coupling.

`record_event` is the core use case (FR-SFT-01): validate the envelope, resolve lots,
append to the per-tenant hash chain, and enqueue ledger anchoring via the outbox.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from django.db import transaction

from apps.core.models import OutboxEntry, Tenant
from apps.traceability.domain.events import (
    STATUS_QUARANTINED,
    STATUS_RECORDED,
    EventEnvelope,
    ValidationResult,
    validate_envelope,
)
from apps.traceability.domain.hashing import GENESIS_HASH, event_hash
from apps.traceability.models import Event, EventLot, Lot, LotRelation


class EventValidationError(Exception):
    """Raised when the envelope fails domain validation — maps to RFC 9457 422."""

    def __init__(self, result: ValidationResult):
        self.result = result
        super().__init__("; ".join(issue.message for issue in result.errors))


@dataclass(frozen=True)
class RecordedEvent:
    event_id: str
    status: str
    event_hash: str
    warnings: tuple[str, ...]


def _resolve_lot(tenant: Tenant, lot_ref: str) -> Lot:
    lot, _ = Lot.objects.get_or_create(tenant=tenant, lot_ref=lot_ref)
    return lot


@transaction.atomic
def record_event(
    envelope: EventEnvelope,
    *,
    late_skew_hours: float = 72.0,
    tolerance_pct: float = 0.5,
    idempotency_key: str = "",
) -> RecordedEvent:
    # Serialize appends per tenant on the tenant row (architect F-02): the
    # chain head read-modify-write below must never interleave with a
    # concurrent record_event for the same tenant. The DB constraints
    # (uniq_tenant_chain_index / uniq_tenant_idem_key) are the backstop.
    tenant = Tenant.objects.select_for_update().get(slug=envelope.tenant_slug, is_active=True)

    # Idempotency: same key within a tenant returns the original record (SFT-07 §2).
    if idempotency_key:
        existing = Event.objects.filter(tenant=tenant, idempotency_key=idempotency_key).first()
        if existing is not None:
            return RecordedEvent(existing.id, existing.status, existing.event_hash,
                                 tuple(existing.warnings or ()))

    result = validate_envelope(envelope, late_skew_hours=late_skew_hours,
                              tolerance_pct=tolerance_pct)
    if not result.ok:
        raise EventValidationError(result)

    occurred = envelope.parse_occurred_at() or datetime.now(timezone.utc)
    late = any(w.code == "late_event" for w in result.warnings)

    # Append to the per-tenant hash chain (NFR-SFT-11).
    last = Event.objects.filter(tenant=tenant).order_by("-chain_index").first()
    prev_hash = last.event_hash if last else GENESIS_HASH
    chain_index = (last.chain_index + 1) if last else 1

    payload = {
        "tenant": tenant.slug,
        "cte_type": envelope.cte_type,
        "occurred_at": occurred.isoformat(),
        "kdes": envelope.kdes,
        "inputs": list(envelope.inputs),
        "outputs": list(envelope.outputs),
    }
    digest = event_hash(prev_hash, payload)

    event = Event.objects.create(
        tenant=tenant,
        cte_type=envelope.cte_type,
        occurred_at=occurred,
        status=STATUS_QUARANTINED if late else STATUS_RECORDED,
        kdes=envelope.kdes,
        raw_envelope=payload,
        source=envelope.source,
        prev_hash=prev_hash,
        event_hash=digest,
        chain_index=chain_index,
        correlation_id=envelope.correlation_id,
        idempotency_key=idempotency_key,
        external_ref=envelope.external_ref,
        warnings=[w.code for w in result.warnings],
    )

    in_lots: list[Lot] = []
    out_lots: list[Lot] = []
    for side, lots in ((EventLot.SIDE_INPUT, envelope.inputs),
                       (EventLot.SIDE_OUTPUT, envelope.outputs)):
        for entry in lots:
            lot = _resolve_lot(tenant, str(entry.get("lot_ref", "")))
            EventLot.objects.create(
                event=event,
                lot=lot,
                side=side,
                quantity=entry.get("qty"),
                unit=str(entry.get("uom", "")),
            )
            (in_lots if side == EventLot.SIDE_INPUT else out_lots).append(lot)

    # Genealogy edges (FR-SFT-05, architect F-06): every input→output pairing of
    # one event is a LotRelation, so recalls can traverse the blast radius.
    relation = (LotRelation.REL_MERGE if len(in_lots) > 1 else
                LotRelation.REL_SPLIT if len(out_lots) > 1 else
                LotRelation.REL_TRANSFORMATION)
    for parent in in_lots:
        for child in out_lots:
            LotRelation.objects.get_or_create(
                tenant=tenant, parent=parent, child=child, relation=relation,
                defaults={"event": event},
            )

    # Ledger anchoring is asynchronous (ADR-SFT-001): outbox → Celery → Fabric adapter.
    OutboxEntry.objects.create(
        tenant=tenant,
        event_type="event.anchor",
        payload={"event_id": event.id, "event_hash": digest},
    )

    return RecordedEvent(event.id, event.status, digest,
                         tuple(w.code for w in result.warnings))
