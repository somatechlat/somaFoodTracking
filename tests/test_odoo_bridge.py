# SPDX-License-Identifier: Apache-2.0
"""Odoo bridge — the SomaFood→Odoo outbound write path (contract SOMA-INT-ODOO-001).

Covers `apps/odoo_bridge` over a real local XML-RPC server (the FakeOdooSriServer
wire pattern from `test_farm_management.py`): real wire, real XML-RPC, canned
*protocol* responses keyed by (model, method) — the client and the mappings
under test are fully real.

Areas: client (fail-closed), the RUC-boundary guard (`resolve_company` /
`require_company`), partners (idempotent anchor on `Organization.erp_ref`),
finance (create+post invoice → clave de acceso, wrong-company refusal,
payments, credit notes), inventory (harvest lot upsert + done IN receipt),
lab (frozen 12-analyte contract, strict THC < 1% boundary), trace (CTE seam
`comprobante` = SRI clave de acceso) and the farms-screen anchor card.
"""
from __future__ import annotations

import threading
from datetime import date, timedelta
from socketserver import ThreadingMixIn
from typing import Any, cast
from xmlrpc.server import SimpleXMLRPCRequestHandler, SimpleXMLRPCServer

import pytest
from django.test import Client

from apps.core.models import AuditLog
from apps.directory.models import Organization
from apps.farm.models import FarmMembership
from apps.odoo_bridge.client import (
    CLIENT_REF_PATTERN,
    OdooClient,
    OdooRejected,
    OdooScopeError,
    OdooUnavailable,
    require_company,
    resolve_company,
    validate_client_ref,
)
from apps.odoo_bridge.finance import (
    create_credit_note,
    create_invoice,
    post_invoice,
    record_payment,
    validate_access_key,
)
from apps.odoo_bridge.inventory import register_harvest_lot
from apps.odoo_bridge.lab import (
    ANALYTE_CODES,
    record_lab_analysis,
    value_conforms,
)
from apps.odoo_bridge.partners import ensure_partner, fetch_partner
from apps.odoo_bridge.trace import TRACE_STAGES, register_trace_event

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


# --- client: fail-closed + happy path ---------------------------------------


class TestOdooClient:
    def test_unconfigured_secrets_raise_unavailable(self, settings):
        settings.SECRETS = {k: v for k, v in settings.SECRETS.items() if k != "ODOO"}
        with pytest.raises(OdooUnavailable) as exc:
            OdooClient()
        assert "not configured" in str(exc.value)

    def test_unreachable_raises_unavailable(self, settings):
        settings.SECRETS = {**settings.SECRETS, **_odoo_secrets("http://127.0.0.1:9")}
        with pytest.raises(OdooUnavailable):
            OdooClient().login()

    def test_happy_login_and_execute_kw(self, settings):
        routes = {("res.company", "search_read"): [_company_row()]}
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            client = OdooClient()
            assert client.login() == FakeOdooServer.UID
            rows = client.search_read("res.company", [("vat", "=", RUC)], ["id", "name", "vat"], 2)
        assert rows[0]["vat"] == RUC
        db, uid, _pwd, model, method, _args, kwargs = server.calls[0]
        assert (db, uid, model, method) == (
            "testdb",
            FakeOdooServer.UID,
            "res.company",
            "search_read",
        )
        # domain tuples marshal to arrays on the XML-RPC wire.
        assert kwargs["domain"] == [["vat", "=", RUC]]

    def test_odoo_fault_becomes_rejected(self, settings):
        def boom(args, kwargs):
            import xmlrpc.client

            raise xmlrpc.client.Fault(2, "AccessError")

        with FakeOdooServer({("res.partner", "create"): boom}) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(OdooRejected):
                OdooClient().create("res.partner", {"name": "x"})

    def test_client_ref_validation_is_strict(self):
        assert validate_client_ref(None) is None
        assert validate_client_ref("lot-2026:001") == "lot-2026:001"
        assert CLIENT_REF_PATTERN == "^[A-Za-z0-9._:-]{1,128}$"
        for bad in ("with space", "", "x" * 129):
            with pytest.raises(ValueError):
                validate_client_ref(bad)


