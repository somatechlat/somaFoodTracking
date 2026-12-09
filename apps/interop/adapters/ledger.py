# SPDX-License-Identifier: Apache-2.0
"""Ledger port + adapters (ADR-SFT-001, SFT-03 §3.1 hexagonal).

The port is the seam: the Postgres hash-chained event log (CTE/KDE) stays the
system of record; the Fabric adapter **notarizes** Merkle roots of batches of
event-log hashes on the FoodTraze `traze` chaincode (ADR-SFT-002 — the chaincode
is a black box behind this adapter; only `CreateTraze` / `ReadTrazeById` are
called, contract semantics untouched).

Anchor format (SFT-03): ``anchor(batch_root, metadata)`` where ``batch_root``
is the RFC 6962 SHA-256 Merkle root (:mod:`apps.interop.merkle`) of a batch of
event-log hashes and ``metadata`` scopes the payload ``db`` + ``company_id``
(RUC) + ``tenant`` per the integration rules. The returned anchor reference is
``traze:<tx_id>:<key>`` — it leads with the real Fabric transaction id.

Honest failure style: an unreachable network raises
:class:`FabricLedgerError` with the verbatim CLI error — never a fabricated
response. Call shapes that are still unimplemented raise ``NotImplementedError``
loudly with the exact reason.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol

from django.conf import settings

from apps.interop.adapters.fabric_cli import FabricClientError, PeerCLIFabricClient

logger = logging.getLogger(__name__)

_ANCHOR_REF_RE = re.compile(r"^traze:([0-9a-f]{64}):([A-Za-z0-9._-]{1,128})$")
_ANCHOR_KEY_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_RUC_RE = re.compile(r"^[0-9]{13}$")
_HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")
_REQUIRED_SCOPE = ("db", "company_id", "tenant")


class FabricLedgerError(RuntimeError):
    """A real Fabric call failed — message contains the verbatim cause."""


@dataclass(frozen=True)
class AnchorVerification:
    """Result of resolving an anchor reference against the real chain."""

    anchor_ref: str
    key: str
    exists: bool
    tx_id: str | None = None
    batch_root: str | None = None
    record: dict[str, Any] | None = None
    raw_query_output: str = ""
    detail: str = ""

    @property
    def verified(self) -> bool:
        """True only when the ledger record is present and self-consistent."""
        if not self.exists or self.record is None:
            return False
        blockchain = self.record.get("BlockchainInfo") or {}
        return (
            blockchain.get("TransactionID") == self.tx_id
            and self.record.get("FTLCID") == self.key
            and bool(self.record.get("batch_root"))
        )

    def matches_root(self, batch_root: str) -> bool:
        """True when the anchored Merkle root equals the locally computed one."""
        return self.exists and self.batch_root == batch_root.lower()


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
    """Outbound port for anchoring a Merkle root on an immutable ledger."""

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


class FabricLedgerAdapter:
    """Notarizes Merkle roots on the FoodTraze Fabric network (track B).

    Implemented operations (real chaincode calls against the dev network):
      * ``anchor(batch_root, metadata)`` -> ``traze:<tx_id>:<key>``
      * ``verify(anchor_ref)``            -> real ``ReadTrazeById`` query result
      * ``status()``                      -> real peer/chaincode probe

    Still unimplemented (raises ``NotImplementedError`` with the exact reason):
      * the legacy per-event call shape ``anchor(event_id, event_hash)`` —
        per-event outbox anchoring is superseded by batch Merkle anchoring;
      * ``verify()`` of anchor references from other schemes (e.g. ``fabric:``).
    """

    def __init__(
        self,
        network_dir: str,
        channel: str,
        chaincode: str,
        *,
        client: PeerCLIFabricClient | None = None,
    ) -> None:
        self.network_dir = network_dir
        self.channel = channel
        self.chaincode = chaincode
        self._client = client

    def _fabric_client(self) -> PeerCLIFabricClient:
        if self._client is None:
            self._client = PeerCLIFabricClient(
                network_dir=self.network_dir,
                channel=self.channel,
                chaincode=self.chaincode,
            )
        return self._client

    # ------------------------------------------------------------------ anchoring

    def anchor(
        self, event_hash_or_root: str, metadata: Mapping[str, Any] | str | None = None
    ) -> str:
        if not isinstance(metadata, Mapping):
            raise NotImplementedError(
                "per-event Fabric anchoring anchor(event_id, event_hash) is not implemented — "
                "the implemented path is anchor(batch_root, metadata) where metadata maps "
                "db, company_id (RUC) and tenant; batch roots come from "
                "apps.interop.merkle.merkle_root(event-log hashes)."
            )
        scope_missing = [
            key for key in _REQUIRED_SCOPE if not str(metadata.get(key, "") or "").strip()
        ]
        if scope_missing:
            raise ValueError(
                "anchor metadata must scope the payload per the integration rules "
                f"(db + company_id (RUC) + tenant); missing or empty: {scope_missing}"
            )
        db = str(metadata["db"]).strip()
        company_id = str(metadata["company_id"]).strip()
        tenant = str(metadata["tenant"]).strip()
        if not _RUC_RE.fullmatch(company_id):
            raise ValueError(f"company_id must be a 13-digit Ecuadorian RUC, got {company_id!r}")
        if not _HEX64.fullmatch(event_hash_or_root or ""):
            raise ValueError(
                "anchor() requires a 64-char hex sha256 Merkle root as first argument, "
                f"got {event_hash_or_root!r}"
            )
        batch_root = event_hash_or_root.lower()

        anchor_key = str(metadata.get("anchor_id") or "").strip() or self._derive_key(
            db, company_id, tenant, batch_root
        )
        if not _ANCHOR_KEY_RE.fullmatch(anchor_key):
            raise ValueError(
                f"anchor_id must match [A-Za-z0-9._-] (1-128 chars), got {anchor_key!r}"
            )

        payload: dict[str, Any] = {
            "FTLCID": anchor_key,
            "anchor_type": "soma-event-batch",
            "anchor_version": 1,
            "merkle_algorithm": "rfc6962-sha256",
            "batch_root": batch_root,
            "db": db,
            "company_id": company_id,
            "tenant": tenant,
            "metadata": {
                key: value
                for key, value in metadata.items()
                if key not in {*_REQUIRED_SCOPE, "anchor_id"}
            },
        }
        try:
            result = self._fabric_client().submit("CreateTraze", [json.dumps(payload)])
        except FabricClientError as exc:
            raise FabricLedgerError(
                f"fabric anchor failed on channel={self.channel} cc={self.chaincode}: {exc}"
            ) from exc
        logger.info(
            "anchored merkle root %s on fabric tx %s (key=%s, ruc=%s, tenant=%s)",
            batch_root,
            result.tx_id,
            anchor_key,
            company_id,
            tenant,
        )
        return f"traze:{result.tx_id}:{anchor_key}"

    @staticmethod
    def _derive_key(db: str, company_id: str, tenant: str, batch_root: str) -> str:
        material = f"{db}:{company_id}:{tenant}:{batch_root}".encode()
        return f"SFT-ANCHOR-{hashlib.sha256(material).hexdigest()[:32]}"

    # ---------------------------------------------------------------- verification

    def verify(self, anchor_ref: str) -> AnchorVerification:
        scheme = anchor_ref.split(":", 1)[0] if ":" in anchor_ref else anchor_ref
        match = _ANCHOR_REF_RE.fullmatch(anchor_ref)
        if match is None:
            raise NotImplementedError(
                f"verify() of anchor references with scheme {scheme!r} is not implemented — "
                "only 'traze:<tx_id>:<key>' references minted by anchor() can be resolved "
                "against the FoodTraze chaincode."
            )
        tx_id, key = match.groups()
        try:
            result = self._fabric_client().query("ReadTrazeById", [key])
        except FabricClientError as exc:
            raise FabricLedgerError(
                f"fabric verify failed on channel={self.channel} cc={self.chaincode}: {exc}"
            ) from exc
        if result.payload is None:
            return AnchorVerification(
                anchor_ref=anchor_ref,
                key=key,
                exists=False,
                tx_id=tx_id,
                raw_query_output=result.raw_output,
                detail="chaincode ReadTrazeById reports the anchor key does not exist.",
            )
        record = result.payload
        blockchain = record.get("BlockchainInfo") or {}
        return AnchorVerification(
            anchor_ref=anchor_ref,
            key=key,
            exists=True,
            tx_id=blockchain.get("TransactionID") or tx_id,
            batch_root=str(record.get("batch_root") or "") or None,
            record=record,
            raw_query_output=result.raw_output,
        )

    # --------------------------------------------------------------------- status

    def status(self) -> LedgerStatus:
        client = self._fabric_client()
        raw: dict[str, str] = {}
        try:
            raw["node_status"] = client.node_status()
            raw["chaincode_definition"] = client.query_committed()
        except FabricClientError as exc:
            return LedgerStatus(
                reachable=False,
                track="fabric",
                channel=self.channel,
                chaincode=self.chaincode,
                detail=f"fabric network unreachable or not ready: {exc}",
                raw=raw,
            )
        return LedgerStatus(
            reachable=True,
            track="fabric",
            channel=self.channel,
            chaincode=self.chaincode,
            detail="fabric peer reachable and chaincode definition committed on channel.",
            raw=raw,
        )


def get_ledger_adapter() -> LedgerAnchorPort:
    if settings.SOMA["FABRIC_ENABLED"]:
        return FabricLedgerAdapter(
            network_dir=settings.SOMA["FABRIC_NETWORK_DIR"],
            channel=settings.SOMA["FABRIC_CHANNEL"],
            chaincode=settings.SOMA["FABRIC_CHAINCODE"],
        )
    return NullLedgerAdapter()
