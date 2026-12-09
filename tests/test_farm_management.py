# SPDX-License-Identifier: Apache-2.0
"""Farm management + live SRI RUC lookup (P2 — FARM-1..4, FR-SFT-114/115/116).

* FARM-1 — the Farms screen: create/edit/soft-delete a farm (Organization),
  role-gated and audited.
* FARM-2 — RUC via LIVE SRI lookup (Odoo ``l10n_ec.sri.ruc.service``): local
  mod-10/mod-11 validation first, then the real SRI consult. Failure is
  reported honestly — never fabricated taxpayer data.
* FARM-3 — multi-farm: every user sees only their farms; the tenant's default
  farm is honoured when no ``?org=`` is given.
* FARM-4 — ``seed_cadena_pena``: the real test farm RUC 1713488185001
  (CADENA PEÑA), created from live SRI data when Odoo answers, with a loud
  warning and EMPTY SRI fields when it does not.

The RPC client is tested over a real local XML-RPC server (same pattern as
``test_voyant_connector.py``): real wire, real XML-RPC, canned *protocol*
responses — the client itself is never mocked.
"""
from __future__ import annotations

import threading
from socketserver import ThreadingMixIn
from typing import Any, cast
from xmlrpc.server import SimpleXMLRPCRequestHandler, SimpleXMLRPCServer

import pytest
from django.core.management import call_command
from django.test import Client

from apps.core.models import AuditLog
from apps.directory.models import Organization
from apps.directory.sri import (
    SriLookupError,
    SriUnavailable,
    TaxpayerInfo,
    lookup_taxpayer,
    validate_identification,
)
from apps.farm.models import FarmMembership

PASSWORD = "SomaFarm!2026"

# Real live-verified SRI payload for RUC 1713488185001 (consulted 2026-12-07).
CADENA_PENA_SRI = {
    "ruc": "1713488185001",
    "razon_social": "CADENA PEÑA ADRIAN RAFAEL",
    "nombre_comercial": "",
    "estado": "ACTIVO",
    "tipo_contribuyente": "PERSONA NATURAL",
    "regimen": "GENERAL",
    "actividad_economica": "CULTIVO DE PLANTAS MEDICINALES",
    "obligado_contabilidad": False,
    "contribuyente_especial": "NO",
    "agente_retencion": "NO",
    "regimen_rimpe": "GENERAL",
    "direccion": "",
}


# --- local XML-RPC Odoo stand-in (real wire, canned protocol responses) ----


class _RpcPathHandler(SimpleXMLRPCRequestHandler):
    """Serve login/execute_kw on the real Odoo endpoint paths, not just /RPC2."""

    rpc_paths = ("/", "/RPC2", "/xmlrpc/2/common", "/xmlrpc/2/object")


class _ThreadingXmlRpcServer(ThreadingMixIn, SimpleXMLRPCServer):
    daemon_threads = True


class FakeOdooSriServer:
    """Minimal Odoo XML-RPC endpoint: ``login`` + ``execute_kw`` on the SRI
    service model, exactly as the ERP speaks XML-RPC.

    It stands in for the ERP transport ONLY. What it returns is the real SRI
    payload shape; the client and the mapping under test are fully real."""

    UID = 7

    def __init__(self, payload: dict | None = None, error: str | None = None):
        self.calls: list[tuple] = []
        self.payload = payload
        self.error = error
        self.server = _ThreadingXmlRpcServer(("127.0.0.1", 0), _RpcPathHandler, logRequests=False)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        # typeshed types register_function's target as its internal
        # _DispatchProtocol; plain bound methods are the real dispatch targets.
        self.server.register_function(cast(Any, self.login), "login")
        self.server.register_function(cast(Any, self.execute_kw), "execute_kw")
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def login(self, db, user, password):
        return self.UID

    def execute_kw(self, db, uid, password, model, method, args, kwargs):
        self.calls.append((db, uid, password, model, method, args, kwargs))
        if self.error is not None:
            return {"success": False, "error": self.error}
        return {"success": True, "data": self.payload}

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()
        return False


def _odoo_secrets(url: str) -> dict:
    return {"ODOO": {"URL": url, "DB": "testdb", "USER": "odoobot", "PASSWORD": "x"}}


# --- FARM-2: local identification validation (official formulas) -----------


