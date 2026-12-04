# SPDX-License-Identifier: Apache-2.0
"""ULID generation (SFT-06 §2 — `evt_…`, `lot_…` opaque sortable IDs).

48-bit millisecond timestamp + 80 bits of cryptographic randomness, Crockford
base32, 26 characters. Monotonic within the same millisecond.
"""
from __future__ import annotations

import os
import threading
import time

_ENCODING = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # Crockford base32 (no I, L, O, U)
_LOCK = threading.Lock()
_LAST_MS = 0
_LAST_RANDOM = 0


def _encode(value: int, length: int) -> str:
    chars = []
    for _ in range(length):
        chars.append(_ENCODING[value & 0x1F])
        value >>= 5
    return "".join(reversed(chars))


def ulid() -> str:
    """Return a new ULID string (lexicographically sortable by creation time)."""
    global _LAST_MS, _LAST_RANDOM
    with _LOCK:
        ms = int(time.time() * 1000)
        if ms == _LAST_MS:
            _LAST_RANDOM = (_LAST_RANDOM + 1) & ((1 << 80) - 1)
        else:
            _LAST_MS = ms
            _LAST_RANDOM = int.from_bytes(os.urandom(10), "big")
        return _encode(ms, 10) + _encode(_LAST_RANDOM, 16)


def prefixed_id(prefix: str) -> str:
    """Return a prefixed ULID such as ``evt_01J…``."""
    return f"{prefix}_{ulid()}"
