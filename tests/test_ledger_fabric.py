# SPDX-License-Identifier: Apache-2.0
"""Fabric ledger adapter tests (R-SFT-013): port invariants + REAL network I/O.

The network tests run against the actual dev Fabric network
(``foodtraze-network``: 1 orderer + peers, chaincode ``traze`` on
``foodtraze-channel``). When the network is down they SKIP LOUDLY — they never
fake a pass and never fake a ledger response.

Prerequisite (one-time bring-up):

    cd foodtraze-network && ./startNetwork.sh go
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from apps.interop.adapters.ledger import (
    FabricLedgerAdapter,
    FabricLedgerError,
    LedgerStatus,
    NullLedgerAdapter,
)
from apps.interop.merkle import merkle_root

REPO_ROOT = Path(__file__).resolve().parent.parent
NETWORK_DIR = REPO_ROOT / "foodtraze-network" / "food-traze-network"
PEER_BIN = REPO_ROOT / "foodtraze-network" / "bin" / "peer"

SCOPE = {
    "db": "somafoodtracking",
    "company_id": "1792141060001",  # real-format Ecuadorian RUC
    "tenant": "test-tenant",
}


def _network_up() -> tuple[bool, str]:
    """Real probe: can the pinned peer CLI reach a live peer node?"""
    if not PEER_BIN.exists():
        return False, f"fabric peer CLI missing at {PEER_BIN} — run the network bring-up"
    org = NETWORK_DIR / "organizations" / "peerOrganizations" / "org1.example.com"
    env = {
        **os.environ,
        "FABRIC_CFG_PATH": str(REPO_ROOT / "foodtraze-network" / "config"),
        "CORE_PEER_LOCALMSPID": "Org1MSP",
        "CORE_PEER_MSPCONFIGPATH": str(org / "users" / "Admin@org1.example.com" / "msp"),
        "CORE_PEER_ADDRESS": "localhost:7051",
        "CORE_PEER_TLS_ENABLED": "true",
        "CORE_PEER_TLS_ROOTCERT_FILE": str(
            org / "peers" / "peer0.org1.example.com" / "tls" / "ca.crt"
        ),
    }
    try:
        proc = subprocess.run(
            [str(PEER_BIN), "node", "status"],
            env=env,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"peer node status failed: {exc}"
    if proc.returncode != 0:
        return False, f"peer node status exit {proc.returncode}: {proc.stderr.strip()}"
    return True, (proc.stdout + proc.stderr).strip()


_NETWORK_OK, _NETWORK_DETAIL = _network_up()
requires_network = pytest.mark.skipif(
    not _NETWORK_OK,
    reason=(
        "REAL Fabric dev network is DOWN — skipping real ledger round-trip tests. "
        f"Probe: {_NETWORK_DETAIL} | "
        "Bring it up with: cd foodtraze-network && ./startNetwork.sh go"
    ),
)


# --------------------------------------------------------------------------
# Port invariants (no network required) — honest failure, no fabrication.
# --------------------------------------------------------------------------


class TestFabricAdapterPortInvariants:
    def test_legacy_per_event_call_shape_is_not_implemented(self):
        """Frozen arch F-05: the per-event call shape must fail LOUDLY."""
        adapter = FabricLedgerAdapter("/nonexistent", "chan", "traze")
        with pytest.raises(NotImplementedError, match="not implemented"):
            adapter.anchor("ev1", "hash")

    def test_unknown_anchor_scheme_is_not_imimplemented(self):
        adapter = FabricLedgerAdapter("/nonexistent", "chan", "traze")
        with pytest.raises(NotImplementedError, match="not implemented"):
            adapter.verify("fabric:abc")

    def test_missing_scope_metadata_rejected(self):
        adapter = FabricLedgerAdapter("/nonexistent", "chan", "traze")
        with pytest.raises(ValueError, match="tenant"):
            adapter.anchor("0" * 64, {"db": "d", "company_id": "1792141060001"})

    def test_invalid_ruc_rejected(self):
        adapter = FabricLedgerAdapter("/nonexistent", "chan", "traze")
        with pytest.raises(ValueError, match="RUC"):
            adapter.anchor("0" * 64, {**SCOPE, "company_id": "123"})

    def test_non_merkle_root_rejected(self):
        adapter = FabricLedgerAdapter("/nonexistent", "chan", "traze")
        with pytest.raises(ValueError, match="Merkle root"):
            adapter.anchor("not-a-root", SCOPE)

    def test_unreachable_network_raises_explicit_error(self):
        """An unreachable network is an explicit error — never a fake anchor."""
        adapter = FabricLedgerAdapter("/nonexistent-network", "chan", "traze")
        with pytest.raises((FabricLedgerError, NotImplementedError)):
            adapter.anchor("0" * 64, SCOPE)

    def test_null_adapter_baseline_semantics(self):
        adapter = NullLedgerAdapter()
        ref = adapter.anchor("ev1", "hash" * 8)
        assert ref == "baseline:" + ("hash" * 8)[:16]
        verdict = adapter.verify(ref)
        assert verdict.exists is True
        assert adapter.status().reachable is True
        assert adapter.status().track == "baseline"

    def test_status_never_fabricates_reachability(self):
        adapter = FabricLedgerAdapter("/nonexistent-network", "chan", "traze")
        status = adapter.status()
        assert isinstance(status, LedgerStatus)
        assert status.reachable is False
        assert status.detail


# --------------------------------------------------------------------------
# Real round-trip on the running dev network.
# --------------------------------------------------------------------------


@requires_network
class TestFabricRealRoundTrip:
    def test_status_reachable(self):
        adapter = FabricLedgerAdapter(str(NETWORK_DIR), "foodtraze-channel", "traze")
        status = adapter.status()
        assert status.reachable is True, status.detail
        assert "Version" in status.raw.get("chaincode_definition", "")

    def test_anchor_verify_round_trip_with_merkle_root(self):
        """THE round-trip: anchor a real Merkle root, verify it back, byte-exact."""
        leaves = [
            "2b992edc6d627aa9d266d73b761c6f9c3ca1cb4e33ce17c2e733150307b8ceea",
            "845c7a358c2fbbefee747e35661572cae0f8a7283fce3667b076a1b935100741",
            "5824c32c2930c7b55733257c65492241e3f8b26892d3b0ad916127b3f2e43e20",
        ]
        root = merkle_root(leaves)  # 1ea04480... (independently vector-tested)
        adapter = FabricLedgerAdapter(str(NETWORK_DIR), "foodtraze-channel", "traze")

        anchor_ref = adapter.anchor(root, {**SCOPE, "anchor_id": "SFT-TEST-ROUNDTRIP"})
        assert anchor_ref.startswith("traze:")
        print(f"\n[REAL FABRIC ANCHOR] {anchor_ref}")  # verbatim proof marker

        verdict = adapter.verify(anchor_ref)
        assert verdict.exists is True
        assert verdict.verified is True
        assert verdict.matches_root(root)
        assert verdict.record is not None
        assert verdict.record["db"] == SCOPE["db"]
        assert verdict.record["company_id"] == SCOPE["company_id"]
        assert verdict.record["tenant"] == SCOPE["tenant"]
        assert verdict.record["merkle_algorithm"] == "rfc6962-sha256"
        print(f"[REAL FABRIC VERIFY] {verdict.raw_query_output}")  # verbatim proof

    def test_verify_missing_key_reports_not_exists(self):
        adapter = FabricLedgerAdapter(str(NETWORK_DIR), "foodtraze-channel", "traze")
        fake_tx = "0" * 64
        verdict = adapter.verify(f"traze:{fake_tx}:SFT-KEY-DOES-NOT-EXIST")
        assert verdict.exists is False
        assert verdict.verified is False
        assert "does not exist" in (verdict.raw_query_output + verdict.detail)
