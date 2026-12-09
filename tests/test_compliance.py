# SPDX-License-Identifier: Apache-2.0
"""Compliance tests — FSMA 204 Traceability Plan + FDA sortable spreadsheet (REQ-3/4)."""
from __future__ import annotations

from io import BytesIO

import openpyxl
import pytest
from django.test import Client

from apps.compliance.fda_export import build_fda_workbook
from apps.compliance.fda_template import FDA_CTE_COLUMNS, SFT_TO_FDA_TAB
from apps.compliance.models import TraceabilityPlan
from apps.directory.models import Facility, Organization
from apps.farm.models import FarmMembership
from apps.traceability.application.record_event import record_event
from apps.traceability.domain.events import EventEnvelope
from apps.traceability.models import Lot


@pytest.fixture
def compliance_world(tenant, db):
    """One farm with an owner and a worker (password 'SomaFarm!2026')."""
    from django.contrib.auth.hashers import make_password

    from apps.identity.models import SomaUser

    org = Organization.objects.create(tenant=tenant, name="Comp Farm", kind="farm")
    Facility.objects.create(
        tenant=tenant,
        organization=org,
        name="Block 9",
        code="B9",
        latitude="10.123456",
        longitude="-84.654321",
    )
    Lot.objects.get_or_create(
        tenant=tenant,
        lot_ref="FDA-LOT-1",
        defaults={"organization": org, "unit": "kg", "quantity": 2400},
    )
    owner = SomaUser.objects.create(
        username="comp_owner", tenant=tenant, password=make_password("SomaFarm!2026")
    )
    worker = SomaUser.objects.create(
        username="comp_worker", tenant=tenant, password=make_password("SomaFarm!2026")
    )
    FarmMembership.objects.create(user=owner, organization=org, role="owner")
    FarmMembership.objects.create(user=worker, organization=org, role="worker")
    return {"org": org, "owner": owner, "worker": worker}


def login(client: Client, username: str) -> None:
    res = client.post("/farm/login", {"username": username, "password": "SomaFarm!2026"})
    assert res.status_code == 302


def col_index(tab: str, *fragments: str) -> int:
    """Index of the unique FDA column whose header contains ALL fragments."""
    for i, header in enumerate(FDA_CTE_COLUMNS[tab]):
        low = header.lower()
        if all(f.lower() in low for f in fragments):
            return i
    raise AssertionError(f"no column in {tab} matching {fragments}")


class TestTraceabilityPlan:
    def test_plan_page_lists_farm_map_with_geo(self, compliance_world):
        client = Client()
        login(client, "comp_worker")
        res = client.get(f"/compliance/plan/{compliance_world['org'].id}")
        assert res.status_code == 200
        assert b"Plan de trazabilidad" in res.content
        assert b"Mapa de la finca" in res.content
        assert b"10.123456" in res.content  # geo coordinates shown

    def test_manager_edits_plan(self, compliance_world):
        client = Client()
        login(client, "comp_owner")
        res = client.post(
            f"/compliance/plan/{compliance_world['org'].id}",
            {
                "ftl_identification": "FTL flagged at intake",
                "procedures": "Records in SFT",
                "tlc_assignment_method": "TLC at initial packing",
                "farm_map_description": "Blocks in directory",
                "poc_name": "Maria",
                "poc_email": "m@x.io",
                "poc_phone": "555",
                "effective_date": "2026-01-01",
            },
        )
        assert res.status_code == 302
        plan = TraceabilityPlan.objects.get(organization=compliance_world["org"])
        assert plan.ftl_identification == "FTL flagged at intake"
        assert plan.poc_email == "m@x.io"

    def test_worker_cannot_edit_plan(self, compliance_world):
        client = Client()
        login(client, "comp_worker")
        res = client.post(
            f"/compliance/plan/{compliance_world['org'].id}",
            {
                "ftl_identification": "hacked",
            },
        )
        assert res.status_code == 404
        assert not TraceabilityPlan.objects.filter(
            organization=compliance_world["org"], ftl_identification="hacked"
        ).exists()

    def test_non_member_gets_404(self, compliance_world, tenant):
        from django.contrib.auth.hashers import make_password

        from apps.identity.models import SomaUser

        outsider = SomaUser.objects.create(
            username="comp_out", tenant=tenant, password=make_password("SomaFarm!2026")
        )
        client = Client()
        login(client, outsider.username)
        assert client.get(f"/compliance/plan/{compliance_world['org'].id}").status_code == 404