class TestIdentificationValidation:
    def test_real_ruc_is_valid_natural_person(self):
        v = validate_identification("1713488185001")
        assert v.id_type == "ruc"
        assert v.valid is True
        assert v.errors == ()

    def test_real_cedula_passes_mod10(self):
        v = validate_identification("1710034065")
        assert v.id_type == "cedula"
        assert v.valid is True

    def test_bad_checksum_is_rejected(self):
        # a persona-natural RUC checksums its FIRST 10 digits (the cédula);
        # the last 3 are the establishment code. Corrupt a checksummed digit.
        v = validate_identification("1713488184001")
        assert v.valid is False
        assert v.errors

    def test_establishment_code_is_not_a_check_digit(self):
        # 185001 vs 185002: same taxpayer, two branches — both structurally valid
        assert validate_identification("1713488185002").valid is True

    def test_wrong_length_is_rejected(self):
        assert validate_identification("12345").id_type is None
        assert validate_identification("17134881850011").id_type is None

    def test_empty_is_rejected(self):
        assert validate_identification("").valid is False

    def test_ruc_establishment_000_is_invalid(self):
        # persona natural RUC must not end in 000 (no establishment)
        assert validate_identification("1710034065000").valid is False


# --- FARM-2: the live lookup client ----------------------------------------


@pytest.mark.django_db
class TestSriLookup:
    def test_lookup_maps_real_sri_payload(self, settings):
        with FakeOdooSriServer(payload=dict(CADENA_PENA_SRI)) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            info = lookup_taxpayer("1713488185001")
        assert isinstance(info, TaxpayerInfo)
        assert info.legal_name == "CADENA PEÑA ADRIAN RAFAEL"
        assert info.estado == "ACTIVO"
        assert info.tipo_contribuyente == "PERSONA NATURAL"
        assert info.obligado_contabilidad is False
        assert info.source == "sri:l10n_ec.sri.ruc.service"
        # the consult hit the real Odoo service model with the right method
        _db, _u, _p, model, method, args, _kw = server.calls[0]
        assert (model, method) == ("l10n_ec.sri.ruc.service", "consultar_ruc")
        assert args == ["1713488185001"]

    def test_lookup_rejects_invalid_identification_without_consulting(self, settings):
        with FakeOdooSriServer(payload=dict(CADENA_PENA_SRI)) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(SriLookupError):
                lookup_taxpayer("1713488184001")
        assert server.calls == []

    def test_lookup_failure_is_honest(self, settings):
        with FakeOdooSriServer(error="SRI caído") as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            with pytest.raises(SriUnavailable):
                lookup_taxpayer("1713488185001")

    def test_unreachable_odoo_raises_unavailable(self, settings):
        settings.SECRETS = {**settings.SECRETS, **_odoo_secrets("http://127.0.0.1:9")}
        with pytest.raises(SriUnavailable):
            lookup_taxpayer("1713488185001")

    def test_missing_config_raises_unavailable(self, settings):
        settings.SECRETS = {k: v for k, v in settings.SECRETS.items() if k != "ODOO"}
        with pytest.raises(SriUnavailable):
            lookup_taxpayer("1713488185001")


# --- fixtures ---------------------------------------------------------------


@pytest.fixture()
def world(tenant, db):
    from django.contrib.auth.hashers import make_password

    from apps.identity.models import SomaUser

    owner = SomaUser.objects.create(
        username="farms_owner", tenant=tenant, password=make_password(PASSWORD)
    )
    admin = SomaUser.objects.create(
        username="farms_admin",
        tenant=tenant,
        role=SomaUser.ROLE_TENANT_ADMIN,
        password=make_password(PASSWORD),
    )
    worker = SomaUser.objects.create(
        username="farms_worker", tenant=tenant, password=make_password(PASSWORD)
    )
    org = Organization.objects.create(tenant=tenant, name="Old Farm", kind="farm")
    FarmMembership.objects.create(user=owner, organization=org, role="owner")
    FarmMembership.objects.create(user=worker, organization=org, role="worker")
    return {"tenant": tenant, "owner": owner, "worker": worker, "admin": admin, "org": org}


def _login(client: Client, username: str) -> None:
    r = client.post("/farm/login", {"username": username, "password": PASSWORD})
    assert r.status_code == 302


# --- FARM-1: the farms screen ----------------------------------------------


