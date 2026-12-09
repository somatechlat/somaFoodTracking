# SPDX-License-Identifier: Apache-2.0
"""Odoo bridge — UI: the Odoo anchor card on the farms screen
(contract SOMA-INT-ODOO-001).

Split from `test_odoo_bridge.py` by test class (REQ-QUAL-04); the real-wire
XML-RPC stand-in and row builders live in `_shared_odoo`.
"""
from __future__ import annotations

import pytest
from _shared_odoo import PASSWORD, RUC, FakeOdooServer, _odoo_secrets, _partner_routes
from django.test import Client

from apps.core.models import AuditLog
from apps.directory.models import Organization
from apps.farm.models import FarmMembership

# --- UI: the Odoo anchor card on the farms screen ---------------------------


@pytest.fixture()
def world(tenant, db):
    from django.contrib.auth.hashers import make_password

    from apps.identity.models import SomaUser

    owner = SomaUser.objects.create(
        username="odoo_owner", tenant=tenant, password=make_password(PASSWORD)
    )
    viewer = SomaUser.objects.create(
        username="odoo_viewer", tenant=tenant, password=make_password(PASSWORD)
    )
    org = Organization.objects.create(
        tenant=tenant,
        name="CADENA PEÑA",
        kind="farm",
        ruc=RUC,
        legal_name="CADENA PEÑA ADRIAN RAFAEL",
    )
    FarmMembership.objects.create(user=owner, organization=org, role="owner")
    FarmMembership.objects.create(user=viewer, organization=org, role="viewer")
    return {"tenant": tenant, "owner": owner, "viewer": viewer, "org": org}


def _login(client: Client, username: str) -> None:
    r = client.post("/farm/login", {"username": username, "password": PASSWORD})
    assert r.status_code == 302


@pytest.mark.django_db
class TestAnchorCard:
    def test_card_renders_for_a_manager(self, world):
        client = Client()
        _login(client, "odoo_owner")
        html = client.get("/farm/farms").content.decode()
        assert "Anclaje de Odoo" in html
        assert 'value="odoo_anchor"' in html
        assert "sin anclar" in html

    def test_anchor_writes_erp_ref_and_audits(self, world, settings):
        with FakeOdooServer(_partner_routes()) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            client = Client()
            _login(client, "odoo_owner")
            r = client.post(
                "/farm/farms",
                {"action": "odoo_anchor", "id": world["org"].id},
                follow=True,
            )
        assert r.status_code == 200
        body = r.content.decode()
        # The anchor *message* is a Python-side f-string (English, untranslated).
        assert "Anchored to Odoo res.partner 42" in body
        assert "anclado · 42" in body
        world["org"].refresh_from_db()
        assert world["org"].erp_ref == "42"
        log = AuditLog.objects.get(action="odoo_anchor", target=str(world["org"].id))
        assert log.payload["erp_ref"] == "42"
        assert ("res.partner", "create") in server.models_called()

    def test_viewer_cannot_anchor(self, world, settings):
        with FakeOdooServer(_partner_routes()) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            client = Client()
            _login(client, "odoo_viewer")
            html = client.get("/farm/farms").content.decode()
            assert 'value="odoo_anchor"' not in html  # no anchor button for viewers
            r = client.post("/farm/farms", {"action": "odoo_anchor", "id": world["org"].id})
        assert r.status_code == 403
        world["org"].refresh_from_db()
        assert world["org"].erp_ref == ""
        assert (
            server.models_called() == [] or ("res.partner", "create") not in server.models_called()
        )

    def test_anchor_reports_unavailable_honestly(self, world, settings):
        settings.SECRETS = {k: v for k, v in settings.SECRETS.items() if k != "ODOO"}
        client = Client()
        _login(client, "odoo_owner")
        r = client.post(
            "/farm/farms",
            {"action": "odoo_anchor", "id": world["org"].id},
            follow=True,
        )
        assert r.status_code == 200
        assert "not configured" in r.content.decode()
        world["org"].refresh_from_db()
        assert world["org"].erp_ref == ""
