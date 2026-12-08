# SPDX-License-Identifier: Apache-2.0
"""Event Collection API integration tests (SFT-07 §3, FR-SFT-01/03/05)."""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import pytest
from django.test import Client

from apps.traceability.domain.hashing import GENESIS_HASH, event_hash
from apps.traceability.models import Event, EventLot, Lot

# Always safely in the past (within the 72h late-skew window) regardless of run time.
OCCURRED = (datetime.now(UTC) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")


@pytest.mark.django_db
class TestEventCollection:
    def _post(self, client: Client, payload: dict, **headers):
        return client.post(
            "/api/v1/events",
            data=json.dumps(payload),
            content_type="application/json",
            **headers,
        )

    def test_record_event_accepted(self, tenant, api_key):
        client = Client()
        res = self._post(
            client,
            {
                "cte_type": "harvest",
                "occurred_at": OCCURRED,
                "kdes": {
                    "harvest_date": "2026-12-04",
                    "harvest_quantity": "500",
                    "batch_id": "LOT-1",
                    "harvest_location": "Block 7",
                },
                "outputs": [{"lot_ref": "LOT-1", "qty": 500, "uom": "kg"}],
            },
            HTTP_X_TENANT="soma-farms",
            HTTP_AUTHORIZATION=f"Bearer {api_key}",
        )
        assert res.status_code == 202
        body = res.json()
        assert body["status"] == "recorded"
        assert len(body["event_hash"]) == 64

        event = Event.objects.get(id=body["event_id"])
        assert event.prev_hash == GENESIS_HASH
        assert Lot.objects.filter(tenant=tenant, lot_ref="LOT-1").exists()
        assert EventLot.objects.filter(event=event, side="output").count() == 1
        # anchoring enqueued via outbox
        from apps.core.models import OutboxEntry

        assert OutboxEntry.objects.filter(event_type="event.anchor").exists()

    def test_validation_error_is_problem_json(self, tenant, api_key):
        client = Client()
        res = self._post(
            client,
            {
                "cte_type": "harvest",
                "occurred_at": OCCURRED,
                "kdes": {"harvest_date": "2026-12-04"},
            },
            HTTP_X_TENANT="soma-farms",
            HTTP_AUTHORIZATION=f"Bearer {api_key}",
        )
        assert res.status_code == 422
        assert res["Content-Type"] == "application/problem+json"
        body = res.json()
        assert body["type"].endswith("event-validation")
        assert {e["code"] for e in body["errors"]} == {"missing_kde"}

    def test_idempotency_replays_original(self, tenant, api_key):
        client = Client()
        payload = {
            "cte_type": "harvest",
            "occurred_at": OCCURRED,
            "kdes": {
                "harvest_date": "2026-12-04",
                "harvest_quantity": "500",
                "batch_id": "LOT-2",
                "harvest_location": "Block 7",
            },
            "outputs": [{"lot_ref": "LOT-2", "qty": 500, "uom": "kg"}],
        }
        auth = {"HTTP_X_TENANT": "soma-farms", "HTTP_AUTHORIZATION": f"Bearer {api_key}"}
        r1 = self._post(client, payload, HTTP_IDEMPOTENCY_KEY="k-123", **auth)
        r2 = self._post(client, payload, HTTP_IDEMPOTENCY_KEY="k-123", **auth)
        assert r1.status_code == 202 and r2.status_code == 202
        assert r1.json()["event_id"] == r2.json()["event_id"]
        assert Event.objects.count() == 1

    def test_chain_links_events_per_tenant(self, tenant, api_key):
        client = Client()
        base = {
            "cte_type": "harvest",
            "occurred_at": OCCURRED,
            "kdes": {
                "harvest_date": "2026-12-04",
                "harvest_quantity": "500",
                "batch_id": "L",
                "harvest_location": "B",
            },
        }
        auth = {"HTTP_X_TENANT": "soma-farms", "HTTP_AUTHORIZATION": f"Bearer {api_key}"}
        self._post(client, base, **auth)
        self._post(client, base, **auth)
        e1 = Event.objects.order_by("chain_index")[0]
        e2 = Event.objects.order_by("chain_index")[1]
        assert e1.prev_hash == GENESIS_HASH
        assert e2.prev_hash == e1.event_hash
        assert e2.event_hash == event_hash(e1.event_hash, e2.raw_envelope)

    def test_late_event_quarantined(self, tenant, api_key):
        client = Client()
        res = self._post(
            client,
            {
                "cte_type": "harvest",
                "occurred_at": "2026-01-01T10:00:00Z",
                "kdes": {
                    "harvest_date": "2026-01-01",
                    "harvest_quantity": "500",
                    "batch_id": "OLD",
                    "harvest_location": "B",
                },
                "outputs": [{"lot_ref": "OLD", "qty": 500, "uom": "kg"}],
            },
            HTTP_X_TENANT="soma-farms",
            HTTP_AUTHORIZATION=f"Bearer {api_key}",
        )
        assert res.status_code == 202
        assert res.json()["status"] == "quarantined"
        assert "late_event" in res.json()["warnings"]


@pytest.mark.django_db
class TestLotJourney:
    def test_journey_redacts_personnel_kdes(self, tenant, api_key):
        client = Client()
        client.post(
            "/api/v1/events",
            data=json.dumps(
                {
                    "cte_type": "harvest",
                    "occurred_at": OCCURRED,
                    "kdes": {
                        "harvest_date": "2026-12-04",
                        "harvest_quantity": "500",
                        "batch_id": "LOT-J",
                        "harvest_location": "Block 7",
                        "inspector_name": "Jane Auditor",
                    },
                    "outputs": [{"lot_ref": "LOT-J", "qty": 500, "uom": "kg"}],
                }
            ),
            content_type="application/json",
            HTTP_X_TENANT="soma-farms",
            HTTP_AUTHORIZATION=f"Bearer {api_key}",
        )

        res = client.get("/api/v1/lots/LOT-J/journey", HTTP_X_TENANT="soma-farms")
        assert res.status_code == 200
        body = res.json()
        assert body["lot_ref"] == "LOT-J"
        assert len(body["events"]) == 1
        summary = body["events"][0]["summary"]
        assert "inspector_name" not in summary  # redacted (FR-SFT-16)
        assert summary["harvest_location"] == "Block 7"

    def test_unknown_lot_is_problem_json(self, tenant):
        client = Client()
        res = client.get("/api/v1/lots/NOPE/journey", HTTP_X_TENANT="soma-farms")
        assert res.status_code == 404
        assert res["Content-Type"] == "application/problem+json"


@pytest.mark.django_db
class TestConfigEndpoints:
    def test_event_types_catalog(self):
        res = Client().get("/api/v1/config/event-types")
        assert res.status_code == 200
        types = res.json()["event_types"]
        assert any(t["cte_type"] == "harvest" for t in types)

    def test_branding_is_personalization_as_data(self, tenant):
        res = Client().get("/api/v1/config/branding", {"tenant": "soma-farms"})
        assert res.status_code == 200
        body = res.json()
        assert body["tenant"] == "soma-farms"
        assert "design_tokens" in body and "feature_flags" in body
        assert body["feature_flags"]["scan"] is True
