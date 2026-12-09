# SPDX-License-Identifier: Apache-2.0
"""Shared helpers for the `test_odoo_bridge_*` modules (split from
`test_odoo_bridge.py`, REQ-QUAL-04 — one copy, no logic duplicated).

The local XML-RPC Odoo stand-in (real wire, canned protocol responses) and the
row/route builders every bridge module needs live here.
"""
from __future__ import annotations

import threading
from datetime import date
from socketserver import ThreadingMixIn
from typing import Any, cast
from xmlrpc.server import SimpleXMLRPCRequestHandler, SimpleXMLRPCServer

PASSWORD = "SomaFarm!2026"

# Real test-farm RUC (CADENA PEÑA, mod-11 valid).
RUC = "1713488185001"
COMPANY_ID = 7
TODAY = date.today().isoformat()

# A real valid 49-digit SRI clave de acceso (structure + mod-11 check digit),
# generated with the frozen algorithm (odoo_saas_ecuador/mcp_server/rules.py).
ACCESS_KEY = "0212202601171348818500120010020000000011234567813"


# --- local XML-RPC Odoo stand-in (real wire, canned protocol responses) ----


class _RpcPathHandler(SimpleXMLRPCRequestHandler):
    """Serve login/execute_kw on the real Odoo endpoint paths, not just /RPC2."""

    rpc_paths = ("/", "/RPC2", "/xmlrpc/2/common", "/xmlrpc/2/object")


class _ThreadingXmlRpcServer(ThreadingMixIn, SimpleXMLRPCServer):
    daemon_threads = True


class FakeOdooServer:
    """Minimal Odoo XML-RPC endpoint: ``login`` + ``execute_kw``, exactly as
    the ERP speaks XML-RPC.

    It stands in for the ERP transport ONLY. Responses are canned *protocol*
    results keyed by ``(model, method)`` (a plain value, or a callable
    receiving ``(args, kwargs)``); the client and the mappings under test are
    fully real."""

    UID = 7

    def __init__(self, routes: dict[tuple[str, str], Any] | None = None):
        self.calls: list[tuple] = []
        self.routes: dict[tuple[str, str], Any] = routes or {}
        # allow_none on the server side: real Odoo marshals null field values
        # in responses (street/city/email…), so the stand-in must too.
        self.server = _ThreadingXmlRpcServer(
            ("127.0.0.1", 0), _RpcPathHandler, logRequests=False, allow_none=True
        )
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        # typeshed types register_function's target as its internal
        # _DispatchProtocol; plain bound methods are the real dispatch targets.
        self.server.register_function(cast(Any, self.login), "login")
        self.server.register_function(cast(Any, self.execute_kw), "execute_kw")
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def login(self, db, user, password):
        return self.UID

    def execute_kw(self, db, uid, password, model, method, args, kwargs):
        self.calls.append((db, uid, password, model, method, args, kwargs))
        handler = self.routes.get((model, method))
        if handler is None:
            return []
        if callable(handler):
            return handler(args, kwargs)
        return handler

    def models_called(self) -> list[tuple[str, str]]:
        return [(c[3], c[4]) for c in self.calls]

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()
        return False


def _odoo_secrets(url: str) -> dict:
    return {"ODOO": {"URL": url, "DB": "testdb", "USER": "odoobot", "PASSWORD": "x"}}


def _company_row(pid: int = COMPANY_ID) -> dict:
    return {"id": pid, "name": "AGRO ANDINA CIA. LTDA.", "vat": RUC}


def _partner_row(pid: int = 42) -> dict:
    return {
        "id": pid,
        "name": "CADENA PEÑA ADRIAN RAFAEL",
        "vat": RUC,
        "street": None,
        "city": None,
        "email": None,
        "phone": None,
        "company_type": "company",
        "l10n_ec_identifier_type": "ruc",
        "l10n_ec_taxpayer_type": None,
    }


def _partner_routes(pid: int = 42, existing: bool = False) -> dict[tuple[str, str], Any]:
    """res.partner routes: find-by-VAT then create + read-back."""
    row = _partner_row(pid)

    def search(args, kwargs):
        domain = kwargs.get("domain") or []
        if domain and domain[0][0] == "vat":
            return [row] if existing else []
        return [row]  # read-back by id

    return {
        ("res.partner", "search_read"): search,
        ("res.partner", "create"): pid,
    }


def _move_row(state: str, **extra: Any) -> dict:
    row = {
        "id": 101,
        "name": "INV/2026/0001",
        "state": state,
        "move_type": "out_invoice",
        "partner_id": [42, "CADENA PEÑA ADRIAN RAFAEL"],
        "amount_total": 11.5,
        "amount_untaxed": 10.0,
        "l10n_latam_document_number": False,
        "l10n_latam_document_type_id": [5, "Factura"],
        "l10n_ec_sri_access_key": False,
        "l10n_ec_sri_status": False,
        "l10n_ec_sri_response": False,
        "company_id": [COMPANY_ID, "AGRO ANDINA CIA. LTDA."],
        "invoice_date": TODAY,
    }
    row.update(extra)
    return row


class _Pops:
    """Canned responses consumed in order; the last one repeats."""

    def __init__(self, *responses: Any):
        self._responses = list(responses)

    def __call__(self, args, kwargs):
        if len(self._responses) > 1:
            return self._responses.pop(0)
        return self._responses[0]
