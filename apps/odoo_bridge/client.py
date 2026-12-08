# SPDX-License-Identifier: Apache-2.0
"""Odoo outbound connector — transport, errors and the RUC-boundary guard.

Contract SOMA-INT-ODOO-001 / ADR-SFT-003.  Every call is scoped to one ``db``
and one ``company_id`` (the organization's RUC) so a write can never cross a
RUC boundary: :func:`resolve_company` resolves the single ``res.company`` whose
VAT is the RUC, and :func:`require_company` refuses any caller-supplied
``company_id`` that does not match it.  Nothing here guesses — 0 or several
matching companies is an honest refusal, never a fallback.

The transport mirrors ``apps/directory/sri.py`` (the same Odoo XML-RPC wire,
``/xmlrpc/2/common`` + ``/xmlrpc/2/object``, explicit 10 s timeout).  Failure
classes:

* :class:`OdooUnavailable` — not configured, unreachable or auth rejected;
* :class:`OdooRejected` — Odoo answered with an error/fault for the call;
* :class:`OdooScopeError` — the write would cross the RUC boundary (or
  re-anchor an already anchored record).
"""
from __future__ import annotations

import re
import xmlrpc.client
from http.client import HTTPConnection
from typing import Any

# Idempotency key accepted by the write modules (mirrors the frozen
# CLIENT_REF_PATTERN of the Odoo MCP tools — strict, never silently trimmed).
CLIENT_REF_PATTERN = "^[A-Za-z0-9._:-]{1,128}$"
_CLIENT_REF_RE = re.compile(CLIENT_REF_PATTERN)


def validate_client_ref(value: str | None) -> str | None:
    """Return ``value`` when it matches :data:`CLIENT_REF_PATTERN`, else raise.

    ``None`` means "no idempotency key" and passes through.  An empty string,
    whitespace or anything over 128 characters is a caller error (ValueError)
    — the key is never truncated or cleaned in silence.
    """
    if value is None:
        return None
    if not isinstance(value, str) or not _CLIENT_REF_RE.fullmatch(value):
        raise ValueError(f"invalid client_ref: {value!r} (expected {CLIENT_REF_PATTERN})")
    return value


class OdooBridgeError(Exception):
    """Base class for every failure of the Odoo connector."""


class OdooUnavailable(OdooBridgeError):
    """Odoo is not configured, unreachable or rejected authentication.

    Mirrors ``apps/directory/sri.py`` semantics: the caller must treat the
    operation as "not done", never as done-with-empty-result."""


class OdooRejected(OdooBridgeError):
    """Odoo answered the call with an error/fault (permissions, constraints)."""


class OdooScopeError(OdooBridgeError):
    """A write was refused to keep it inside its RUC/company boundary."""


