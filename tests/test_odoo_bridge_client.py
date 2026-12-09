# SPDX-License-Identifier: Apache-2.0
"""Odoo bridge — client (fail-closed), the wire boundary and the RUC-boundary
guard (`resolve_company` / `require_company`) (contract SOMA-INT-ODOO-001).

Split from `test_odoo_bridge.py` by test class (REQ-QUAL-04); the real-wire
XML-RPC stand-in and row builders live in `_shared_odoo`.
"""
from __future__ import annotations

import pytest
from _shared_odoo import (
    COMPANY_ID,
    RUC,
    FakeOdooServer,
    _company_row,
    _move_row,
    _odoo_secrets,
)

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
from apps.odoo_bridge.finance import create_invoice, record_payment
from apps.odoo_bridge.inventory import register_harvest_lot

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
