# SPDX-License-Identifier: Apache-2.0
"""Ledger port + baseline adapter (ADR-SFT-001, SFT-03 §3.1 hexagonal).

The port is the seam: the Postgres hash-chained event log (CTE/KDE) stays the
system of record. The baseline track (ADR-SFT-001 track A) anchors events on
that hash chain and returns honest local markers (``baseline:<hash16>``) — no
external ledger is ever fabricated.

Track B (an external immutable ledger) was evaluated against the FoodTraze
Fabric network and removed together with it on 2026-12-09 (owner decision
DEC-L33): upstream had no LICENSE (OI-04) and nothing from it is preserved. A
future track B lands as another implementation of :class:`LedgerAnchorPort`.

Honest failure style: verification reports exactly what the track can prove —
a baseline marker is a local marker over the Postgres hash chain, never an
external notarization.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class AnchorVerification:
    """Result of resolving an anchor reference against its track."""

    anchor_ref: str
    key: str
    exists: bool
    tx_id: str | None = None
    raw_query_output: str = ""
    detail: str = ""


@dataclass(frozen=True)
class LedgerStatus:
    """Honest health probe of the ledger track — never a fabricated 'ok'."""

    reachable: bool
    track: str
    channel: str = ""
    chaincode: str = ""
    detail: str = ""
    raw: dict[str, str] = field(default_factory=dict)


class LedgerAnchorPort(Protocol):
    """Outbound port for anchoring an event hash (or batch root) on a ledger."""

    def anchor(
        self, event_hash_or_root: str, metadata: Mapping[str, Any] | str | None = None
    ) -> str: ...
    def verify(self, anchor_ref: str) -> AnchorVerification: ...
    def status(self) -> LedgerStatus: ...


class NullLedgerAdapter:
    """Baseline track (ADR-SFT-001 track A): hash chain only, no external ledger."""

    def anchor(
        self, event_hash_or_root: str, metadata: Mapping[str, Any] | str | None = None
    ) -> str:
        value = metadata if isinstance(metadata, str) else event_hash_or_root
        return f"baseline:{value[:16]}"

    def verify(self, anchor_ref: str) -> AnchorVerification:
        exists = anchor_ref.startswith("baseline:")
        return AnchorVerification(
            anchor_ref=anchor_ref,
            key=anchor_ref.removeprefix("baseline:"),
            exists=exists,
            raw_query_output="",
            detail=(
                "baseline track (ADR-SFT-001 track A): no external ledger — the anchor "
                "reference is a local marker over the Postgres hash chain."
            ),
        )

    def status(self) -> LedgerStatus:
        return LedgerStatus(
            reachable=True,
            track="baseline",
            detail="baseline track: no external ledger configured (hash chain only).",
        )


def get_ledger_adapter() -> LedgerAnchorPort:
    """The configured ledger anchor track — the baseline track A today."""
    return NullLedgerAdapter()