class TestWireBoundary:
    """None never crosses the wire: optional values travel as absent keys."""

    def test_none_valued_keys_are_dropped_before_the_wire(self, settings):
        routes = {("res.partner", "create"): 42, ("account.move", "create"): 101}
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            client = OdooClient()
            client.create("res.partner", {"name": "X", "vat": RUC, "street": None, "phone": None})
            client.call_kw(
                "account.move",
                "create",
                [
                    {
                        "name": "move",
                        "partner_id": None,
                        "invoice_line_ids": [[0, 0, {"n": "l", "product_id": None}]],
                    }
                ],
                {"limit": None, "fields": ["id"]},
            )
        create_args = next(c for c in server.calls if (c[3], c[4]) == ("res.partner", "create"))[5]
        assert create_args[0] == {"name": "X", "vat": RUC}  # street/phone absent, not null
        move_kwargs = next(c for c in server.calls if (c[3], c[4]) == ("account.move", "create"))[6]
        assert move_kwargs == {"fields": ["id"]}  # limit absent
        move_vals = next(c for c in server.calls if (c[3], c[4]) == ("account.move", "create"))[5][
            0
        ]
        assert "partner_id" not in move_vals
        assert move_vals["invoice_line_ids"][0][2] == {"n": "l"}  # nested dict filtered too

    def test_positional_arguments_keep_their_positions(self, settings):
        with FakeOdooServer({}) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            OdooClient().call_kw("m", "f", [None, 1])
        args = server.calls[0][5]
        assert args == [None, 1]  # a list keeps every element — positions carry meaning

    def test_payment_refuses_a_move_without_partner(self, settings):
        routes = {
            ("res.company", "search_read"): [_company_row()],
            ("account.move", "search_read"): [
                _move_row("posted", partner_id=False, amount_residual=5.5)
            ],
        }
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(ValueError):
                record_payment(OdooClient(), ruc=RUC, invoice_id=101)
        assert ("account.payment", "create") not in server.models_called()


# --- the RUC-boundary guard -------------------------------------------------


class TestCompanyBoundary:
    def test_resolve_company_matches_ruc(self, settings):
        with FakeOdooServer({("res.company", "search_read"): [_company_row()]}) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            company = resolve_company(OdooClient(), RUC)
        assert company["id"] == COMPANY_ID
        assert company["vat"] == RUC

    def test_missing_company_refuses_the_write(self, settings):
        with FakeOdooServer({("res.company", "search_read"): []}) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(OdooScopeError):
                register_harvest_lot(
                    OdooClient(),
                    ruc=RUC,
                    lot_name="LOT-1",
                    product_id=66,
                    crop_code="cacao",
                    qty=10.0,
                )
        assert ("stock.lot", "create") not in server.models_called()

    def test_explicit_company_mismatch_refuses_the_write(self, settings):
        routes = {("res.company", "search_read"): [_company_row()]}
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(OdooScopeError):
                create_invoice(
                    OdooClient(),
                    ruc=RUC,
                    company_id=99,
                    partner_id=42,
                    lines=[{"description": "x", "quantity": 1, "unit_price": 1.0}],
                )
        assert ("account.move", "create") not in server.models_called()

    def test_require_company_verifies_explicit_id(self, settings):
        with FakeOdooServer({("res.company", "search_read"): [_company_row()]}) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            client = OdooClient()
            assert require_company(client, RUC, COMPANY_ID) == COMPANY_ID
            with pytest.raises(OdooScopeError):
                require_company(client, RUC, 99)
        assert server.models_called()  # the guard talks to the wire, never guesses


# --- partners: idempotent anchor on Organization.erp_ref --------------------


