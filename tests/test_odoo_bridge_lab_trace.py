# SPDX-License-Identifier: Apache-2.0
"""Odoo bridge — lab (frozen 12-analyte contract, strict THC < 1% boundary)
and trace (the CTE seam `comprobante` = SRI clave de acceso)
(contract SOMA-INT-ODOO-001).

Split from `test_odoo_bridge.py` by test class (REQ-QUAL-04); the real-wire
XML-RPC stand-in and row builders live in `_shared_odoo`.
"""
from __future__ import annotations

import pytest
from _shared_odoo import ACCESS_KEY, COMPANY_ID, RUC, FakeOdooServer, _company_row, _odoo_secrets

from apps.odoo_bridge.client import OdooClient
from apps.odoo_bridge.lab import (
    ANALYTE_CODES,
    record_lab_analysis,
    value_conforms,
)
from apps.odoo_bridge.trace import TRACE_STAGES, register_trace_event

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