@pytest.mark.django_db
class TestFarmsScreen:
    def test_create_farm_is_tenant_admin_only_and_audits(self, world):
        """R-2 (DEC-L31): farms are created by the tenant admin; the creator gets
        an owner membership and the write is audited."""
        client = Client()
        _login(client, "farms_admin")
        r = client.post(
            "/farm/farms",
            {"action": "farm_create", "name": "New Farm", "kind": "farm", "description": "d"},
        )
        assert r.status_code == 302
        org = Organization.objects.get(name="New Farm")
        assert org.tenant == world["tenant"]
        m = FarmMembership.objects.get(user=world["admin"], organization=org)
        assert m.role == "owner"
        assert AuditLog.objects.filter(action="farm_create", target=str(org.id)).exists()

    def test_farm_owner_cannot_create_farms(self, world):
        """R-2 negative: a farm owner (not the tenant admin) is refused honestly."""
        client = Client()
        _login(client, "farms_owner")
        r = client.post(
            "/farm/farms",
            {"action": "farm_create", "name": "Nope", "kind": "farm", "description": ""},
        )
        assert r.status_code == 403
        assert not Organization.objects.filter(name="Nope").exists()

    def test_edit_farm_is_role_gated(self, world):
        client = Client()
        _login(client, "farms_worker")
        r = client.post(
            "/farm/farms",
            {
                "action": "farm_update",
                "id": world["org"].id,
                "name": "Hijacked",
                "kind": "farm",
                "description": "",
            },
        )
        assert r.status_code == 403
        world["org"].refresh_from_db()
        assert world["org"].name == "Old Farm"

    def test_edit_farm_updates_and_audits(self, world):
        client = Client()
        _login(client, "farms_owner")
        r = client.post(
            "/farm/farms",
            {
                "action": "farm_update",
                "id": world["org"].id,
                "name": "Renamed Farm",
                "kind": "farm",
                "description": "now with a description",
            },
        )
        assert r.status_code == 302
        world["org"].refresh_from_db()
        assert world["org"].name == "Renamed Farm"
        assert AuditLog.objects.filter(action="farm_update", target=str(world["org"].id)).exists()

    def test_soft_delete_farm_with_reason_and_audit(self, world):
        client = Client()
        _login(client, "farms_owner")
        r = client.post(
            "/farm/farms",
            {
                "action": "farm_delete",
                "id": world["org"].id,
                "reason": "sold the farm",
            },
        )
        assert r.status_code == 302
        world["org"].refresh_from_db()
        assert world["org"].is_active is False
        log = AuditLog.objects.get(action="farm_delete", target=str(world["org"].id))
        assert log.payload["reason"] == "sold the farm"

    def test_user_sees_only_their_farms(self, world, tenant, db):
        from django.contrib.auth.hashers import make_password

        from apps.identity.models import SomaUser

        outsider = SomaUser.objects.create(
            username="farms_outsider", tenant=tenant, password=make_password(PASSWORD)
        )
        other = Organization.objects.create(tenant=tenant, name="Other Farm", kind="farm")
        FarmMembership.objects.create(user=outsider, organization=other, role="owner")
        client = Client()
        _login(client, "farms_owner")
        page = client.get("/farm/farms").content.decode()
        assert "Old Farm" in page
        assert "Other Farm" not in page


# --- FARM-2: RUC card on the farms screen ----------------------------------


