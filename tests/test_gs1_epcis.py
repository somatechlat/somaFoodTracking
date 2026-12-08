# SPDX-License-Identifier: Apache-2.0
"""EPCIS 2.0 + CBV 2.0 export tests (REQ-7).

The vocabulary tests pin the mapping to the REAL CBV 2.0 values (transcribed
from the normative EPCIS 2.0 JSON Schema enum / CBV 2.0 §7.1.3 + §7.2.3).  They
also pin the verified fact that CBV 2.0 has NO `harvesting` or `processing`
business step (the task brief's illustrative names): `commissioning` and
`creating_class_instance` are the documented CBV choices instead.
"""
from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from django.test import Client

from apps.gs1.epcis import (
    CBV_BIZSTEPS,
    CBV_DISPOSITIONS,
    CTE_EPCIS_MAPPING,
    EPCIS_CONTEXT,
    SKIPPED_EVENTS_KEY,
    WARNINGS_KEY,
    build_epcis_document,
)
from apps.traceability.domain.catalog import CTE_TYPES
from apps.traceability.models import Event, EventLot, Lot

OCCURRED = datetime.now(UTC) - timedelta(hours=1)
VALID_GTIN14 = "79521141123453"  # EPC TDS §7.18 example
VALID_GLN = "4012345000009"


def _make_event(tenant, cte_type, lot_links=(), **kdes) -> Event:
    chain_index = Event.objects.filter(tenant=tenant).count()
    event = Event.objects.create(
        tenant=tenant,
        cte_type=cte_type,
        occurred_at=OCCURRED,
        kdes=kdes,
        prev_hash="0" * 64,
        event_hash=hashlib.sha256(uuid4().bytes).hexdigest(),
        chain_index=chain_index,
    )
    for side, lot, qty in lot_links:
        EventLot.objects.create(
            event=event,
            lot=lot,
            side=side,
            quantity=Decimal(qty) if qty is not None else None,
            unit=lot.unit if qty is not None else "",
        )
    return event


@pytest.fixture()
def gs1_data(tenant):
    """One product with a registered GTIN + GLN, one lot, one without GTIN."""
    from apps.catalog.models import ProductProfile
    from apps.directory.models import Facility, Organization
    from apps.gs1.models import Gln, Gtin

    product = ProductProfile.objects.create(tenant=tenant, name="Golden Apples")
    Gtin.objects.create(
        tenant=tenant,
        gtin=VALID_GTIN14,
        company_prefix="9521141",
        product_name="Golden Apples",
        product=product,
    )
    org = Organization.objects.create(tenant=tenant, name="Soma Farms", kind="farm")
    facility = Facility.objects.create(tenant=tenant, organization=org, name="Block 7")
    Gln.objects.create(
        tenant=tenant, gln=VALID_GLN, company_prefix="4012345", name="Block 7", facility=facility
    )
    lot = Lot.objects.create(
        tenant=tenant, lot_ref="LOT-1", product=product, quantity=Decimal(500), unit="kg"
    )
    plain_lot = Lot.objects.create(
        tenant=tenant, lot_ref="LOT-RAW", quantity=Decimal(12), unit="kg"
    )
    return {
        "product": product,
        "facility": facility,
        "org": org,
        "lot": lot,
        "plain_lot": plain_lot,
    }


class TestCteToCbvMapping:
    def test_mapping_covers_every_cte_type(self):
        assert set(CTE_EPCIS_MAPPING) == set(
            CTE_TYPES
        ), "every CTE type must have an explicit, documented CBV mapping"

    def test_biz_steps_are_real_cbv2_vocabulary(self):
        for name, mapping in CTE_EPCIS_MAPPING.items():
            assert mapping.biz_step in CBV_BIZSTEPS, name

    def test_dispositions_are_real_cbv2_vocabulary(self):
        for name, mapping in CTE_EPCIS_MAPPING.items():
            if mapping.disposition is not None:
                assert mapping.disposition in CBV_DISPOSITIONS, name

    def test_actions_follow_epcis2_action_enum(self):
        for name, mapping in CTE_EPCIS_MAPPING.items():
            if mapping.event_type == "TransformationEvent":
                assert (
                    mapping.action is None
                ), "EPCIS 2.0 TransformationEvent has no action field (§7.4.5)"
            else:
                assert mapping.action in {"OBSERVE", "ADD", "DELETE"}, name

    def test_cbv2_has_no_harvesting_or_processing_bizstep(self):
        # Verifies the vocabulary transcription against the CBV 2.0 reality:
        # the illustrative names from the task brief do not exist.
        assert "harvesting" not in CBV_BIZSTEPS
        assert "processing" not in CBV_BIZSTEPS
        assert {
            "commissioning",
            "creating_class_instance",
            "packing",
            "repackaging",
            "receiving",
            "shipping",
            "transporting",
            "retail_selling",
            "cycle_counting",
            "holding",
        } <= CBV_BIZSTEPS


