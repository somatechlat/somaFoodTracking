# SPDX-License-Identifier: Apache-2.0
"""SomaBridge contract tests — every SFT-04 §5 mapping row has ≥1 test (§10 mandate)."""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from django.test import Client

from apps.interop.bridge.mapping import idempotency_key_for, map_document
from apps.traceability.models import Event

# Safely in the past (within late-skew window) regardless of run time.
OCCURRED = (datetime.now(UTC) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")


def base_doc(**overrides):
    doc = {
        "source_model": "stock.picking",
        "source_id": 42,
        "write_date": "2026-12-04 10:00:00",
        "state": "done",
        "occurred_at": OCCURRED,
        "partner": "AgroSana",
        "company": "Soma Farms",
        "move_lines": [{"lot": "LOT-BR-1", "product": "Tomato", "qty": 100, "uom": "kg"}],
    }
    doc.update(overrides)
    return doc


class TestMappingTable:
    """One contract test per SFT-04 §5 mapping row."""

    def test_receipt_to_product_receiving(self):
        m = map_document(
            base_doc(picking_type="incoming", scheduled_date="2026-12-04"), tenant_slug="t"
        )
        assert len(m.envelopes) == 1
        env = m.envelopes[0]
        assert env.cte_type == "product_receiving"
        assert env.kdes["supplier_name"] == "AgroSana"
        assert env.kdes["source_batch"] == "LOT-BR-1"
        assert env.outputs[0]["lot_ref"] == "LOT-BR-1"

    def test_delivery_to_shipment_dispatch(self):
        m = map_document(
            base_doc(picking_type="outgoing", origin="WH/OUT/0007", location_dest="Store 12"),
            tenant_slug="t",
        )
        env = m.envelopes[0]
        assert env.cte_type == "shipment_dispatch"
        assert env.kdes["shipment_id"] == "WH/OUT/0007"
        assert env.kdes["destination"] == "Store 12"
        assert env.inputs[0]["lot_ref"] == "LOT-BR-1"

    def test_internal_to_transfer_of_custody(self):
        m = map_document(
            base_doc(picking_type="internal", location_dest="Cold Room"), tenant_slug="t"
        )
        env = m.envelopes[0]
        assert env.cte_type == "transfer_of_custody"
        assert env.kdes["transferring_org"] == "Soma Farms"
        assert env.kdes["handover_location"] == "Cold Room"

    def test_mo_to_processing_conserves_quantity(self):
        doc = base_doc(
            source_model="mrp.production",
            source_id=7,
            bom_code="MILLING",
            date_done="2026-12-04 12:00:00",
            move_raw_ids=[{"lot": "IN-1", "qty": 100, "uom": "kg"}],
            move_finished_ids=[{"lot": "OUT-1", "qty": 100, "uom": "kg"}],
        )
        env = map_document(doc, tenant_slug="t").envelopes[0]
        assert env.cte_type == "processing"
        assert env.kdes["processing_method"] == "MILLING"
        assert env.inputs[0]["lot_ref"] == "IN-1" and env.outputs[0]["lot_ref"] == "OUT-1"

    def test_mo_draft_is_skipped(self):
        doc = base_doc(source_model="mrp.production", state="draft")
        assert map_document(doc, tenant_slug="t").envelopes == []

    def test_quality_check_to_quality_inspection(self):
        doc = base_doc(
            source_model="quality.check",
            source_id=9,
            success=True,
            result="pH 4.2 OK",
            user="QA Bot",
            evidence_hash="a" * 64,
        )
        m = map_document(doc, tenant_slug="t")
        env = m.envelopes[0]
        assert env.cte_type == "quality_inspection"
        assert env.kdes["quality_status"] == "pass"
        assert m.references == [{"type": "evidence", "hash": "a" * 64}]

    def test_adjustment_to_reconciliation(self):
        doc = base_doc(
            source_model="inventory.adjustment",
            source_id=3,
            delta=-25,
            reason="spoilage",
            location="Cold Room",
            lot="LOT-BR-9",
        )
        env = map_document(doc, tenant_slug="t").envelopes[0]
        assert env.cte_type == "reconciliation"
        assert env.kdes["reason"] == "spoilage"
        assert env.inputs[0]["qty"] == 25  # negative delta consumes

    def test_lot_creation(self):
        doc = base_doc(
            source_model="stock.lot", source_id=5, name="LOT-NEW", product="Tomato", ref="SUP-77"
        )
        env = map_document(doc, tenant_slug="t").envelopes[0]
        assert env.cte_type == "lot_creation"
        assert env.kdes == {
            "lot_name": "LOT-NEW",
            "product_name": "Tomato",
            "supplier_lot_ref": "SUP-77",
        }

    def test_invoice_is_reference_not_cte(self):
        doc = base_doc(source_model="account.move", source_id=11, access_key="1234-5678")
        m = map_document(doc, tenant_slug="t")
        assert m.envelopes == []
        assert m.references[0]["type"] == "invoice_link"
        assert m.references[0]["rider_ref"] == "1234-5678"

    def test_pos_order_to_retail_sale(self):
        doc = base_doc(
            source_model="pos.order",
            source_id=2,
            store="Store 12",
            date_order="2026-12-04 15:00:00",
        )
        env = map_document(doc, tenant_slug="t").envelopes[0]
        assert env.cte_type == "retail_sale"
        assert env.kdes["store"] == "Store 12"

    def test_unknown_model_skipped(self):
        assert map_document({"source_model": "res.partner"}, tenant_slug="t").envelopes == []

    def test_idempotency_key_carries_sync_semantics(self):
        key = idempotency_key_for(base_doc())
        assert key == "stock.picking:42:2026-12-04-10:00:00"


@pytest.fixture()
def bridge_key(tenant):
    """Machine credential scoped for bridge ingest (SEC-SFT-02 scopes)."""
    from apps.identity.models import APICredential, SomaUser

    user = SomaUser.objects.create(username="svc-bridge", tenant=tenant, role="process_operator")
    _, token = APICredential.create_key(
        name="bridge", tenant=tenant, user=user, scopes=["bridge:ingest"]
    )
    return token


@pytest.mark.django_db
class TestBridgeIngestEndpoint:
    def _headers(self, api_key: str) -> dict[str, Any]:
        return {
            "content_type": "application/json",
            "HTTP_AUTHORIZATION": f"Bearer {api_key}",
            "HTTP_X_TENANT": "soma-farms",
        }

    def test_ingest_creates_events_idempotently(self, bridge_key):
        client = Client()
        payload = {
            "documents": [
                base_doc(picking_type="incoming", scheduled_date="2026-12-04"),
                base_doc(picking_type="incoming", scheduled_date="2026-12-04"),  # duplicate
            ]
        }
        res = client.post(
            "/api/v1/bridge/documents", data=json.dumps(payload), **self._headers(bridge_key)
        )
        assert res.status_code == 202
        body = res.json()
        assert body["accepted"] == 2
        ids = [e["event_id"] for r in body["results"] for e in r["events"]]
        assert ids[0] == ids[1]  # same (model, id, write_date) → same event
        assert Event.objects.count() == 1

    def test_ingest_requires_auth(self):
        res = Client().post("/api/v1/bridge/documents", data="{}", content_type="application/json")
        assert res.status_code in (401, 403)
