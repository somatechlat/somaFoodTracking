# SPDX-License-Identifier: Apache-2.0
"""POS FIFO against real `Lot` rows (SFT-24 FR-SFT-70).

Availability per lot = produced `quantity` − already-consumed (`PosLotAllocation`),
drawn oldest-first so the earliest lot sells first (auditable consumption ledger).
"""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.catalog.models import ProductProfile
from apps.pos.fifo import compute_fifo_allocations
from apps.pos.models import PosLotAllocation
from apps.traceability.models import Lot


@pytest.fixture()
def product(tenant):
    return ProductProfile.objects.create(tenant=tenant, name="Andean Blueberries 250g")


def _make_lot(tenant, product, lot_ref, qty, age_minutes):
    lot = Lot.objects.create(
        tenant=tenant,
        lot_ref=lot_ref,
        product=product,
        quantity=Decimal(qty),
        unit="kg",
        status=Lot.STATUS_ACTIVE,
    )
    # FIFO clock is `created_at`; back-date so ordering is deterministic.
    Lot.objects.filter(pk=lot.pk).update(created_at=timezone.now() - timedelta(minutes=age_minutes))
    lot.refresh_from_db()
    return lot


def test_draws_oldest_lot_first_across_lots(tenant, product):
    _make_lot(tenant, product, "LOT-001", "10", age_minutes=120)
    _make_lot(tenant, product, "LOT-002", "10", age_minutes=10)

    draw = compute_fifo_allocations(tenant=tenant, product=product, quantity=Decimal(15))

    assert draw.shortfall == Decimal(0)
    assert [(a.lot.lot_ref, a.quantity) for a in draw.allocations] == [
        ("LOT-001", Decimal(10)),
        ("LOT-002", Decimal(5)),
    ]


def test_respects_prior_consumption(tenant, product):
    oldest = _make_lot(tenant, product, "LOT-001", "10", age_minutes=120)
    _make_lot(tenant, product, "LOT-002", "10", age_minutes=10)
    PosLotAllocation.objects.create(
        tenant=tenant,
        lot=oldest,
        quantity=Decimal(6),
        source="sale",
    )

    draw = compute_fifo_allocations(tenant=tenant, product=product, quantity=Decimal(15))

    # LOT-001 has 4 left (10−6), then LOT-002 covers 10 → 14 drawn, 1 short.
    assert draw.shortfall == Decimal(1)
    assert [(a.lot.lot_ref, a.quantity) for a in draw.allocations] == [
        ("LOT-001", Decimal(4)),
        ("LOT-002", Decimal(10)),
    ]


def test_shortfall_when_insufficient_stock(tenant, product):
    _make_lot(tenant, product, "LOT-001", "10", age_minutes=5)

    draw = compute_fifo_allocations(tenant=tenant, product=product, quantity=Decimal(15))

    assert draw.shortfall == Decimal(5)
    assert [(a.lot.lot_ref, a.quantity) for a in draw.allocations] == [("LOT-001", Decimal(10))]


def test_ignores_recalled_and_other_product_lots(tenant, product):
    _make_lot(tenant, product, "LOT-OK", "10", age_minutes=1)
    recalled = _make_lot(tenant, product, "LOT-RECALLED", "50", age_minutes=200)
    Lot.objects.filter(pk=recalled.pk).update(status=Lot.STATUS_RECALLED)

    draw = compute_fifo_allocations(tenant=tenant, product=product, quantity=Decimal(12))

    # Recalled lot (older, big) must NOT be drawn; only the active 10 → 2 short.
    assert draw.shortfall == Decimal(2)
    assert [(a.lot.lot_ref, a.quantity) for a in draw.allocations] == [("LOT-OK", Decimal(10))]
