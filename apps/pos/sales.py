# SPDX-License-Identifier: Apache-2.0
"""POS sale recording (SFT-24 Part A, FR-SFT-70/72).

`record_sale` is the operational heart of the POS: FIFO-allocates production lots
per line (cumulatively, so a multi-line sale can never oversell), computes totals
+ margin, and writes the consumption ledger that ties every unit sold back to its
lot (the trace seam). It refuses atomically when stock is insufficient.

The fiscal/inventory record is Odoo's (ADR-SFT-007); this records the operational
sale + trace. Posting to Odoo (inventory decrement + SRI voucher) is a later step
via the transactional outbox.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from django.db import transaction

if TYPE_CHECKING:
    from apps.catalog.models import ProductProfile
    from apps.traceability.models import Lot
from django.db.models import Sum

from apps.pos.fifo import LotAllocation, allocate_fifo
from apps.pos.models import PosLotAllocation, PosSale, PosSaleLine
from apps.traceability.models import Lot


class InsufficientStockError(Exception):
    """Raised when a sale line asks for more than the available lot stock."""

    def __init__(self, product, requested, available):
        self.product = product
        self.requested = Decimal(requested)
        self.available = Decimal(available)
        super().__init__(
            f"Insufficient stock for {getattr(product, 'name', product)}: "
            f"requested {self.requested}, available {self.available}"
        )


@dataclass(frozen=True)
class SaleLineInput:
    """A line the cashier is selling."""

    product: ProductProfile
    quantity: Decimal
    unit_price: Decimal
    unit_cost: Decimal = Decimal(0)
    unit: str = ""


@dataclass(frozen=True)
class RecordedLine:
    """A persisted sale line with its FIFO lot draw + margin."""

    sale_line: PosSaleLine
    allocations: list[LotAllocation]
    line_total: Decimal
    line_cost: Decimal
    line_margin: Decimal


@dataclass(frozen=True)
class RecordedSale:
    """A persisted sale with its lines, totals, and margin."""

    sale: PosSale
    lines: list[RecordedLine]
    total: Decimal
    cost: Decimal
    margin: Decimal


def record_sale(
    *,
    tenant,
    lines: list[SaleLineInput],
    organization=None,
    customer_ref: str = "",
    currency: str = "USD",
) -> RecordedSale:
    """Record a sale, FIFO-drawing lots and computing margin.

    Raises `InsufficientStockError` (before any write) if any line cannot be fully
    allocated. The whole sale is all-or-nothing: you cannot sell what you lack.
    """
    for line in lines:
        if Decimal(line.quantity) <= 0:
            raise ValueError("sale line quantity must be positive")

    pools = _build_pools(tenant, lines)

    # Draw every line first (in-memory, cumulative). Any shortfall aborts before writes.
    draws: list[tuple[SaleLineInput, list[tuple[Lot, Decimal]]]] = []
    for line in lines:
        pool = pools[_key(line.product)]
        allocated, shortfall = _draw(pool, line.quantity)
        if shortfall > 0:
            raise InsufficientStockError(
                line.product, line.quantity, sum(qty for _, qty in allocated)
            )
        draws.append((line, allocated))

    with transaction.atomic():
        sale = PosSale.objects.create(
            tenant=tenant,
            organization=organization,
            customer_ref=customer_ref,
            status=PosSale.STATUS_RECORDED,
            currency=currency,
        )
        total = Decimal(0)
        cost = Decimal(0)
        recorded_lines: list[RecordedLine] = []
        for line, allocated in draws:
            qty = Decimal(line.quantity)
            line_total = qty * Decimal(line.unit_price)
            line_cost = qty * Decimal(line.unit_cost)
            line_margin = line_total - line_cost
            sale_line = PosSaleLine.objects.create(
                tenant=tenant,
                sale=sale,
                product=line.product,
                quantity=qty,
                unit=line.unit,
                unit_price=Decimal(line.unit_price),
                line_total=line_total,
                unit_cost=Decimal(line.unit_cost),
                line_cost=line_cost,
                line_margin=line_margin,
            )
            lot_allocations = []
            for lot, aqty in allocated:
                PosLotAllocation.objects.create(
                    tenant=tenant,
                    lot=lot,
                    sale_line=sale_line,
                    quantity=aqty,
                    source=PosLotAllocation.SOURCE_SALE,
                )
                lot_allocations.append(LotAllocation(lot, aqty))
            total += line_total
            cost += line_cost
            recorded_lines.append(
                RecordedLine(sale_line, lot_allocations, line_total, line_cost, line_margin)
            )
        sale.total = total
        sale.cost = cost
        sale.margin = total - cost
        sale.save(update_fields=["total", "cost", "margin"])

    return RecordedSale(sale, recorded_lines, total, cost, total - cost)


# --- stock pools (per-product FIFO availability, drawn cumulatively) -------


def _key(product: ProductProfile) -> str:
    return str(product.pk)


def _build_pools(tenant, lines: list[SaleLineInput]) -> dict[str, list[dict[str, Any]]]:
    """Per-product FIFO-ordered availability: produced quantity − already-consumed."""
    product_ids = {line.product.pk for line in lines}
    lots = list(
        Lot.objects.filter(
            tenant=tenant, product_id__in=product_ids, status=Lot.STATUS_ACTIVE
        ).order_by("created_at", "id")
    )
    consumed = {
        row["lot_id"]: row["total"]
        for row in (
            PosLotAllocation.objects.filter(tenant=tenant, lot_id__in=[lot.id for lot in lots])
            .values("lot_id")
            .annotate(total=Sum("quantity"))
        )
    }

    pools: dict[str, list[dict[str, Any]]] = {}
    for line in lines:
        pools.setdefault(_key(line.product), [])
    for lot in lots:
        produced = Decimal(lot.quantity or 0)
        used = Decimal(consumed.get(lot.id, 0) or 0)
        pools[str(lot.product_id)].append({"lot": lot, "available": produced - used})
    return pools


def _draw(
    pool: list[dict[str, Any]], quantity: Decimal
) -> tuple[list[tuple[Lot, Decimal]], Decimal]:
    """Draw `quantity` from a product's running FIFO pool, decrementing availability."""
    batches = [(str(entry["lot"].id), entry["available"]) for entry in pool]
    result = allocate_fifo(batches, quantity)
    by_id = {str(entry["lot"].id): entry for entry in pool}
    allocated: list[tuple[Lot, Decimal]] = []
    for draw in result.allocations:
        entry = by_id[draw.ref]
        entry["available"] -= draw.quantity
        allocated.append((entry["lot"], draw.quantity))
    return allocated, result.shortfall