@pytest.mark.django_db
class TestEpcisDocument:
    def _doc(self, tenant, events):
        return build_epcis_document(tenant, events)

    def test_document_envelope(self, tenant, gs1_data):
        lot = gs1_data["lot"]
        _make_event(tenant, "harvest", [("output", lot, "500")], harvest_date="2026-12-04")
        doc = self._doc(tenant, [Event.objects.get(tenant=tenant)])
        assert doc["@context"] == [EPCIS_CONTEXT]
        assert doc["type"] == "EPCISDocument"
        assert doc["schemaVersion"] == "2.0.0"
        datetime.fromisoformat(doc["creationDate"])
        assert len(doc["epcisBody"]["eventList"]) == 1

    def test_harvest_maps_to_commissioning_add(self, tenant, gs1_data):
        lot = gs1_data["lot"]
        _make_event(tenant, "harvest", [("output", lot, "500")], harvest_date="2026-12-04")
        event_json = self._doc(tenant, [Event.objects.get(tenant=tenant)])["epcisBody"][
            "eventList"
        ][0]
        assert event_json["type"] == "ObjectEvent"
        assert event_json["action"] == "ADD"
        assert event_json["bizStep"] == "commissioning"
        assert event_json["disposition"] == "active"
        assert event_json["eventTimeZoneOffset"] == "+00:00"
        datetime.fromisoformat(event_json["eventTime"])
        datetime.fromisoformat(event_json["recordTime"])

    def test_processing_is_transformation_without_action(self, tenant, gs1_data):
        lot, plain = gs1_data["lot"], gs1_data["plain_lot"]
        _make_event(
            tenant,
            "processing",
            [("input", lot, "500"), ("output", plain, "12")],
            processing_method="pressing",
        )
        event_json = self._doc(tenant, [Event.objects.get(tenant=tenant)])["epcisBody"][
            "eventList"
        ][0]
        assert event_json["type"] == "TransformationEvent"
        assert "action" not in event_json  # EPCIS 2.0 §7.4.5
        assert event_json["bizStep"] == "creating_class_instance"
        assert "transformationID" in event_json
        assert len(event_json["inputQuantityList"]) == 1
        assert len(event_json["outputQuantityList"]) == 1

    def test_lgtin_used_when_gtin_registered(self, tenant, gs1_data):
        lot = gs1_data["lot"]
        _make_event(tenant, "harvest", [("output", lot, "500")])
        event_json = self._doc(tenant, [Event.objects.get(tenant=tenant)])["epcisBody"][
            "eventList"
        ][0]
        element = event_json["quantityList"][0]
        # TDS §7.18 construction from GTIN 79521141123453 / prefix 9521141 / lot LOT-1
        assert element["epcClass"] == "urn:epc:class:lgtin:9521141.712345.LOT-1"
        assert element["quantity"] == 500.0
        assert element["uom"] == "KGM"  # UN/ECE Rec 20 for kg

    def test_user_vocabulary_uri_without_gtin(self, tenant, gs1_data):
        plain = gs1_data["plain_lot"]
        _make_event(tenant, "harvest", [("output", plain, "12")])
        event_json = self._doc(tenant, [Event.objects.get(tenant=tenant)])["epcisBody"][
            "eventList"
        ][0]
        element = event_json["quantityList"][0]
        assert element["epcClass"] == "https://somafoodtracking.somatech.dev/lots/LOT-RAW"
        assert "uom" in element

    def test_readpoint_sgln_when_gln_registered(self, tenant, gs1_data):
        lot, facility = gs1_data["lot"], gs1_data["facility"]
        event = _make_event(tenant, "harvest", [("output", lot, "500")])
        Event.objects.filter(pk=event.pk).update(facility=facility)
        event_json = self._doc(tenant, [Event.objects.get(tenant=tenant)])["epcisBody"][
            "eventList"
        ][0]
        assert event_json["readPoint"] == {"id": "urn:epc:id:sgln:4012345.00000.0"}
        assert event_json["bizLocation"] == {"id": "urn:epc:id:sgln:4012345.00000.0"}

    @pytest.mark.parametrize(
        "status,expected",
        [
            ("pass", "conformant"),
            ("Passed inspection", "conformant"),
            ("fail", "non_conformant"),
            ("non-conformant", "non_conformant"),
            ("pending", None),
        ],
    )
    def test_quality_inspection_disposition_from_kde(self, tenant, gs1_data, status, expected):
        lot = gs1_data["lot"]
        _make_event(tenant, "quality_inspection", [("output", lot, None)], quality_status=status)
        event_json = self._doc(tenant, [Event.objects.get(tenant=tenant)])["epcisBody"][
            "eventList"
        ][0]
        assert event_json["bizStep"] == "inspecting"
        assert event_json.get("disposition") == expected

    def test_unmapped_cte_is_skipped_and_reported(self, tenant, gs1_data):
        lot = gs1_data["lot"]
        _make_event(tenant, "climate_monitoring", [("output", lot, None)])
        _make_event(tenant, "harvest", [("output", lot, "500")])
        doc = self._doc(tenant, Event.objects.filter(tenant=tenant).order_by("occurred_at", "id"))
        event_list = doc["epcisBody"]["eventList"]
        assert [e["bizStep"] for e in event_list] == ["commissioning"]
        skipped = doc[SKIPPED_EVENTS_KEY]
        assert len(skipped) == 1
        assert skipped[0]["cte_type"] == "climate_monitoring"
        assert skipped[0]["reason"] == "cte-type-not-mapped-to-cbv"

    def test_every_exported_vocabulary_value_is_official(self, tenant, gs1_data):
        lot, plain = gs1_data["lot"], gs1_data["plain_lot"]
        for cte in CTE_TYPES:
            _make_event(
                tenant, cte, [("output", lot, "500"), ("input", plain, "12")], quality_status="pass"
            )
        doc = self._doc(tenant, Event.objects.filter(tenant=tenant))
        for event_json in doc["epcisBody"]["eventList"]:
            assert event_json["bizStep"] in CBV_BIZSTEPS
            if "disposition" in event_json:
                assert event_json["disposition"] in CBV_DISPOSITIONS
            if event_json["type"] == "ObjectEvent":
                assert event_json["action"] in {"OBSERVE", "ADD", "DELETE"}
            else:
                assert "action" not in event_json

    def test_unknown_uom_is_omitted_with_warning(self, tenant, gs1_data):
        lot = gs1_data["lot"]
        lot.unit = "furlongs"
        lot.save(update_fields=["unit"])
        _make_event(tenant, "harvest", [("output", lot, "500")])
        doc = self._doc(tenant, [Event.objects.get(tenant=tenant)])
        element = doc["epcisBody"]["eventList"][0]["quantityList"][0]
        assert "uom" not in element
        assert any(w["reason"] == "uom-not-in-uncefact-rec20" for w in doc[WARNINGS_KEY])

    def test_event_without_lots_warns(self, tenant, gs1_data):
        _make_event(tenant, "irrigation", [], irrigation_method="drip")
        doc = self._doc(tenant, [Event.objects.get(tenant=tenant)])
        event_json = doc["epcisBody"]["eventList"][0]
        assert event_json["epcList"] == []
        assert any(w["reason"] == "event-without-lots" for w in doc[WARNINGS_KEY])