@pytest.mark.django_db
class TestPartners:
    def _org(self, tenant, **fields: Any) -> Organization:
        return Organization.objects.create(
            tenant=tenant,
            name="CADENA PEÑA",
            kind="farm",
            ruc=RUC,
            legal_name="CADENA PEÑA ADRIAN RAFAEL",
            **fields,
        )

    def test_ensure_partner_creates_and_writes_erp_ref(self, tenant, settings):
        org = self._org(tenant)
        routes = _partner_routes()
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            out = ensure_partner(OdooClient(), org)
        org.refresh_from_db()
        assert org.erp_ref == "42"
        assert out["status"] == "ok"
        assert out["created"] is True
        assert out["partner"]["id"] == 42
        assert out["partner"]["vat"] == RUC
        assert out["erp_ref"] == "42"
        create = next(c for c in server.calls if c[4] == "create")
        vals = create[5][0]
        assert vals["name"] == "CADENA PEÑA ADRIAN RAFAEL"  # legal_name wins
        assert vals["vat"] == RUC
        assert vals["company_type"] == "company"
        assert vals["l10n_ec_identifier_type"] == "ruc"
        assert create[0] == "testdb"  # db-scoped

    def test_ensure_partner_is_idempotent_by_vat(self, tenant, settings):
        org = self._org(tenant)
        with FakeOdooServer(_partner_routes(existing=True)) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            out = ensure_partner(OdooClient(), org)
        org.refresh_from_db()
        assert org.erp_ref == "42"
        assert out["already_exists"] is True
        assert out["partner"]["id"] == 42
        assert ("res.partner", "create") not in server.models_called()

    def test_ensure_partner_never_reanchors_to_a_different_partner(self, tenant, settings):
        org = self._org(tenant, erp_ref="77")
        with FakeOdooServer(_partner_routes(existing=True)) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(OdooScopeError):
                ensure_partner(OdooClient(), org)
        org.refresh_from_db()
        assert org.erp_ref == "77"
        assert ("res.partner", "create") not in server.models_called()

    def test_ensure_partner_refuses_second_anchor_when_vat_missing(self, tenant, settings):
        org = self._org(tenant, erp_ref="77")
        with FakeOdooServer(_partner_routes(existing=False)) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(OdooScopeError):
                ensure_partner(OdooClient(), org)
        org.refresh_from_db()
        assert org.erp_ref == "77"
        assert ("res.partner", "create") not in server.models_called()

    def test_ensure_partner_requires_a_valid_ruc(self, tenant, settings):
        org = Organization.objects.create(tenant=tenant, name="No RUC", kind="farm")
        with FakeOdooServer({}) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(ValueError):
                ensure_partner(OdooClient(), org)
        assert server.calls == []

    def test_fetch_partner_reads_by_vat(self, settings):
        with FakeOdooServer({("res.partner", "search_read"): [_partner_row()]}) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            partner = fetch_partner(OdooClient(), RUC)
            missing = fetch_partner(OdooClient(), "1710034065")
        assert partner is not None and partner["id"] == 42
        assert partner["company_type"] == "company"
        assert missing is None
        assert server.models_called()[0] == ("res.partner", "search_read")


# --- finance: create + post invoice → clave de acceso -----------------------


