# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the architect-review fixes (docs/15 F-01..F-05, F-07).

- F-01: tenant pinned to the credential; contradicting X-Tenant → 403
- F-02/F-04: DB constraints keep the hash chain unforkable and idempotent
- F-03: event status is authenticated + tenant-scoped
- F-05: Fabric anchoring is honest (no fabricated anchors)
- F-07: outbox claims rows, backs off per entry, dead-letters poison entries
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone as djtz
from django.test import Client

from apps.core.models import OutboxEntry, Tenant
from apps.interop.adapters.ledger import FabricLedgerAdapter
from apps.interop.tasks import MAX_ATTEMPTS, _handle_event_anchor, dispatch_outbox
from apps.traceability.models import Event

OCCURRED = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")

HARVEST = {
    "cte_type": "harvest",
    "occurred_at": OCCURRED,
    "kdes": {"harvest_date": "2026-12-04", "harvest_quantity": "10",
             "batch_id": "B-ARCH-1", "harvest_location": "Field 7"},
}


def _second_tenant_with_key(slug: str = "green-valley"):
    from apps.identity.models import APICredential, SomaUser

    tenant = Tenant.objects.create(name=slug.title(), slug=slug)
    user = SomaUser.objects.create(username=f"svc-{slug}", tenant=tenant,
                                   role=SomaUser.ROLE_FIELD)
    _, token = APICredential.create_key(
        name=f"key-{slug}", tenant=tenant, user=user, scopes=["events:write"])
    return tenant, token


def _mk_event(tenant, chain_index=0, **kw):
    from apps.traceability.domain.hashing import GENESIS_HASH

    defaults = dict(tenant=tenant, cte_type="harvest", occurred_at=OCCURRED,
                    kdes={}, chain_index=chain_index, prev_hash=GENESIS_HASH,
                    event_hash=uuid.uuid4().hex * 2)
    defaults.update(kw)
    return Event.objects.create(**defaults)


