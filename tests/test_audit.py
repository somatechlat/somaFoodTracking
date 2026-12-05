# SPDX-License-Identifier: Apache-2.0
"""Audit-trail tests (FR-SFT-42, SEC-SFT-10, G-SEC-02).

Every mutating request must land in AuditLog with actor/tenant/correlation
metadata and NEVER with request bodies (no credentials in the trail).
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from django.test import Client

from apps.core.models import AuditLog

OCCURRED = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
HARVEST = {
    "cte_type": "harvest",
    "occurred_at": OCCURRED,
    "kdes": {"harvest_date": "2026-12-04", "harvest_quantity": "10",
             "batch_id": "B-AUD-1", "harvest_location": "Field 7"},
}


class TestAuditTrail:
    def test_mutating_api_call_is_audited(self, db, tenant, api_key):
        res = Client().post(
            "/api/v1/events", data=json.dumps(HARVEST),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {api_key}",
            HTTP_X_TENANT=tenant.slug,
            HTTP_X_CORRELATION_ID="corr-audit-1")
        assert res.status_code == 202
        entry = AuditLog.objects.get(action="POST /api/v1/events")
        assert entry.actor.startswith("api_key:")
        assert entry.tenant_id == tenant.id
        assert entry.correlation_id == "corr-audit-1"
        assert entry.payload == {"status": 202}

    def test_get_requests_are_not_audited(self, db, tenant, api_key):
        Client().get("/api/v1/config/event-types",
                     HTTP_AUTHORIZATION=f"Bearer {api_key}")
        assert AuditLog.objects.count() == 0

    def test_failed_login_audited_without_password(self, db, tenant):
        SomaUser = __import__("apps.identity.models", fromlist=["SomaUser"]).SomaUser
        SomaUser.objects.create(username="aud-user", tenant=tenant,
                                password="x")
        Client().post("/farm/login", {"username": "aud-user",
                                      "password": "SuperSecret!123"})
        entries = AuditLog.objects.filter(action="POST /farm/login")
        assert entries.exists()
        blob = json.dumps(list(entries.values("actor", "action", "target", "payload")))
        assert "SuperSecret" not in blob
        assert "password" not in blob.lower()

    def test_audit_never_stores_event_payloads(self, db, tenant, api_key):
        Client().post(
            "/api/v1/events", data=json.dumps(HARVEST),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {api_key}",
            HTTP_X_TENANT=tenant.slug)
        blob = json.dumps(list(AuditLog.objects.values("payload")))
        assert "B-AUD-1" not in blob  # KDEs stay out of the trail (SEC-SFT-05)

    def test_console_login_session_user_is_audited(self, db, tenant):
        from django.contrib.auth.hashers import make_password

        from apps.identity.models import SomaUser

        SomaUser.objects.create(username="aud-maria", tenant=tenant,
                                password=make_password("SomaFarm!2026"))
        client = Client()
        client.post("/farm/login", {"username": "aud-maria",
                                    "password": "SomaFarm!2026"})
        entry = AuditLog.objects.get(action="POST /farm/login")
        assert entry.actor == "user:aud-maria"
        assert entry.tenant_id == tenant.id