class TestFinance:
    def _finance_routes(self) -> dict[tuple[str, str], Any]:
        return {
            ("res.company", "search_read"): [_company_row()],
            ("res.company", "read"): [
                {
                    "id": COMPANY_ID,
                    "name": "AGRO ANDINA CIA. LTDA.",
                    "vat": RUC,
                    "l10n_ec_sri_environment": "2",
                    "l10n_ec_certificate_id": [3, "cert.p12"],
                }
            ],
            ("res.partner", "search_read"): [_partner_row()],
            ("l10n_latam.document.type", "search_read"): [
                {"id": 5, "code": "01", "name": "Factura"}
            ],
            ("account.tax", "search_read"): [{"id": 9, "name": "IVA 15%", "amount": 15.0}],
            ("account.move", "create"): 101,
            ("account.move", "search_read"): _Pops(
                [_move_row("draft")],
                [_move_row("draft")],
                [
                    _move_row(
                        "posted",
                        l10n_ec_sri_access_key=ACCESS_KEY,
                        l10n_ec_sri_status="AUTORIZADO",
                    )
                ],
            ),
            ("account.move", "action_post"): True,
            ("account.move", "action_send_sri"): True,
        }

    def test_create_and_post_invoice_returns_the_access_key_payload(self, settings):
        routes = self._finance_routes()
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            client = OdooClient()
            created = create_invoice(
                client,
                ruc=RUC,
                partner_id=42,
                description="Wholesale sale",
                lines=[
                    {
                        "description": "Cacao en bruto",
                        "quantity": 2,
                        "unit_price": 5.0,
                        "product_id": 66,
                        "tax_rate": 15,
                    }
                ],
            )
            posted = post_invoice(client, ruc=RUC, invoice_id=101)

        # create mirrors tool_create_invoice's return shape
        assert created["status"] == "ok"
        assert created["invoice_id"] == 101
        assert created["state"] == "draft"
        assert created["document_type"]["code"] == "01"
        assert created["amount_total"] == 11.5
        assert created["partner"] == {"id": 42, "name": "CADENA PEÑA ADRIAN RAFAEL", "vat": RUC}
        assert created["consumidor_final"] is False
        assert created["next"].startswith("post_invoice")

        # the move on the wire: out_invoice, RUC-scoped company, tool line shape
        move_create = next(c for c in server.calls if (c[3], c[4]) == ("account.move", "create"))
        vals = move_create[5][0]
        assert move_create[0] == "testdb"  # db-scoped
        assert vals["move_type"] == "out_invoice"
        assert vals["partner_id"] == 42
        assert vals["company_id"] == COMPANY_ID
        assert vals["invoice_date"] == TODAY
        assert vals["narration"] == "Wholesale sale"
        # XML-RPC marshals Python tuples to arrays, so the recorded line
        # commands arrive as lists-of-lists, not lists-of-tuples.
        assert vals["invoice_line_ids"] == [
            [
                0,
                0,
                {
                    "name": "Cacao en bruto",
                    "quantity": 2.0,
                    "price_unit": 5.0,
                    "product_id": 66,
                    "tax_ids": [[6, 0, [9]]],
                },
            ]
        ]

        # post mirrors tool_post_invoice: the SRI access key is l10n_ec_sri_access_key
        assert posted["status"] == "ok"
        assert posted["posted"] is True
        assert posted["sri_sent"] is True
        assert posted["state"] == "posted"
        assert posted["clave_acceso"] == ACCESS_KEY
        assert posted["clave_valida"]["valid"] is True
        assert posted["sri_status"] == "AUTORIZADO"
        assert ("account.move", "action_post") in server.models_called()
        assert ("account.move", "action_send_sri") in server.models_called()

    def test_post_refuses_an_invoice_of_another_company(self, settings):
        routes = self._finance_routes()
        routes[("account.move", "search_read")] = [_move_row("draft", company_id=[8, "OTRA CIA"])]
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(OdooScopeError):
                post_invoice(OdooClient(), ruc=RUC, invoice_id=101)
        assert ("account.move", "action_post") not in server.models_called()

    def test_record_payment_mirrors_the_tool(self, settings):
        routes = self._finance_routes()
        routes[("account.move", "search_read")] = _Pops(
            [_move_row("posted", amount_residual=5.5, payment_state="not_paid")],
            [{"amount_residual": 0.0, "payment_state": "paid"}],
        )
        routes[("account.journal", "search_read")] = [{"id": 3, "name": "Bank", "type": "bank"}]
        routes[("account.payment", "create")] = 201
        routes[("account.payment", "action_post")] = True
        routes[("account.payment", "search_read")] = [
            {"id": 201, "name": "PAY/001", "state": "posted", "amount": 5.5, "date": TODAY}
        ]
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            out = record_payment(OdooClient(), ruc=RUC, invoice_id=101)
        assert out["status"] == "ok"
        assert out["payment_id"] == 201
        assert out["invoice_residual"] == 0.0
        assert out["invoice_payment_state"] == "paid"
        pay_create = next(c for c in server.calls if (c[3], c[4]) == ("account.payment", "create"))
        vals = pay_create[5][0]
        assert vals["payment_type"] == "inbound"
        assert vals["invoice_ids"] == [[6, 0, [101]]]
        assert vals["journal_id"] == 3

    def test_credit_note_requires_a_legal_reason(self, settings):
        routes = self._finance_routes()
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(ValueError):
                create_credit_note(
                    OdooClient(),
                    ruc=RUC,
                    invoice_id=101,
                    reason="swapped for another product",
                    nc_reason="exchange",
                )
        assert ("account.move", "create") not in server.models_called()

    def test_credit_note_annulment_window_is_enforced(self, settings):
        routes = self._finance_routes()
        old = (date.today() - timedelta(days=90)).isoformat()
        routes[("account.move", "search_read")] = [_move_row("posted", invoice_date=old)]
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(ValueError):
                create_credit_note(
                    OdooClient(),
                    ruc=RUC,
                    invoice_id=101,
                    reason="wrong document",
                    nc_reason="annulment",
                )
        assert ("account.move", "create") not in server.models_called()

    def test_credit_note_creates_the_refund_and_posts(self, settings):
        routes = self._finance_routes()
        routes[("account.move", "search_read")] = _Pops(
            [_move_row("posted")],
            [
                {
                    "id": 301,
                    "name": "NC/2026/0001",
                    "amount_total": 11.5,
                    "l10n_ec_sri_access_key": ACCESS_KEY,
                    "l10n_ec_sri_status": "AUTORIZADO",
                }
            ],
        )
        routes[("account.move.line", "search_read")] = [
            {
                "id": 900,
                "name": "Cacao en bruto",
                "quantity": 2.0,
                "price_unit": 5.0,
                "product_id": [66, "Cacao"],
                "tax_ids": [9],
            }
        ]
        routes[("l10n_latam.document.type", "search_read")] = [
            {"id": 6, "code": "04", "name": "Nota de Crédito"}
        ]
        routes[("account.move", "create")] = 301
        routes[("account.move", "action_post")] = True
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            out = create_credit_note(
                OdooClient(),
                ruc=RUC,
                invoice_id=101,
                reason="goods arrived damaged",
                nc_reason="return",
            )
        assert out["status"] == "ok"
        assert out["credit_note_id"] == 301
        assert out["original_invoice_id"] == 101
        assert out["nc_reason"] == "return"
        assert out["nc_legal_reason"] == "Aceptación de devolución"
        assert out["cod_doc"] == "04"
        assert out["posted"] is True
        assert out["clave_acceso"] == ACCESS_KEY
        refund = [c for c in server.calls if (c[3], c[4]) == ("account.move", "create")][-1]
        vals = refund[5][0]
        assert vals["move_type"] == "out_refund"
        assert vals["company_id"] == COMPANY_ID
        assert vals["invoice_line_ids"][0][2]["product_id"] == 66

    def test_access_key_validation_pins_the_frozen_mod11(self):
        valid = validate_access_key(ACCESS_KEY)
        assert valid["valid"] is True
        assert valid["doc_type"] == "01"
        assert valid["ruc_emisor"] == RUC
        assert valid["ambiente"] == "2"
        tampered = ACCESS_KEY[:48] + "0"
        assert validate_access_key(tampered)["valid"] is False
        assert validate_access_key("123")["valid"] is False


