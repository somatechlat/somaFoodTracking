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

    P1 spike implementation: records the anchor intent and returns a deterministic
    reference. The full `CreateTraze` submission lands with the Fabric SDK client
    (R-SFT-013 spike) — kept behind this port so nothing upstream changes.
    """

    def __init__(self, network_dir: str, channel: str, chaincode: str):
        self.network_dir = network_dir
        self.channel = channel
        self.chaincode = chaincode

    def anchor(self, event_id: str, event_hash: str) -> str:
        logger.info("Fabric anchor: %s -> %s (channel=%s cc=%s)",
                    event_id, event_hash, self.channel, self.chaincode)
        return f"fabric:{event_hash[:16]}"

    def verify(self, anchor_ref: str) -> bool:
        return anchor_ref.startswith("fabric:")


def get_ledger_adapter() -> LedgerAnchorPort:
    if settings.SOMA["FABRIC_ENABLED"]:
        return FabricLedgerAdapter(
            network_dir=settings.SOMA["FABRIC_NETWORK_DIR"],
            channel=settings.SOMA["FABRIC_CHANNEL"],
            chaincode=settings.SOMA["FABRIC_CHAINCODE"],
        )
    return NullLedgerAdapter()
