# SPDX-License-Identifier: Apache-2.0
"""Machine-scope enforcement tests (SEC-SFT-02, G-SEC-01 / architect F-09).

Fail closed: a machine credential may only call endpoints whose
`required_scope` it carries; empty scope lists are always denied.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

from django.test import Client

OCCURRED = (datetime.now(UTC) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
HARVEST = {
    "cte_type": "harvest",
    "occurred_at": OCCURRED,
    "kdes": {
        "harvest_date": "2026-12-04",
        "harvest_quantity": "10",
        "batch_id": "B-SCOPE-1",
        "harvest_location": "Field 7",
    },
}


def _key(tenant, scopes):
    from apps.identity.models import APICredential, SomaUser

    user = SomaUser.objects.create(
        username=f"svc-{'-'.join(scopes) or 'none'}", tenant=tenant, role="field_operator"
    )
    _, token = APICredential.create_key(name="scope-test", tenant=tenant, user=user, scopes=scopes)
    return token


class TestScopeEnforcement:
    def test_write_key_cannot_read_event_status(self, db, tenant):
        from apps.traceability.models import Event

        event = Event.objects.create(
            tenant=tenant,
            cte_type="harvest",
            occurred_at=OCCURRED,
            kdes={},
            chain_index=1,
            prev_hash="0" * 64,
            event_hash="a" * 64,
        )
        token = _key(tenant, ["events:write"])
        res = Client().get(
            f"/api/v1/events/{event.id}/status", HTTP_AUTHORIZATION=f"Bearer {token}"
        )
        assert res.status_code == 403

    def test_read_key_cannot_write_events(self, db, tenant):
        token = _key(tenant, ["events:read"])
        res = Client().post(
            "/api/v1/events",
            data=json.dumps(HARVEST),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == 403

    def test_events_key_cannot_use_ai(self, db, tenant):
        token = _key(tenant, ["events:read", "events:write"])
        res = Client().post(
            "/api/v1/ai/ask",
            data=json.dumps({"question": "hi"}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == 403

    def test_empty_scopes_fail_closed(self, db, tenant):
        token = _key(tenant, [])
        res = Client().post(
            "/api/v1/events",
            data=json.dumps(HARVEST),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == 403

    def test_right_scope_works_end_to_end(self, db, tenant):
        token = _key(tenant, ["events:write"])
        res = Client().post(
            "/api/v1/events",
            data=json.dumps({**HARVEST, "kdes": {**HARVEST["kdes"], "batch_id": "B-SCOPE-2"}}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == 202

    def test_bridge_scope_guards_ingest(self, db, tenant):
        token = _key(tenant, ["events:write", "events:read"])
        res = Client().post(
            "/api/v1/bridge/documents",
            data=json.dumps({"document": {}}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == 403
