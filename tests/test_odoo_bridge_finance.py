# SPDX-License-Identifier: Apache-2.0
"""Odoo bridge — finance: create + post invoice → clave de acceso, payments and
credit notes (contract SOMA-INT-ODOO-001).

Split from `test_odoo_bridge.py` by test class (REQ-QUAL-04); the real-wire
XML-RPC stand-in and row builders live in `_shared_odoo`.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import pytest
from _shared_odoo import (
    ACCESS_KEY,
    COMPANY_ID,
    RUC,
    TODAY,
    FakeOdooServer,
    _company_row,
    _move_row,
    _odoo_secrets,
    _partner_row,
    _Pops,
)

from apps.odoo_bridge.client import OdooClient, OdooScopeError
from apps.odoo_bridge.finance import (
    create_credit_note,
    create_invoice,
    post_invoice,
    record_payment,
    validate_access_key,
)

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
