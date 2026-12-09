# SPDX-License-Identifier: Apache-2.0
"""Odoo bridge — partners: idempotent anchor on `Organization.erp_ref`
(contract SOMA-INT-ODOO-001).

Split from `test_odoo_bridge.py` by test class (REQ-QUAL-04); the real-wire
XML-RPC stand-in and row builders live in `_shared_odoo`.
"""
from __future__ import annotations

from typing import Any

import pytest
from _shared_odoo import RUC, FakeOdooServer, _odoo_secrets, _partner_routes, _partner_row

from apps.directory.models import Organization
from apps.odoo_bridge.client import OdooClient, OdooScopeError
from apps.odoo_bridge.partners import ensure_partner, fetch_partner

# --- partners: idempotent anchor on Organization.erp_ref --------------------


@pytest.mark.django_db
class TestPartners:
    def _org(self, tenant, **fields: Any) -> Organization:
        return Organization.objects.create(
            tenant=tenant,
            name="CADENA PEÑA",
            kind="farm",
            ruc=RUC,
            legal_name="CADENA PEÑA ADRIAN RAFAEL",
            **fields,
        )

    def test_ensure_partner_creates_and_writes_erp_ref(self, tenant, settings):
        org = self._org(tenant)
        routes = _partner_routes()
        with FakeOdooServer(routes) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            out = ensure_partner(OdooClient(), org)
        org.refresh_from_db()
        assert org.erp_ref == "42"
        assert out["status"] == "ok"
        assert out["created"] is True
        assert out["partner"]["id"] == 42
        assert out["partner"]["vat"] == RUC
        assert out["erp_ref"] == "42"
        create = next(c for c in server.calls if c[4] == "create")
        vals = create[5][0]
        assert vals["name"] == "CADENA PEÑA ADRIAN RAFAEL"  # legal_name wins
        assert vals["vat"] == RUC
        assert vals["company_type"] == "company"
        assert vals["l10n_ec_identifier_type"] == "ruc"
        assert create[0] == "testdb"  # db-scoped

    def test_ensure_partner_is_idempotent_by_vat(self, tenant, settings):
        org = self._org(tenant)
        with FakeOdooServer(_partner_routes(existing=True)) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            out = ensure_partner(OdooClient(), org)
        org.refresh_from_db()
        assert org.erp_ref == "42"
        assert out["already_exists"] is True
        assert out["partner"]["id"] == 42
        assert ("res.partner", "create") not in server.models_called()

    def test_ensure_partner_never_reanchors_to_a_different_partner(self, tenant, settings):
        org = self._org(tenant, erp_ref="77")
        with FakeOdooServer(_partner_routes(existing=True)) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(OdooScopeError):
                ensure_partner(OdooClient(), org)
        org.refresh_from_db()
        assert org.erp_ref == "77"
        assert ("res.partner", "create") not in server.models_called()

    def test_ensure_partner_refuses_second_anchor_when_vat_missing(self, tenant, settings):
        org = self._org(tenant, erp_ref="77")
        with FakeOdooServer(_partner_routes(existing=False)) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(OdooScopeError):
                ensure_partner(OdooClient(), org)
        org.refresh_from_db()
        assert org.erp_ref == "77"
        assert ("res.partner", "create") not in server.models_called()

    def test_ensure_partner_requires_a_valid_ruc(self, tenant, settings):
        org = Organization.objects.create(tenant=tenant, name="No RUC", kind="farm")
        with FakeOdooServer({}) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(ValueError):
                ensure_partner(OdooClient(), org)
        assert server.calls == []

    def test_fetch_partner_reads_by_vat(self, settings):
        with FakeOdooServer({("res.partner", "search_read"): [_partner_row()]}) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            partner = fetch_partner(OdooClient(), RUC)
            missing = fetch_partner(OdooClient(), "1710034065")
        assert partner is not None and partner["id"] == 42
        assert partner["company_type"] == "company"
        assert missing is None
        assert server.models_called()[0] == ("res.partner", "search_read")