@pytest.mark.django_db
class TestRucCard:
    def test_ruc_lookup_returns_live_sri_json(self, world, settings):
        with FakeOdooSriServer(payload=dict(CADENA_PENA_SRI)) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            client = Client()
            _login(client, "farms_owner")
            r = client.post(
                "/farm/farms",
                {"action": "ruc_lookup", "ruc": "1713488185001"},
            )
        assert r.status_code == 200
        body = r.json()
        assert body["taxpayer"]["legal_name"] == "CADENA PEÑA ADRIAN RAFAEL"
        assert body["taxpayer"]["estado"] == "ACTIVO"

    def test_ruc_lookup_rejects_invalid_identification(self, world, settings):
        client = Client()
        _login(client, "farms_owner")
        r = client.post("/farm/farms", {"action": "ruc_lookup", "ruc": "1713488184001"})
        assert r.status_code == 422
        assert r["Content-Type"] == "application/json"

    def test_ruc_lookup_reports_unavailable_honestly(self, world, settings):
        settings.SECRETS = {**settings.SECRETS, **_odoo_secrets("http://127.0.0.1:9")}
        client = Client()
        _login(client, "farms_owner")
        r = client.post("/farm/farms", {"action": "ruc_lookup", "ruc": "1713488185001"})
        assert r.status_code == 502
        body = r.json()
        assert "available" in body.get("detail", "").lower() or body.get("error")

    def test_farm_ruc_stores_live_verified_fields(self, world, settings):
        with FakeOdooSriServer(payload=dict(CADENA_PENA_SRI)) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            client = Client()
            _login(client, "farms_owner")
            r = client.post(
                "/farm/farms",
                {"action": "farm_ruc", "id": world["org"].id, "ruc": "1713488185001"},
            )
        assert r.status_code == 302
        world["org"].refresh_from_db()
        assert world["org"].ruc == "1713488185001"
        assert world["org"].legal_name == "CADENA PEÑA ADRIAN RAFAEL"
        assert world["org"].sri_status == "ACTIVO"
        assert world["org"].sri_checked_at is not None

    def test_farm_ruc_refuses_invalid_identification(self, world, settings):
        client = Client()
        _login(client, "farms_owner")
        r = client.post(
            "/farm/farms",
            {"action": "farm_ruc", "id": world["org"].id, "ruc": "1713488184001"},
        )
        assert r.status_code == 302  # back with an error banner
        world["org"].refresh_from_db()
        assert world["org"].ruc == ""


# --- FARM-3: default farm + multi-farm -------------------------------------


@pytest.mark.django_db
class TestDefaultFarm:
    def test_set_default_farm_and_honour_it(self, world):
        client = Client()
        _login(client, "farms_owner")
        r = client.post("/farm/farms", {"action": "farm_set_default", "id": world["org"].id})
        assert r.status_code == 302
        world["tenant"].refresh_from_db()
        assert world["tenant"].default_organization_id == world["org"].id
        # no ?org= on another console page -> the default farm is scoped in
        page = client.get("/farm/land").content.decode()
        assert "Old Farm" in page

    def test_default_farm_needs_manage_role(self, world):
        client = Client()
        _login(client, "farms_worker")
        r = client.post("/farm/farms", {"action": "farm_set_default", "id": world["org"].id})
        assert r.status_code == 403


# --- FARM-4: CADENA PEÑA default test farm ---------------------------------


@pytest.mark.django_db
class TestSeedCadenaPena:
    def test_seed_uses_live_sri_data_and_sets_default(self, world, settings):
        with FakeOdooSriServer(payload=dict(CADENA_PENA_SRI)) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            call_command("seed_cadena_pena", "--tenant", world["tenant"].slug)
        org = Organization.objects.get(ruc="1713488185001", tenant=world["tenant"])
        assert org.name == "CADENA PEÑA"
        assert org.legal_name == "CADENA PEÑA ADRIAN RAFAEL"
        assert org.sri_status == "ACTIVO"
        world["tenant"].refresh_from_db()
        assert world["tenant"].default_organization_id == org.id

    def test_seed_is_idempotent_and_non_destructive(self, world, settings):
        with FakeOdooSriServer(payload=dict(CADENA_PENA_SRI)) as server:
            settings.SECRETS = {**settings.SECRETS, **_odoo_secrets(server.url)}
            call_command("seed_cadena_pena", "--tenant", world["tenant"].slug)
            call_command("seed_cadena_pena", "--tenant", world["tenant"].slug)
        assert Organization.objects.filter(ruc="1713488185001", tenant=world["tenant"]).count() == 1
        assert Organization.objects.filter(tenant=world["tenant"], name="Old Farm", is_active=True)

    def test_seed_never_fabricates_sri_data(self, world, settings, capsys):
        settings.SECRETS = {**settings.SECRETS, **_odoo_secrets("http://127.0.0.1:9")}
        call_command("seed_cadena_pena", "--tenant", world["tenant"].slug)
        org = Organization.objects.get(ruc="1713488185001", tenant=world["tenant"])
        # the RUC + name are operator facts; SRI fields stay EMPTY, loudly
        assert org.legal_name == ""
        assert org.sri_status == ""
        out = capsys.readouterr().out
        assert "SRI" in out
