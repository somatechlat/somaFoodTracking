# SPDX-License-Identifier: Apache-2.0
"""Tamper-evident hash chain over traceability events (NFR-SFT-15, ADR-SFT-001 Track A).

`hash = SHA-256(prev_hash || 0x0A || canonical_json(event_payload))` per tenant.
Canonical JSON: sorted keys, compact separators, UTF-8, no NaN/Infinity.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Iterable

GENESIS = "0" * 64


def canonical_json(payload: Any) -> bytes:
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def event_hash(prev_hash: str | None, payload: dict[str, Any]) -> str:
    """Compute the chain hash for one event payload."""
    prev = (prev_hash or GENESIS).encode("ascii")
    return hashlib.sha256(prev + b"\n" + canonical_json(payload)).hexdigest()


def verify_chain(rows: Iterable[tuple[str | None, dict[str, Any], str]]) -> bool:
    """Verify an ordered iterable of (prev_hash, payload, hash) triples."""
    prev: str | None = None
    for row_prev, payload, row_hash in rows:
        if row_prev != (prev or GENESIS):
            return False
        if event_hash(row_prev, payload) != row_hash:
            return False
        prev = row_hash
    return True
