# SPDX-License-Identifier: Apache-2.0
"""Odoo bridge — inventory: harvest lot upsert + done IN receipt (contract
§6.1, 100% at harvest) (contract SOMA-INT-ODOO-001).

Split from `test_odoo_bridge.py` by test class (REQ-QUAL-04); the real-wire
XML-RPC stand-in and row builders live in `_shared_odoo`.
"""
from __future__ import annotations

from typing import Any

import pytest
from _shared_odoo import COMPANY_ID, RUC, FakeOdooServer, _company_row, _odoo_secrets, _Pops

from apps.odoo_bridge.client import OdooClient
from apps.odoo_bridge.inventory import register_harvest_lot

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
