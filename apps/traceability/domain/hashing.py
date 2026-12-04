# SPDX-License-Identifier: Apache-2.0
"""Event hash chain (NFR-SFT-11, SFT-06 §4) — pure functions over canonical JSON.

`canonical_json` matches `apps/core/hashing.py` (sorted keys, compact separators).
"""
from __future__ import annotations

import hashlib
import json

GENESIS_HASH = "0" * 64


def canonical_json(payload: dict) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def event_hash(prev_hash: str, payload: dict) -> str:
    """SHA-256(prev_hash \\n canonical_json) — order- and tamper-evident."""
    material = f"{prev_hash}\n{canonical_json(payload)}".encode()
    return hashlib.sha256(material).hexdigest()


def verify_chain(records: list[tuple[str, dict]]) -> bool:
    """`records` = [(prev_hash, payload), ...]; True when every hash links correctly."""
    prev = GENESIS_HASH
    for expected_prev, payload in records:
        if expected_prev != prev:
            return False
        prev = event_hash(prev, payload)
    return True