# --- inventory: harvest lot upsert + done IN receipt ------------------------


class TestInventory:
    def _inventory_routes(self) -> dict[tuple[str, str], Any]:
        lot_row = {
            "id": 501,
            "name": "LOT-2026-001",
            "l10n_ec_crop_type": [3, "Cacao"],
            "l10n_ec_variety": "Nacional",
            "l10n_ec_harvest_date": "2026-12-01",
            "l10n_ec_lab_state": "pending",
            "company_id": [COMPANY_ID, "AGRO ANDINA CIA. LTDA."],
        }
        return {
            ("res.company", "search_read"): [_company_row()],
            ("stock.lot", "search_read"): _Pops([], [lot_row]),
            ("stock.lot", "read"): [lot_row],
            ("stock.lot", "create"): 501,
            ("product.product", "read"): [
                {"id": 66, "name": "Cacao en bruto", "tracking": "lot", "uom_id": [1, "Units"]}
            ],
            ("l10n_ec.agro.crop", "search_read"): [{"id": 3, "code": "cacao", "name": "Cacao"}],
            ("stock.picking.type", "search_read"): [
                {
                    "id": 21,
                    "default_location_src_id": [8, "Vendors"],
                    "default_location_dest_id": [9, "Stock"],
                }
            ],
            ("stock.picking", "create"): 701,
            ("stock.picking", "action_confirm"): True,
            ("stock.move.line", "create"): 801,
            ("stock.picking", "button_validate"): True,
            ("stock.picking", "search_read"): [{"id": 701, "state": "done"}],
        }

    def _register(self, client):
        return register_harvest_lot(
            client,
            ruc=RUC,
            lot_name="LOT-2026-001",
            product_id=66,
            crop_code="cacao",
            variety="Nacional",
            harvest_date="2026-12-01",
            qty=250.0,
        )

    def test_register_harvest_lot_upserts_by_name_and_receives(self, settings):
        routes = self._inventory_routes()
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            client = OdooClient()
            first = self._register(client)
            second = self._register(client)

        # first call: the lot + the done receipt (contract §6.1, 100% at harvest)
        assert first["status"] == "ok"
        assert first["created"] is True
        assert first["lot_id"] == 501
        assert first["crop"] == "Cacao"
        assert first["receipt_id"] == 701
        assert first["receipt_state"] == "done"
        lot_vals = next(c for c in server.calls if (c[3], c[4]) == ("stock.lot", "create"))[5][0]
        assert lot_vals["name"] == "LOT-2026-001"
        assert lot_vals["product_id"] == 66
        assert lot_vals["l10n_ec_crop_type"] == 3
        assert lot_vals["company_id"] == COMPANY_ID
        assert lot_vals["product_qty"] == 250.0
        pick_vals = next(c for c in server.calls if (c[3], c[4]) == ("stock.picking", "create"))[5][
            0
        ]
        assert pick_vals["picking_type_id"] == 21
        assert pick_vals["location_id"] == 8
        assert pick_vals["location_dest_id"] == 9
        assert pick_vals["company_id"] == COMPANY_ID
        assert pick_vals["move_ids"][0][2]["product_id"] == 66
        assert pick_vals["move_ids"][0][2]["product_uom_qty"] == 250.0
        line_vals = next(c for c in server.calls if (c[3], c[4]) == ("stock.move.line", "create"))[
            5
        ][0]
        assert line_vals["lot_id"] == 501
        assert line_vals["quantity"] == 250.0
        assert ("stock.picking", "button_validate") in server.models_called()

        # second call: idempotent by name — no second lot, no second receipt
        assert second["created"] is False
        assert second["lot_id"] == 501
        assert second["receipt_id"] is None
        assert len([c for c in server.calls if (c[3], c[4]) == ("stock.lot", "create")]) == 1
        assert len([c for c in server.calls if (c[3], c[4]) == ("stock.picking", "create")]) == 1

    def test_product_without_lot_tracking_is_refused(self, settings):
        routes = self._inventory_routes()
        routes[("product.product", "read")] = [
            {"id": 66, "name": "Cacao en bruto", "tracking": "none", "uom_id": [1, "Units"]}
        ]
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(ValueError):
                self._register(OdooClient())
        assert ("stock.lot", "create") not in server.models_called()