class TestTenantPinningF01:
    def test_cross_tenant_header_rejected(self, db, tenant, api_key):
        other, _ = _second_tenant_with_key()
        res = Client().post(
            "/api/v1/events",
            data=json.dumps(HARVEST),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {api_key}",
            HTTP_X_TENANT=other.slug,
        )
        assert res.status_code == 403
        assert "does not match" in res.json()["title"]
        assert Event.objects.filter(tenant=other).count() == 0

    def test_matching_header_accepted(self, db, tenant, api_key):
        res = Client().post(
            "/api/v1/events",
            data=json.dumps({**HARVEST, "idempotency_key": "f01-ok"}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {api_key}",
            HTTP_X_TENANT=tenant.slug,
        )
        assert res.status_code == 202, res.content
        assert Event.objects.filter(tenant=tenant).count() == 1

    def test_credential_tenant_used_without_header(self, db, tenant, api_key):
        res = Client().post(
            "/api/v1/events",
            data=json.dumps({**HARVEST, "idempotency_key": "f01-nohdr"}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {api_key}",
        )
        assert res.status_code == 202, res.content
        assert Event.objects.filter(tenant=tenant).count() == 1


class TestEventStatusTenantScopeF03:
    def test_requires_auth(self, db, tenant, api_key):
        res = Client().post(
            "/api/v1/events",
            data=json.dumps({**HARVEST, "idempotency_key": "f03-ev"}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {api_key}",
        )
        event_id = res.json()["event_id"]
        res = Client().get(f"/api/v1/events/{event_id}/status")
        assert res.status_code in (401, 403)  # rejected, never 200

    def test_other_tenants_event_is_404(self, db, tenant, api_key):
        res = Client().post(
            "/api/v1/events",
            data=json.dumps({**HARVEST, "idempotency_key": "f03-ev2"}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {api_key}",
        )
        event_id = res.json()["event_id"]
        _, other_token = _second_tenant_with_key("third-farm")
        res = Client().get(
            f"/api/v1/events/{event_id}/status",
            HTTP_AUTHORIZATION=f"Bearer {other_token}",
        )
        assert res.status_code == 404


class TestChainConstraintsF02F04:
    _event = staticmethod(_mk_event)

    def test_unique_chain_index_per_tenant(self, db, tenant):
        self._event(tenant, chain_index=1, idempotency_key="a")
        with pytest.raises(IntegrityError), transaction.atomic():
            self._event(tenant, chain_index=1, idempotency_key="b")

    def test_unique_idempotency_key_per_tenant(self, db, tenant):
        self._event(tenant, chain_index=1, idempotency_key="dup")
        with pytest.raises(IntegrityError), transaction.atomic():
            self._event(tenant, chain_index=2, idempotency_key="dup")

    def test_empty_idempotency_key_unconstrained(self, db, tenant):
        self._event(tenant, chain_index=1)
        self._event(tenant, chain_index=2)  # must not raise


class TestHonestFabricF05:
    def test_fabric_adapter_refuses_to_fabricate(self):
        adapter = FabricLedgerAdapter("/nonexistent", "chan", "traze")
        with pytest.raises(NotImplementedError):
            adapter.anchor("ev1", "hash")
        with pytest.raises(NotImplementedError):
            adapter.verify("fabric:abc")

    def test_anchor_unavailable_not_anchored(self, db, tenant, settings):
        settings.SOMA = {**settings.SOMA, "FABRIC_ENABLED": True}
        event = _mk_event(tenant, chain_index=1)
        entry = OutboxEntry.objects.create(
            tenant=tenant, event_type="event.anchor",
            payload={"event_id": event.id})
        with pytest.raises(Exception) as excinfo:
            _handle_event_anchor(entry)
        assert "not implemented" in str(excinfo.value).lower()
        event.refresh_from_db()
        assert event.fabric_status == "anchor_unavailable"


class TestOutboxDispatchF07:
    def _entry(self, tenant, event_type="event.anchor", **kw):
        return OutboxEntry.objects.create(
            tenant=tenant, event_type=event_type, payload=kw.pop("payload", {}), **kw)

    def _event(self, tenant, chain_index=1):
        return _mk_event(tenant, chain_index=chain_index)

    def test_baseline_anchor_delivers(self, db, tenant):
        event = self._event(tenant)
        self._entry(tenant, payload={"event_id": event.id})
        assert dispatch_outbox() == 1
        event.refresh_from_db()
        assert event.fabric_status == "anchored"
        assert event.fabric_tx_id.startswith("baseline:")

    def test_recall_without_webhook_defers_honestly(self, db, tenant):
        entry = self._entry(tenant, event_type="bridge.recall_proposal",
                            payload={"note": "no webhook configured"})
        dispatch_outbox()
        entry.refresh_from_db()
        assert entry.status == OutboxEntry.STATUS_FAILED  # will retry, not 'delivered'
        assert "not configured" in entry.last_error
        assert entry.next_attempt_at > djtz.now()

    def test_unknown_handler_dead_letters(self, db, tenant):
        entry = self._entry(tenant, event_type="nonsense.topic")
        dispatch_outbox()
        entry.refresh_from_db()
        assert entry.status == OutboxEntry.STATUS_DEAD
        assert "No handler" in entry.last_error

    def test_poison_entry_does_not_block_batch(self, db, tenant):
        poison = self._entry(tenant, payload={"event_id": "missing-event"})
        good_event = self._event(tenant, chain_index=2)
        good = self._entry(tenant, payload={"event_id": good_event.id})
        assert dispatch_outbox() == 1  # good delivered despite poison first
        good.refresh_from_db()
        assert good.status == OutboxEntry.STATUS_DELIVERED
        poison.refresh_from_db()
        assert poison.status == OutboxEntry.STATUS_FAILED
        assert poison.attempts == 1
        assert poison.next_attempt_at > djtz.now()  # backed off

    def test_dead_after_max_attempts(self, db, tenant):
        entry = self._entry(tenant, payload={"event_id": "missing-event"})
        OutboxEntry.objects.filter(id=entry.id).update(
            attempts=MAX_ATTEMPTS - 1, status=OutboxEntry.STATUS_FAILED,
            next_attempt_at=djtz.now() - timedelta(minutes=1))
        dispatch_outbox()
        entry.refresh_from_db()
        assert entry.status == OutboxEntry.STATUS_DEAD
