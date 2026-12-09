# SPDX-License-Identifier: Apache-2.0
"""Ledger anchor port tests (ADR-SFT-001 track A).

The baseline track anchors on the Postgres hash chain and reports its semantics
honestly — a ``baseline:`` reference is a local marker, never an external
notarization. Track B (external immutable ledger) was evaluated against the
FoodTraze Fabric network and removed with it on 2026-12-09 (owner decision
DEC-L33, OI-04 — upstream had no LICENSE).
"""
from __future__ import annotations

from apps.interop.adapters.ledger import LedgerStatus, NullLedgerAdapter, get_ledger_adapter


class TestBaselineLedgerAdapter:
    def test_anchor_verify_round_trip_is_honest(self):
        adapter = NullLedgerAdapter()
        ref = adapter.anchor("ev1", "hash" * 8)
        assert ref == "baseline:" + ("hash" * 8)[:16]
        verdict = adapter.verify(ref)
        assert verdict.exists is True
        assert verdict.key == ("hash" * 8)[:16]
        assert "local marker over the Postgres hash chain" in verdict.detail

    def test_verify_reports_unknown_marker_as_not_exists(self):
        verdict = NullLedgerAdapter().verify("fabric:something-else")
        assert verdict.exists is False

    def test_status_is_honest_and_reachable(self):
        status = NullLedgerAdapter().status()
        assert isinstance(status, LedgerStatus)
        assert status.reachable is True
        assert status.track == "baseline"
        assert "no external ledger" in status.detail

    def test_factory_returns_the_baseline_track(self):
        assert isinstance(get_ledger_adapter(), NullLedgerAdapter)