@pytest.mark.django_db
class TestEpcisApi:
    def test_requires_authentication(self, tenant, gs1_data):
        res = Client().get("/api/v1/gs1/epcis/LOT-1")
        assert res.status_code in (401, 403)

    def test_export_returns_jsonld(self, tenant, api_key, gs1_data):
        lot = gs1_data["lot"]
        _make_event(tenant, "harvest", [("output", lot, "500")])
        res = Client().get(
            "/api/v1/gs1/epcis/LOT-1",
            HTTP_AUTHORIZATION=f"Bearer {api_key}",
            HTTP_X_TENANT="soma-farms",
        )
        assert res.status_code == 200
        assert res["Content-Type"] == "application/ld+json"
        body = res.json()
        assert body["type"] == "EPCISDocument"
        assert body["epcisBody"]["eventList"][0]["bizStep"] == "commissioning"

    def test_unknown_lot_is_problem_json(self, tenant, api_key, gs1_data):
        res = Client().get(
            "/api/v1/gs1/epcis/NOPE",
            HTTP_AUTHORIZATION=f"Bearer {api_key}",
            HTTP_X_TENANT="soma-farms",
        )
        assert res.status_code == 404
        assert res["Content-Type"] == "application/problem+json"
        assert res.json()["type"].endswith("lot-not-found")
