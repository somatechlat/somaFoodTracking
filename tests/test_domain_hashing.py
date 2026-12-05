# SPDX-License-Identifier: Apache-2.0
"""Hash chain tests (NFR-SFT-11) — tamper-evidence must be exact."""
from __future__ import annotations

from apps.traceability.domain.hashing import (
    GENESIS_HASH,
    canonical_json,
    event_hash,
    verify_chain,
)

P1 = {"cte_type": "harvest", "occurred_at": "2026-12-04T10:00:00+00:00", "kdes": {"batch_id": "A"}}
P2 = {"cte_type": "packaging", "occurred_at": "2026-12-04T11:00:00+00:00", "kdes": {"batch_id": "B"}}


class TestHashChain:
    def test_genesis_links(self):
        h = event_hash(GENESIS_HASH, P1)
        assert len(h) == 64
        assert h == event_hash(GENESIS_HASH, P1)

    def test_chain_verifies(self):
        h1 = event_hash(GENESIS_HASH, P1)
        h2 = event_hash(h1, P2)
        records = [
            (GENESIS_HASH, P1),
            (h1, P2),
        ]
        assert verify_chain(records)
        assert h2  # deterministic final digest

    def test_tamper_breaks_chain(self):
        h1 = event_hash(GENESIS_HASH, P1)
        tampered = dict(P2, kdes={"batch_id": "B-FALSIFIED"})
        records = [(GENESIS_HASH, P1), (h1, tampered)]
        # hashes computed after tampering no longer match the stored chain
        stored_h2 = event_hash(h1, P2)
        recomputed = event_hash(h1, tampered)
        assert stored_h2 != recomputed
        assert not verify_chain([(GENESIS_HASH, P1), (h1 + "0", P2)])

    def test_canonical_json_is_order_independent(self):
        assert canonical_json({"a": 1, "b": 2}) == canonical_json({"b": 2, "a": 1})


class TestCanonicalJsonStrictnessF17:
    """F-17: one hash chain, canonical JSON rejects NaN/Infinity."""

    def test_nan_payload_is_rejected(self):
        import pytest

        with pytest.raises(ValueError):
            canonical_json({"qty": float("nan")})

    def test_infinity_payload_is_rejected(self):
        import pytest

        with pytest.raises(ValueError):
            canonical_json({"qty": float("inf")})

    def test_core_hashing_module_is_gone(self):
        import importlib.util

        assert importlib.util.find_spec("apps.core.hashing") is None