# --- lab: the frozen 12-analyte contract + strict THC boundary --------------


class TestLab:
    def test_frozen_contract_has_the_12_analytes(self):
        assert len(ANALYTE_CODES) == 12
        assert set(ANALYTE_CODES) >= {"thc", "cbd", "humedad", "residuos", "microbiologia"}
        assert value_conforms("thc", 0.99, 1.0) is True
        assert value_conforms("thc", 1.0, 1.0) is False  # boundary is STRICT
        assert value_conforms("thc", 1.5, 1.0) is False

    def test_unknown_analyte_is_rejected_before_the_wire(self, settings):
        with FakeOdooServer({}) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(ValueError):
                record_lab_analysis(
                    OdooClient(),
                    ruc=RUC,
                    lot_id=501,
                    analyte="mystery",
                    value=1.0,
                    analysis_date="2026-12-01",
                )
        assert server.calls == []

    @pytest.mark.parametrize("value", [1.0, 1.5])
    def test_thc_at_or_above_the_limit_is_rejected(self, settings, value):
        with FakeOdooServer({}) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(ValueError):
                record_lab_analysis(
                    OdooClient(),
                    ruc=RUC,
                    lot_id=501,
                    analyte="thc",
                    value=value,
                    analysis_date="2026-12-01",
                )
        assert server.calls == []

    def test_valid_analysis_reaches_the_wire_with_the_frozen_code(self, settings):
        lot_row = {"id": 501, "name": "LOT-2026-001", "company_id": [COMPANY_ID, "AGRO"]}
        routes = {
            ("res.company", "search_read"): [_company_row()],
            ("stock.lot", "search_read"): [lot_row],
            ("l10n_ec.agro.analysis", "create"): 9001,
            ("l10n_ec.agro.analysis", "read"): [
                {
                    "id": 9001,
                    "analyte": "thc",
                    "panel": "cannabinoides",
                    "value": 0.42,
                    "unit": "%",
                    "limit": 1.0,
                    "loq": 0.01,
                    "passed": True,
                    "analysis_date": "2026-12-01",
                    "lab_name": "Lab SAE",
                    "lab_accreditation": "ISO 17025",
                    "coa_ref": "COA-1",
                    "lot_id": [501, "LOT-2026-001"],
                }
            ],
            ("stock.lot", "read"): [{"id": 501, "l10n_ec_lab_state": "passed"}],
        }
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            out = record_lab_analysis(
                OdooClient(),
                ruc=RUC,
                lot_id=501,
                analyte="Thc",
                value=0.42,
                analysis_date="2026-12-01",
                loq=0.01,
                lab_name="Lab SAE",
                coa_ref="COA-1",
            )
        assert out["status"] == "ok"
        assert out["analysis_id"] == 9001
        assert out["lot_name"] == "LOT-2026-001"
        assert out["analyte"] == "thc"
        assert out["passed"] is True
        assert out["lab_state"] == "passed"
        vals = next(c for c in server.calls if (c[3], c[4]) == ("l10n_ec.agro.analysis", "create"))[
            5
        ][0]
        assert vals["analyte"] == "thc"  # the frozen code, normalized
        assert vals["panel"] == "cannabinoides"
        assert vals["unit"] == "%"
        assert vals["limit"] == 1.0
        assert vals["lot_id"] == 501

    def test_unknown_panel_is_rejected(self, settings):
        with FakeOdooServer({}) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(ValueError):
                record_lab_analysis(
                    OdooClient(),
                    ruc=RUC,
                    lot_id=501,
                    analyte="thc",
                    value=0.4,
                    analysis_date="2026-12-01",
                    panel="not-a-panel",
                )
        assert server.calls == []


