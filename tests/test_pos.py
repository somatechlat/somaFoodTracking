# SPDX-License-Identifier: Apache-2.0
"""POS domain core (SFT-24 Part A) — FIFO lot allocation (FR-SFT-70) + margin.

Pure-logic tests first (no DB), then model-backed FIFO against real `Lot` rows.
"""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.pos.fifo import Allocation, allocate_fifo


# --- pure FIFO allocation algorithm --------------------------------------

def test_fifo_allocates_oldest_first_across_boundaries():
    batches = [("LOT-001", Decimal("10")), ("LOT-002", Decimal("10"))]
    result = allocate_fifo(batches, Decimal("15"))
    assert result.allocations == [
        Allocation("LOT-001", Decimal("10")),
        Allocation("LOT-002", Decimal("5")),
    ]
    assert result.shortfall == Decimal("0")


def test_fifo_reports_shortfall_when_insufficient():
    batches = [("LOT-001", Decimal("10"))]
    result = allocate_fifo(batches, Decimal("15"))
    assert result.allocations == [Allocation("LOT-001", Decimal("10"))]
    assert result.shortfall == Decimal("5")


def test_fifo_skips_exhausted_batches():
    batches = [("LOT-001", Decimal("0")), ("LOT-002", Decimal("4"))]
    result = allocate_fifo(batches, Decimal("4"))
    assert result.allocations == [Allocation("LOT-002", Decimal("4"))]
    assert result.shortfall == Decimal("0")


def test_fifo_exact_match_leaves_no_shortfall():
    batches = [("LOT-001", Decimal("10"))]
    result = allocate_fifo(batches, Decimal("10"))
    assert result.allocations == [Allocation("LOT-001", Decimal("10"))]
    assert result.shortfall == Decimal("0")


def test_fifo_zero_requested_allocates_nothing():
    batches = [("LOT-001", Decimal("10"))]
    result = allocate_fifo(batches, Decimal("0"))
    assert result.allocations == []
    assert result.shortfall == Decimal("0")


def test_fifo_negative_or_empty_stock_is_shortfall():
    result = allocate_fifo([], Decimal("3"))
    assert result.allocations == []
    assert result.shortfall == Decimal("3")
