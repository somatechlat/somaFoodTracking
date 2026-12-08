# SPDX-License-Identifier: Apache-2.0
"""FIFO lot allocation — the core farm-stock algorithm (SFT-24 FR-SFT-70).

Allocates a sold quantity across production lots oldest-first so stock is drawn
from the earliest lot (first-in, first-out), returning the exact lots consumed
for the trace chain and any shortfall when stock is insufficient.

Pure function: batches are supplied in FIFO order (oldest first); the DB-backed
service computes per-lot availability and orders them. Keeping this pure makes
the allocation rule trivially auditable and testable.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from apps.traceability.models import Lot
from decimal import Decimal


@dataclass(frozen=True)
class Allocation:
    """A single lot draw: `quantity` taken from lot `ref`."""

    ref: str
    quantity: Decimal


@dataclass(frozen=True)
class FIFOResult:
    """Outcome of a FIFO draw: ordered allocations + any shortfall."""

    allocations: list[Allocation]
    shortfall: Decimal


def allocate_fifo(
    batches: Sequence[tuple[str, Decimal]] | Iterable[tuple[str, Decimal]],
    quantity: Decimal,
) -> FIFOResult:
    """Draw `quantity` across `batches` = [(ref, available), ...] oldest-first.

    Exhausted batches are skipped. Returns allocations in FIFO order and the
    unsatisfied remainder as `shortfall` (Decimal("0") when fully satisfied).
    """
    requested = Decimal(quantity)
    if requested <= 0:
        return FIFOResult([], Decimal(0))

    remaining = requested
    allocations: list[Allocation] = []
    for ref, available in batches:
        if remaining <= 0:
            break
        take = min(Decimal(available), remaining)
        if take > 0:
            allocations.append(Allocation(ref, take))
            remaining -= take

    shortfall = remaining if remaining > 0 else Decimal(0)
    return FIFOResult(allocations, shortfall)


# --- DB-backed draw against real production lots --------------------------


@dataclass(frozen=True)
class LotAllocation:
    """A drawn quantity from a concrete production `lot`."""

    lot: Lot
    quantity: Decimal


@dataclass(frozen=True)
class StockDraw:
    """Outcome of a FIFO draw over live lots: real allocations + shortfall."""

    allocations: list[LotAllocation]
    shortfall: Decimal


def compute_fifo_allocations(*, tenant, product, quantity) -> StockDraw:
    """Allocate `quantity` of `product` across available active lots, oldest-first.

    Available per lot = produced `quantity` − already-consumed (`PosLotAllocation`),
    so consumption is a non-destructive ledger and the produced record is kept.
    Recalled/transformed/other-product lots are excluded. Returns the concrete
    lots drawn (for the trace chain) plus any shortfall.
    """
    from django.db.models import Sum

    from apps.pos.models import PosLotAllocation
    from apps.traceability.models import Lot

    lots = list(
        Lot.objects.filter(tenant=tenant, product=product, status=Lot.STATUS_ACTIVE).order_by(
            "created_at", "id"
        )
    )
    consumed_map = (
        {
            row["lot_id"]: row["total"]
            for row in (
                PosLotAllocation.objects.filter(tenant=tenant, lot_id__in=[lot.id for lot in lots])
                .values("lot_id")
                .annotate(total=Sum("quantity"))
            )
        }
        if lots
        else {}
    )

    batches: list[tuple[str, Decimal]] = []
    by_id: dict[str, Lot] = {}
    for lot in lots:
        produced = Decimal(lot.quantity or 0)
        consumed = Decimal(consumed_map.get(lot.id, 0) or 0)
        by_id[str(lot.id)] = lot
        batches.append((str(lot.id), produced - consumed))

    result = allocate_fifo(batches, quantity)
    allocations = [LotAllocation(by_id[draw.ref], draw.quantity) for draw in result.allocations]
    return StockDraw(allocations, result.shortfall)