# --- trace: the CTE seam (comprobante = SRI clave de acceso) ----------------


class TestTrace:
    def test_register_trace_event_carries_the_comprobante(self, settings):
        lot_row = {"id": 501, "name": "LOT-2026-001", "company_id": [COMPANY_ID, "AGRO"]}
        routes = {
            ("res.company", "search_read"): [_company_row()],
            ("stock.lot", "search_read"): [lot_row],
            ("l10n_ec.agro.trace_event", "create"): 3001,
            ("l10n_ec.agro.trace_event", "read"): [
                {
                    "id": 3001,
                    "stage": "sale",
                    "qty": 100.0,
                    "partner_id": [42, "CADENA PEÑA ADRIAN RAFAEL"],
                    "comprobante": ACCESS_KEY,
                    "event_date": "2026-12-02 10:30:00",
                    "lot_id": [501, "LOT-2026-001"],
                }
            ],
        }
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            out = register_trace_event(
                OdooClient(),
                ruc=RUC,
                lot_id=501,
                stage="sale",
                event_date="2026-12-02T10:30:00",
                qty=100.0,
                partner_id=42,
                comprobante=ACCESS_KEY,
            )
        assert out["status"] == "ok"
        assert out["event_id"] == 3001
        assert out["lot_name"] == "LOT-2026-001"
        assert out["comprobante"] == ACCESS_KEY  # the CTE seam
        vals = next(
            c for c in server.calls if (c[3], c[4]) == ("l10n_ec.agro.trace_event", "create")
        )[5][0]
        assert vals["stage"] == "sale"
        assert vals["event_date"] == "2026-12-02 10:30:00"
        assert vals["comprobante"] == ACCESS_KEY

    def test_invalid_stage_is_rejected_before_the_wire(self, settings):
        with FakeOdooServer({}) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(ValueError):
                register_trace_event(
                    OdooClient(),
                    ruc=RUC,
                    lot_id=501,
                    stage="shipping",
                    event_date="2026-12-02",
                )
        assert server.calls == []
        assert TRACE_STAGES == frozenset(
            {
                "inputs",
                "cultivation",
                "harvest",
                "processing",
                "analysis",
                "storage",
                "sale",
                "delivery",
                "recall",
            }
        )


