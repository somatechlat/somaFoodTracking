# SPDX-License-Identifier: Apache-2.0
"""HashiCorp Vault KV v2 seam (docs/30 §3.1.4) — real HTTP, fail-closed.

Reads/writes the KV v2 engine (`VAULT_ADDR` + `VAULT_TOKEN` from the
environment; dev runs Vault in `-dev` mode from docker-compose, production runs
the Raft + KMS auto-unseal topology of docs/30 §3.1.4 — see
`deploy/vault/vault-prod-raft.hcl`).

Fail-closed: a missing address/token raises VaultConfigurationError and an
unreachable/sealed Vault raises VaultUnavailable / VaultError. Secrets-dependent
operations never fall back to defaults or continue silently.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Mapping
from typing import Any

from django.conf import settings


class VaultError(Exception):
    """Base class for Vault seam failures (always explicit, never silent)."""


class VaultConfigurationError(VaultError):
    """Missing VAULT_ADDR / VAULT_TOKEN — the client refuses to run on defaults."""


class VaultUnavailable(VaultError):
    """The Vault server cannot be reached."""


class _VaultNotFound(VaultError):
    """Internal: the requested KV v2 path/version does not exist."""


class VaultClient:
    """Minimal KV v2 client over the Vault HTTP API."""

    def __init__(
        self, *, addr: str, token: str, mount: str = "secret", timeout: float = 5.0
    ) -> None:
        if not addr or not token:
            raise VaultConfigurationError(
                "VAULT_ADDR and VAULT_TOKEN are required (fail-closed: the client runs "
                "on no defaults)"
            )
        self._addr = addr.rstrip("/")
        self._token = token
        self._mount = mount.strip("/")
        self._timeout = timeout

    @classmethod
    def from_settings(cls) -> VaultClient:
        cfg = settings.SOMA_EVENTS
        return cls(
            addr=str(cfg["VAULT_ADDR"]),
            token=str(cfg["VAULT_TOKEN"]),
            mount=str(cfg.get("VAULT_KV_MOUNT", "secret")),
            timeout=float(cfg.get("VAULT_TIMEOUT_S", 5.0)),
        )

    def ping(self) -> bool:
        """Liveness: True when the server ANSWERS at all (even 4xx proves reachability)."""
        try:
            self._request("GET", "/v1/sys/health", None)
            return True
        except VaultUnavailable:
            return False
        except VaultError:
            return True

    def write(self, path: str, data: Mapping[str, Any]) -> int:
        """Write a new KV v2 version at `path`; returns the created version number."""
        body = json.dumps({"data": dict(data)}).encode("utf-8")
        raw = self._request("PUT", f"/v1/{self._mount}/data/{path.strip('/')}", body)
        parsed = json.loads(raw)
        return int(parsed.get("data", {}).get("version", 0))

    def read(self, path: str, *, version: int | None = None) -> dict[str, Any] | None:
        """Read the latest (or a specific) KV v2 version; None when the path is absent."""
        url = f"/v1/{self._mount}/data/{path.strip('/')}"
        if version is not None:
            url += f"?version={version}"
        try:
            raw = self._request("GET", url, None)
        except _VaultNotFound:
            return None
        parsed = json.loads(raw)
        data = parsed.get("data", {}).get("data", {})
        return dict(data) if isinstance(data, dict) else {}

    def _request(self, method: str, url: str, body: bytes | None) -> bytes:
        request = urllib.request.Request(
            self._addr + url,
            data=body,
            method=method,
            headers={"X-Vault-Token": self._token, "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                raise _VaultNotFound(f"Vault {method} {url} -> 404") from exc
            detail = exc.read().decode("utf-8", "replace")[:500]
            raise VaultError(f"Vault {method} {url} -> HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise VaultUnavailable(f"Vault unreachable at {self._addr}: {exc.reason}") from exc
        except TimeoutError as exc:
            raise VaultUnavailable(f"Vault unreachable at {self._addr}: timeout") from exc
