# SPDX-License-Identifier: Apache-2.0
"""Consumer-safe KDE redaction (FR-SFT-16) — single source of truth.

These KDE keys identify people/companies along the chain and must never reach
the consumer-facing surfaces (TrustQR journey, journey API). Keep in lockstep
with the Flutter client's offline redaction (somaflutter sync_queue).
"""
from __future__ import annotations

REDACT_KEYS = frozenset(
    {
        "inspector_name",
        "supplier_name",
        "receiver_org",
        "transferring_org",
        "carrier",
        "exporter_id",
    }
)


def redact_kdes(kdes: dict | None) -> dict:
    """Return the consumer-safe view of a KDE mapping."""
    return {k: v for k, v in (kdes or {}).items() if k not in REDACT_KEYS}