class TestFDAWorkbook:
    def _harvest_event(self, tenant):
        return record_event(
            EventEnvelope(
                tenant_slug=tenant.slug,
                cte_type="harvest",
                occurred_at="2026-12-01T12:00:00Z",
                kdes={
                    "harvest_date": "2026-12-01",
                    "harvest_quantity": "2400",
                    "batch_id": "FDA-LOT-1",
                    "harvest_location": "Block 9",
                    "crop_type": "tomato",
                    "crop_variety": "Roma VF",
                },
                outputs=({"lot_ref": "FDA-LOT-1", "qty": 2400, "uom": "kg"},),
                source={"system": "test"},
            ),
            idempotency_key="t1",
        )

    def test_workbook_has_exact_fda_tabs_and_headers(self, tenant, compliance_world):
        data = build_fda_workbook(tenant=tenant, base_url="http://localhost:8000")
        wb = openpyxl.load_workbook(BytesIO(data))
        assert wb.sheetnames == list(FDA_CTE_COLUMNS)
        for tab, columns in FDA_CTE_COLUMNS.items():
            headers = [c.value for c in wb[tab][1]]
            assert headers == list(columns), f"headers must match the FDA template: {tab}"

    def test_harvest_event_fills_harvesting_tab(self, tenant, compliance_world):
        self._harvest_event(tenant)
        data = build_fda_workbook(
            tenant=tenant, organization=compliance_world["org"], base_url="http://localhost:8000"
        )
        wb = openpyxl.load_workbook(BytesIO(data))
        rows = list(wb["Harvesting"].iter_rows(min_row=2, values_only=True))
        assert len(rows) == 1
        row = rows[0]
        assert row[col_index("Harvesting", "commodity (e.g.")] == "tomato"
        assert row[col_index("Harvesting", "quantity (e.g.")] == "2400"
        assert row[col_index("Harvesting", "harvest date")] == "12/01/2026"
        assert row[col_index("Harvesting", "name of the field or other growing area")] == "Block 9"

    def test_shipment_dispatch_fills_shipping_tab(self, tenant, compliance_world):
        record_event(
            EventEnvelope(
                tenant_slug=tenant.slug,
                cte_type="shipment_dispatch",
                occurred_at="2026-12-02T09:00:00Z",
                kdes={
                    "shipment_id": "SHP-1",
                    "dispatch_datetime": "2026-12-02",
                    "dispatch_location": "Block 9",
                    "batch": "FDA-LOT-1",
                    "quantity": "100",
                    "unit": "kg",
                    "carrier": "ACME",
                    "destination": "Fresh Mart DC",
                },
                inputs=({"lot_ref": "FDA-LOT-1", "qty": 100, "uom": "kg"},),
                source={"system": "test"},
            ),
            idempotency_key="t2",
        )
        data = build_fda_workbook(
            tenant=tenant, organization=compliance_world["org"], base_url="http://localhost:8000"
        )
        wb = openpyxl.load_workbook(BytesIO(data))
        rows = list(wb["Shipping"].iter_rows(min_row=2, values_only=True))
        assert len(rows) == 1
        row = rows[0]
        assert row[col_index("Shipping", "traceability lot code (the")] == "FDA-LOT-1"
        assert row[col_index("Shipping", "quantity (e.g.")] == "100"
        # destination = immediate subsequent recipient business name
        assert (
            row[col_index("Shipping", "immediate subsequent recipient", "business name")]
            == "Fresh Mart DC"
        )
        assert row[col_index("Shipping", "shipping date")] == "12/02/2026"

    def test_unmapped_columns_are_blank_not_fabricated(self, tenant, compliance_world):
        self._harvest_event(tenant)
        data = build_fda_workbook(tenant=tenant, organization=compliance_world["org"])
        wb = openpyxl.load_workbook(BytesIO(data))
        rows = list(wb["Harvesting"].iter_rows(min_row=2, values_only=True))
        # phone numbers are not captured by SFT — must stay blank, never invented
        assert rows[0][col_index("Harvesting", "farm where the food was harvested", "phone")] in (
            None,
            "",
        )

    def test_mapping_table_covers_only_known_sft_types(self):
        from apps.traceability.domain.catalog import CTE_TYPES

        for sft_type in SFT_TO_FDA_TAB:
            if sft_type not in CTE_TYPES:
                # allowed only for documented gaps (REQ-13 cooling / seafood FLBR)
                assert sft_type in ("cooling", "first_land_receiving")


class TestFDASpreadsheetAPI:
    def test_api_requires_bearer(self, client, tenant):
        assert client.get("/api/v1/compliance/fda-spreadsheet").status_code in (401, 403)

    def test_api_returns_xlsx_with_bearer(self, client, tenant, compliance_world):
        from apps.identity.models import APICredential

        _cred, token = APICredential.create_key(
            name="compliance-test",
            tenant=tenant,
            user=compliance_world["owner"],
            scopes=["compliance"],
        )
        res = client.get("/api/v1/compliance/fda-spreadsheet", HTTP_AUTHORIZATION=f"Bearer {token}")
        assert res.status_code == 200
        assert (
            res["Content-Type"]
            == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        wb = openpyxl.load_workbook(BytesIO(res.content))
        assert wb.sheetnames == list(FDA_CTE_COLUMNS)