def _drop_none_keys(value: Any) -> Any:
    """Drop ``None``-valued entries from dict params before they hit the wire.

    Odoo reads an absent key as "no change" but an explicit ``null`` as "clear
    the field" — and XML-RPC refuses to marshal ``None`` at all unless both
    ends negotiate it.  An optional value therefore travels as ABSENT, never
    as null (drop at the boundary — honest and portable).  Positional lists
    keep every element: positions carry meaning there.
    """
    if isinstance(value, dict):
        return {key: _drop_none_keys(item) for key, item in value.items() if item is not None}
    if isinstance(value, list):
        return [_drop_none_keys(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_drop_none_keys(item) for item in value)
    return value


class _TimeoutTransport(xmlrpc.client.Transport):
    def __init__(self, timeout: float):
        super().__init__()
        self._timeout = timeout

    def make_connection(self, host):  # type: ignore[override]
        # Same shape as Transport's cache: (host, connection) — close() relies
        # on the tuple layout. The connection carries our explicit timeout.
        self._connection = (host, HTTPConnection(str(host), timeout=self._timeout))
        return self._connection[1]


class OdooClient:
    """One authenticated Odoo XML-RPC session (``db`` + ``user`` scope).

    Configuration comes from ``settings.SECRETS["ODOO"]`` — the same block the
    SRI lookup uses (``URL`` / ``DB`` / ``USER`` / ``PASSWORD``).  Construction
    fails closed (:class:`OdooUnavailable`) when the block is missing or
    incomplete; authentication happens lazily on the first call.
    """

    def __init__(self, secrets: dict[str, Any] | None = None) -> None:
        if secrets is None:
            from django.conf import settings

            secrets = getattr(settings, "SECRETS", {})
        cfg = (secrets or {}).get("ODOO") or {}
        self._url = str(cfg.get("URL") or "").rstrip("/")
        self._db = str(cfg.get("DB") or "")
        self._user = str(cfg.get("USER") or "")
        self._password = str(cfg.get("PASSWORD") or "")
        if not all((self._url, self._db, self._user, self._password)):
            raise OdooUnavailable("Odoo connection is not configured (secrets.json ODOO block)")
        self._uid: int | None = None

    def login(self) -> int:
        """Authenticate via ``/xmlrpc/2/common`` and return the Odoo uid."""
        if self._uid is not None:
            return self._uid
        common = xmlrpc.client.ServerProxy(
            f"{self._url}/xmlrpc/2/common",
            allow_none=True,
            transport=_TimeoutTransport(timeout=10.0),
        )
        try:
            uid = common.login(self._db, self._user, self._password)
        except (OSError, xmlrpc.client.ProtocolError, xmlrpc.client.Fault) as exc:
            raise OdooUnavailable(f"Odoo login failed: {exc}") from exc
        if not isinstance(uid, int) or uid <= 0:
            raise OdooUnavailable("Odoo login rejected — check the ODOO credentials")
        self._uid = uid
        return self._uid

    def call_kw(
        self,
        model: str,
        method: str,
        args: list[Any] | None = None,
        kwargs: dict[str, Any] | None = None,
    ) -> Any:
        """One ``execute_kw`` on ``/xmlrpc/2/object`` — the raw Odoo RPC call."""
        uid = self.login()
        proxy = xmlrpc.client.ServerProxy(
            f"{self._url}/xmlrpc/2/object",
            allow_none=True,
            transport=_TimeoutTransport(timeout=10.0),
        )
        try:
            return proxy.execute_kw(
                self._db,
                uid,
                self._password,
                model,
                method,
                _drop_none_keys(list(args or [])),
                _drop_none_keys(dict(kwargs or {})),
            )
        except xmlrpc.client.Fault as exc:
            raise OdooRejected(f"Odoo rejected {model}.{method}: {exc}") from exc
        except (OSError, xmlrpc.client.ProtocolError) as exc:
            raise OdooUnavailable(f"Odoo unreachable during {model}.{method}: {exc}") from exc

    def search_read(
        self,
        model: str,
        domain: list[Any],
        fields: list[str] | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """``search_read`` with a domain; returns the matched rows."""
        kwargs: dict[str, Any] = {"domain": list(domain)}
        if fields is not None:
            kwargs["fields"] = list(fields)
        if limit is not None:
            kwargs["limit"] = int(limit)
        rows = self.call_kw(model, "search_read", [], kwargs)
        return [dict(row) for row in rows or []]

    def read(
        self, model: str, ids: list[int], fields: list[str] | None = None
    ) -> list[dict[str, Any]]:
        """``read`` by id; returns one row per existing id."""
        args: list[Any] = [list(ids)]
        if fields is not None:
            args.append(list(fields))
        rows = self.call_kw(model, "read", args)
        return [dict(row) for row in rows or []]

    def create(self, model: str, vals: dict[str, Any]) -> int:
        """Create one record and return its id."""
        return int(self.call_kw(model, "create", [dict(vals)]))


# --- the RUC-boundary guard (contract SOMA-INT-ODOO-001) --------------------

_COMPANY_FIELDS = ["id", "name", "vat"]


def resolve_company(client: OdooClient, ruc: str) -> dict[str, Any]:
    """The single ``res.company`` row whose VAT is ``ruc``.

    Exactly one match is required: none or several means the company scope of
    the RUC is ambiguous and every write must be refused (:class:`OdooScopeError`)
    — a wrong scope would write across a RUC boundary.
    """
    rows = client.search_read("res.company", [("vat", "=", ruc)], _COMPANY_FIELDS, limit=2)
    if len(rows) != 1:
        raise OdooScopeError(
            f"expected exactly one res.company with vat={ruc}, found {len(rows)}"
            " — refusing to guess the company scope"
        )
    return rows[0]


def require_company(client: OdooClient, ruc: str, company_id: int | None = None) -> int:
    """Resolve the company of ``ruc`` and verify an explicit ``company_id``.

    Always consults the wire — the guard never trusts a caller-supplied id on
    its own.  A mismatch raises :class:`OdooScopeError` before any write.
    """
    company = resolve_company(client, ruc)
    resolved = int(company["id"])
    if company_id is not None and int(company_id) != resolved:
        raise OdooScopeError(
            f"company_id {company_id} does not match the res.company of RUC {ruc}"
            f" (id {resolved}) — refusing to write across the RUC boundary"
        )
    return resolved
