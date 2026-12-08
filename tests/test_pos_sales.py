# SPDX-License-Identifier: Apache-2.0
"""POS sale recording (SFT-24 Part A) — FIFO lot draw + margin + trace seam.

`record_sale` is the operational heart of the POS: it FIFO-allocates production
lots per line, computes totals + margin, and writes the consumption ledger that
ties every unit sold back to its lot (the trace seam). It refuses atomically when
stock is insufficient — you cannot sell what you do not have.
"""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.catalog.models import ProductProfile
from apps.pos.models import PosLotAllocation, PosSale
from apps.pos.sales import InsufficientStockError, SaleLineInput, record_sale
from apps.traceability.models import Lot


@pytest.fixture()
def product(tenant):
    return ProductProfile.objects.create(tenant=tenant, name="Andean Blueberries 250g")


def _make_lot(tenant, product, lot_ref, qty, age_minutes=0):
    lot = Lot.objects.create(
        tenant=tenant,
        lot_ref=lot_ref,
        product=product,
        quantity=Decimal(qty),
        unit="kg",
        status=Lot.STATUS_ACTIVE,
    )
    Lot.objects.filter(pk=lot.pk).update(created_at=timezone.now() - timedelta(minutes=age_minutes))
    lot.refresh_from_db()
    return lot


def test_record_sale_allocates_fifo_and_computes_margin(tenant, product):
    _make_lot(tenant, product, "LOT-A", "10", age_minutes=120)
    _make_lot(tenant, product, "LOT-B", "10", age_minutes=10)

    recorded = record_sale(
        tenant=tenant,
        lines=[
            SaleLineInput(
                product=product,
                quantity=Decimal(12),
                unit_price=Decimal("3.00"),
                unit_cost=Decimal("1.00"),
            )
        ],
    )

    assert recorded.total == Decimal("36.00")
    assert recorded.cost == Decimal("12.00")
    assert recorded.margin == Decimal("24.00")

    line = recorded.lines[0]
    assert [(a.lot.lot_ref, a.quantity) for a in line.allocations] == [
        ("LOT-A", Decimal(10)),
        ("LOT-B", Decimal(2)),
    ]
    # consumption ledger rows link to the sale line (audit + trace seam)
    assert PosLotAllocation.objects.filter(sale_line=line.sale_line).count() == 2


def test_record_sale_refuses_insufficient_stock_atomically(tenant, product):
    _make_lot(tenant, product, "LOT-A", "5", age_minutes=1)

    with pytest.raises(InsufficientStockError):
        record_sale(
            tenant=tenant,
            lines=[
                SaleLineInput(
                    product=product,
                    quantity=Decimal(10),
                    unit_price=Decimal("3.00"),
                    unit_cost=Decimal("1.00"),
                )
            ],
        )

    assert PosSale.objects.count() == 0
    assert PosLotAllocation.objects.count() == 0


def test_multi_line_same_product_draws_cumulatively(tenant, product):
    _make_lot(tenant, product, "LOT-A", "10", age_minutes=1)

    # Two lines of the same product 6 + 6 = 12 > 10 available -> refuse, no oversell.
    with pytest.raises(InsufficientStockError):
        record_sale(
            tenant=tenant,
            lines=[
                SaleLineInput(
                    product=product,
                    quantity=Decimal(6),
                    unit_price=Decimal("3.00"),
                    unit_cost=Decimal("1.00"),
                ),
                SaleLineInput(
                    product=product,
                    quantity=Decimal(6),
                    unit_price=Decimal("3.00"),
                    unit_cost=Decimal("1.00"),
                ),
            ],
        )
    assert PosSale.objects.count() == 0
    assert PosLotAllocation.objects.count() == 0