# --- UI: the Odoo anchor card on the farms screen ---------------------------


@pytest.fixture()
def world(tenant, db):
    from django.contrib.auth.hashers import make_password

    from apps.identity.models import SomaUser

    owner = SomaUser.objects.create(
        username="odoo_owner", tenant=tenant, password=make_password(PASSWORD)
    )
    viewer = SomaUser.objects.create(
        username="odoo_viewer", tenant=tenant, password=make_password(PASSWORD)
    )
    org = Organization.objects.create(
        tenant=tenant,
        name="CADENA PEÑA",
        kind="farm",
        ruc=RUC,
        legal_name="CADENA PEÑA ADRIAN RAFAEL",
    )
    FarmMembership.objects.create(user=owner, organization=org, role="owner")
    FarmMembership.objects.create(user=viewer, organization=org, role="viewer")
    return {"tenant": tenant, "owner": owner, "viewer": viewer, "org": org}


def _login(client: Client, username: str) -> None:
    r = client.post("/farm/login", {"username": username, "password": PASSWORD})
    assert r.status_code == 302


@pytest.mark.django_db
class TestAnchorCard:
    def test_card_renders_for_a_manager(self, world):
        client = Client()
        _login(client, "odoo_owner")
        html = client.get("/farm/farms").content.decode()
        assert "Odoo anchor" in html
        assert 'value="odoo_anchor"' in html
        assert "not anchored" in html

    def test_anchor_writes_erp_ref_and_audits(self, world, settings):
        with FakeOdooServer(_partner_routes()) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            client = Client()
            _login(client, "odoo_owner")
            r = client.post(
                "/farm/farms",
                {"action": "odoo_anchor", "id": world["org"].id},
                follow=True,
            )
        assert r.status_code == 200
        body = r.content.decode()
        assert "Anchored to Odoo res.partner 42" in body
        assert "anchored · 42" in body
        world["org"].refresh_from_db()
        assert world["org"].erp_ref == "42"
        log = AuditLog.objects.get(action="odoo_anchor", target=str(world["org"].id))
        assert log.payload["erp_ref"] == "42"
        assert ("res.partner", "create") in server.models_called()

    def test_viewer_cannot_anchor(self, world, settings):
        with FakeOdooServer(_partner_routes()) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            client = Client()
            _login(client, "odoo_viewer")
            html = client.get("/farm/farms").content.decode()
            assert 'value="odoo_anchor"' not in html  # no anchor button for viewers
            r = client.post("/farm/farms", {"action": "odoo_anchor", "id": world["org"].id})
        assert r.status_code == 403
        world["org"].refresh_from_db()
        assert world["org"].erp_ref == ""
        assert (
            server.models_called() == [] or ("res.partner", "create") not in server.models_called()
        )

    def test_anchor_reports_unavailable_honestly(self, world, settings):
        settings.SECRETS = {k: v for k, v in settings.SECRETS.items() if k != "ODOO"}
        client = Client()
        _login(client, "odoo_owner")
        r = client.post(
            "/farm/farms",
            {"action": "odoo_anchor", "id": world["org"].id},
            follow=True,
        )
        assert r.status_code == 200
        assert "not configured" in r.content.decode()
        world["org"].refresh_from_db()
        assert world["org"].erp_ref == ""
