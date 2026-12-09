# SPDX-License-Identifier: Apache-2.0
"""Real Hyperledger Fabric client for the ledger adapter.

Transport choice (R-SFT-013): this adapter drives the official Fabric peer CLI
(`peer chaincode invoke|query`) of the repo's **pinned Fabric 2.5.16** toolchain
over the real endorser/orderer gRPC endpoints with TLS. Rationale:

* ``fabric-sdk-py`` is unmaintained (last release 2020) and cannot be added to
  the locked environment (``uv run --no-sync``) nor imported on Python 3.12.
* The official Fabric Gateway clients are Go/Java/Node only — there is no
  maintained Python gateway binding.
* The peer CLI performs a real endorsement, ordering and commit round trip and
  a real state query against the channel — never a simulated response.

All failures surface as :class:`FabricClientError` with the verbatim CLI
output: an unreachable network is an explicit error, never a fake result.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_TXID_RE = re.compile(r"txid \[([0-9a-f]{64})\] committed with status \((VALID|INVALID)\)")


class FabricClientError(RuntimeError):
    """A real Fabric CLI call failed — message carries the verbatim output."""


@dataclass(frozen=True)
class TxResult:
    tx_id: str
    raw_output: str


@dataclass(frozen=True)
class QueryResult:
    payload: dict[str, Any] | None
    raw_output: str


class PeerCLIFabricClient:
    """Submits and queries chaincode transactions through the Fabric peer CLI."""

    def __init__(
        self,
        *,
        network_dir: str,
        channel: str,
        chaincode: str,
        peer_bin: str | None = None,
        fabric_cfg_path: str | None = None,
        msp_id: str | None = None,
        peer_address: str | None = None,
        orderer_address: str | None = None,
        orderer_host_override: str | None = None,
        timeout_s: float = 120.0,
    ) -> None:
        self.network_dir = Path(network_dir)
        self.channel = channel
        self.chaincode = chaincode
        self.timeout_s = timeout_s

        net = self.network_dir
        org = net / "organizations" / "peerOrganizations" / "org1.example.com"
        self._msp_path = org / "users" / "Admin@org1.example.com" / "msp"
        self._tls_rootcert = org / "peers" / "peer0.org1.example.com" / "tls" / "ca.crt"
        self._orderer_ca = (
            net
            / "organizations"
            / "ordererOrganizations"
            / "example.com"
            / "orderers"
            / "orderer.example.com"
            / "msp"
            / "tlscacerts"
            / "tlsca.example.com-cert.pem"
        )

        bin_candidate = net.parent / "bin" / "peer"
        self.peer_bin = (
            peer_bin
            or os.environ.get("SOMA_FABRIC_PEER_BIN")
            or (str(bin_candidate) if bin_candidate.exists() else "peer")
        )
        cfg_candidate = net.parent / "config"
        self.fabric_cfg_path = (
            fabric_cfg_path
            or os.environ.get("SOMA_FABRIC_CFG_PATH")
            or (str(cfg_candidate) if cfg_candidate.is_dir() else None)
        )
        self.msp_id = msp_id or os.environ.get("SOMA_FABRIC_MSP_ID", "Org1MSP")
        self.peer_address = peer_address or os.environ.get(
            "SOMA_FABRIC_PEER_ADDRESS", "localhost:7051"
        )
        self.orderer_address = orderer_address or os.environ.get(
            "SOMA_FABRIC_ORDERER_ADDRESS", "localhost:7050"
        )
        self.orderer_host_override = orderer_host_override or os.environ.get(
            "SOMA_FABRIC_ORDERER_HOSTNAME", "orderer.example.com"
        )

    # ------------------------------------------------------------------ plumbing

    def _env(self) -> dict[str, str]:
        if self.fabric_cfg_path is None:
            raise FabricClientError(
                "fabric peer CLI config directory not found: expected a 'config' directory "
                f"next to the network dir {self.network_dir} (or set SOMA_FABRIC_CFG_PATH)"
            )
        env = dict(os.environ)
        env.update(
            {
                "FABRIC_CFG_PATH": self.fabric_cfg_path,
                "CORE_PEER_LOCALMSPID": self.msp_id,
                "CORE_PEER_MSPCONFIGPATH": str(self._msp_path),
                "CORE_PEER_ADDRESS": self.peer_address,
                "CORE_PEER_TLS_ENABLED": "true",
                "CORE_PEER_TLS_ROOTCERT_FILE": str(self._tls_rootcert),
            }
        )
        return env

    def _run(self, args: list[str]) -> str:
        cmd = [self.peer_bin, *args]
        try:
            proc = subprocess.run(
                cmd,
                env=self._env(),
                capture_output=True,
                text=True,
                timeout=self.timeout_s,
                check=False,
            )
        except FileNotFoundError as exc:
            raise FabricClientError(
                f"fabric peer CLI not found at {self.peer_bin!r}: {exc}"
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise FabricClientError(
                f"fabric peer CLI timed out after {self.timeout_s}s: {' '.join(cmd[:6])} ..."
            ) from exc
        if proc.returncode != 0:
            raise FabricClientError(
                f"fabric peer CLI failed (exit {proc.returncode}): {' '.join(cmd[:6])} ...\n"
                f"stdout: {proc.stdout.strip()}\nstderr: {proc.stderr.strip()}"
            )
        return (proc.stdout + "\n" + proc.stderr).strip()

    # ------------------------------------------------------------------- actions

    def submit(self, function: str, args: list[str]) -> TxResult:
        """Real endorsement + ordering + commit via `peer chaincode invoke`."""
        spec = json.dumps({"function": function, "Args": args})
        output = self._run(
            [
                "chaincode",
                "invoke",
                "-o",
                self.orderer_address,
                "--ordererTLSHostnameOverride",
                self.orderer_host_override,
                "--tls",
                "--cafile",
                str(self._orderer_ca),
                "-C",
                self.channel,
                "-n",
                self.chaincode,
                "-c",
                spec,
                "--waitForEvent",
            ]
        )
        match = _TXID_RE.search(output)
        if match is None:
            raise FabricClientError(
                "fabric invoke did not report a committed transaction id — "
                f"verbatim output:\n{output}"
            )
        tx_id, status = match.groups()
        if status != "VALID":
            raise FabricClientError(
                f"fabric transaction {tx_id} committed with status {status} — "
                f"verbatim output:\n{output}"
            )
        return TxResult(tx_id=tx_id, raw_output=output)

    def query(self, function: str, args: list[str]) -> QueryResult:
        """Real world-state query via `peer chaincode query`."""
        spec = json.dumps({"function": function, "Args": args})
        cmd = [
            "chaincode",
            "query",
            "-C",
            self.channel,
            "-n",
            self.chaincode,
            "-c",
            spec,
        ]
        try:
            output = self._run(cmd)
        except FabricClientError as exc:
            text = str(exc)
            if "does not exist" in text:
                # Real chaincode answer: the key is absent from world state.
                return QueryResult(payload=None, raw_output=text)
            raise
        try:
            payload = json.loads(output.splitlines()[-1] if output else "")
        except json.JSONDecodeError as exc:
            raise FabricClientError(f"fabric query returned non-JSON output: {output!r}") from exc
        return QueryResult(payload=payload, raw_output=output)

    def node_status(self) -> str:
        """Real peer process status (`peer node status`)."""
        return self._run(["node", "status"])

    def query_committed(self) -> str:
        """Real committed chaincode definition on the channel."""
        return self._run(
            [
                "lifecycle",
                "chaincode",
                "querycommitted",
                "--channelID",
                self.channel,
                "--name",
                self.chaincode,
            ]
        )
