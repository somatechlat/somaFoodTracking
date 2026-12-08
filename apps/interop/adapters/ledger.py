# SPDX-License-Identifier: Apache-2.0
"""Ledger port + adapters (ADR-SFT-001, SFT-03 §3.1 hexagonal).

The port is the seam: the Postgres hash-chain baseline always works standalone;
the Fabric adapter anchors event hashes on the FoodTraze `traze` chaincode when
`SOMA_FABRIC_ENABLED=1`. The chaincode is a black box behind this adapter
(ADR-SFT-002) — the platform only ever calls `CreateTraze` / `ReadTrazeById`.
"""
from __future__ import annotations

import logging
from typing import Protocol

from django.conf import settings

logger = logging.getLogger(__name__)


class LedgerAnchorPort(Protocol):
    """Outbound port for anchoring an event hash on an immutable ledger."""

    def anchor(self, event_id: str, event_hash: str) -> str: ...
    def verify(self, anchor_ref: str) -> bool: ...


class NullLedgerAdapter:
    """Baseline track (ADR-SFT-001 track A): hash chain only, no external ledger."""

    def anchor(self, event_id: str, event_hash: str) -> str:
        return f"baseline:{event_hash[:16]}"

    def verify(self, anchor_ref: str) -> bool:
        return anchor_ref.startswith("baseline:")


class FabricLedgerAdapter:
    """Anchors hashes on the FoodTraze Fabric network (track B).

    NOT IMPLEMENTED YET (R-SFT-013 spike: Fabric SDK client). Per the no-fakes
    rule this adapter refuses to fabricate an anchor reference: until the real
    chaincode submission exists, `anchor()` raises and the outbox records the
    honest status `anchor_unavailable` — never `anchored`.
    """

    def __init__(self, network_dir: str, channel: str, chaincode: str):
        self.network_dir = network_dir
        self.channel = channel
        self.chaincode = chaincode

    def anchor(self, event_id: str, event_hash: str) -> str:
        raise NotImplementedError(
            f"Fabric anchoring is not implemented (channel={self.channel} "
            f"cc={self.chaincode}); R-SFT-013 must land before track B can anchor."
        )

    def verify(self, anchor_ref: str) -> bool:
        raise NotImplementedError(
            "Fabric verification is not implemented — refusing to claim an anchor "
            "reference is valid without reading the chain."
        )


def get_ledger_adapter() -> LedgerAnchorPort:
    if settings.SOMA["FABRIC_ENABLED"]:
        return FabricLedgerAdapter(
            network_dir=settings.SOMA["FABRIC_NETWORK_DIR"],
            channel=settings.SOMA["FABRIC_CHANNEL"],
            chaincode=settings.SOMA["FABRIC_CHAINCODE"],
        )
    return NullLedgerAdapter()
