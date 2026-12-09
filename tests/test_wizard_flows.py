# SPDX-License-Identifier: Apache-2.0
"""SYS ADMIN tenant wizard + credential-delivery seam (WS-PROD) — flow tests.

The wizard flow (docs/32 SCR-SFT-16 §4 + docs/31 §1.6 "wizard order", DEC-6):
RUC + company data (live SRI lookup) → industry → vertical details (multi-crop,
cannabis license types, THC thresholds) → modules + FEATURES → users → save
(provisioning runs). Everything is editable after creation: the wizard reopens
with the current values and re-provisions idempotently.

Since the SFT-38 cutover the wizard is the Inertia console page (CoreWizard):
state lives client-side and the server surface is ``GET /core/wizard`` (page
props; ``?org=<id>`` reopens with the CURRENT values), ``POST
/core/wizard/lookup`` and ``POST /core/wizard/save``. The legacy
server-rendered form view stays untouched as an UNTESTED fallback (noted
honestly — routing tests at dead surfaces would only prove they are dead).
These tests drive the SAME flows through the real surface and assert the same
outcomes at the DB/JSON level where the form-era HTML assertions used to be.

No-dead-end rule (repo law, tests/test_form_detour.py patterns): typed values
survive every navigation and every lookup detour — the wizard never eats input.
Step-order navigation itself is client-side (soma-console test suite); the
server contract asserted here is that state round-trips through the endpoints
untouched and provisions exactly what was typed.

Real-data honesty (SFT-32 §7.3): when SRI/Odoo is unreachable the wizard says
so and stores NOTHING invented; when SMTP is not configured the invite is
printed to the console (documented fallback, OI-1) and the report says exactly
that; a configured-but-failing SMTP fails closed (never fakes success).

Assertions are DB rows, JSON contract values and domain diagnostics only — no
UI catalog strings (REQ-I18N-01: the catalogs are es-LA by default, so UI text
assertions belong to the console tests, not here).
"""
from __future__ import annotations

import json
from decimal import Decimal

import pytest
from django.test import Client

from apps.agri.models import TenantCrop
from apps.core.features import FeatureDisabled, exposed_screens, require_feature, set_feature
from apps.core.mailer import MailDeliveryError, load_mail_config, send_message
from apps.core.models import AuditLog, TenantFeature
from apps.core.provisioning import CompanyProvisionSpec, OwnerSpec, provision_company
from apps.directory.models import License, Organization
from apps.directory.sri import SriUnavailable

PASSWORD = "SomaFarm!2026"
WIZARD_URL = "/core/wizard"  # DEC-L29: the wizard lives in SomaNetworkCore

# DEC-L22 real-tenant fixture (docs/34 gap 9).
CANNACHAIN_RUC = "1793125212001"
CANNACHAIN_NAME = "CANNACHAIN S.A.S."


def _login(client: Client, username: str) -> None:
    r = client.post("/farm/login", {"username": username, "password": PASSWORD})
    assert r.status_code == 302


@pytest.fixture()
def sysadmin(db):
    from django.contrib.auth.hashers import make_password

    from apps.identity.models import SomaUser

    return SomaUser.objects.create(
        username="somaadmin",
        is_superuser=True,
        password=make_password(PASSWORD),
    )


@pytest.fixture()
def client_logged(sysadmin):
    client = Client()
    _login(client, "somaadmin")
    return client


@pytest.fixture()
def sri_down(monkeypatch):
    """The SRI cannot answer — the deterministic honest-degradation seam.

    Same pattern as tests/test_inertia.py: the live consult is replaced at the
    domain boundary (apps.farm.wizard.lookup_taxpayer), so the flows stay
    offline-deterministic and the degradation contract is what gets asserted."""

    def _raise(_vat, secrets=None):
        raise SriUnavailable("test: SRI cannot answer")

    monkeypatch.setattr("apps.farm.wizard.lookup_taxpayer", _raise)


def _state_payload(**extra) -> dict:
    """A fully typed wizard state (the client store shape) for lookup/save.

    Field names and shapes are the ``apps.farm.wizard.empty_state`` contract —
    exactly what the console's Pinia store posts (wizard_ui._state_from_payload
    normalizes the boundary). Typed values are REAL data: the mod-11-valid RUC
    and a license row from the AM 003-2025 catalog (lic_3)."""
    state = {
        "ruc": CANNACHAIN_RUC,
        "legal_name": CANNACHAIN_NAME,
        "erp_ref": "4421",
        "industry": "agriculture",
        "secondary_verticals": ["restaurant"],
        "crops": ["cannabis", "cacao"],
        "segments": ["hemp"],
        "licenses": {
            "lic_3": {
                "number": "MAG-AGRO-2026-0031",
                "issuer": "MAG",
                "issued_on": "2026-01-01",
                "expires_on": "2027-01-01",
            }
        },
        "thc": {"hemp": "0.3"},
        "features": {"pos": True, "cannabis": True},
        "owner_username": "cannachain_owner",
        "owner_email": "ops@cannachain.ec",
        "org_id": "",
    }
    state.update(extra)
    return state


def _post_json(client: Client, url: str, payload: dict):
    """POST one JSON body to a wizard handler (the console's src/api.ts)."""
    return client.post(url, data=json.dumps(payload), content_type="application/json")


def _page(client: Client, url: str) -> dict:
    """The Inertia page object of an X-Inertia visit (props drive the screen)."""
    response = client.get(url, HTTP_X_INERTIA="true")
    assert response.status_code == 200
    assert response["Content-Type"].startswith("application/json")
    return json.loads(response.content)


@pytest.mark.django_db
class TestWizardLocation:
    def test_legacy_url_redirects_to_the_kernel_console(self, client_logged):
        """DEC-L29: /farm/sysadmin/wizard is a permanent redirect to /core/wizard."""
        res = client_logged.get("/farm/sysadmin/wizard", follow=False)
        assert res.status_code == 301
        assert res["Location"] == "/core/wizard"

    def test_wizard_needs_platform_company_create(self, db, tenant):
        """R-3: a tenant admin cannot run the platform wizard."""
        from django.contrib.auth.hashers import make_password

        from apps.identity.models import SomaUser

        SomaUser.objects.create(
            username="wiz-tenant-admin",
            tenant=tenant,
            role=SomaUser.ROLE_TENANT_ADMIN,
            password=make_password(PASSWORD),
        )
        client = Client()
        _login(client, "wiz-tenant-admin")
        assert client.get(WIZARD_URL).status_code == 403


class TestWizardRoundTrip:
    """No-dead-end form rule: typed values survive navigation and detours."""

    def test_typed_values_survive_step_navigation(self, client_logged, sri_down):
        # Step order (company → verticals → back) lives in the client store;
        # the server contract is that every typed value round-trips through the
        # endpoints untouched — the detour (lookup) never eats input.
        state = _state_payload()
        r = _post_json(client_logged, "/core/wizard/lookup", {"state": state})
        assert r.status_code == 200
        echo = json.loads(r.content)["state"]
        assert echo["ruc"] == CANNACHAIN_RUC
        assert echo["legal_name"] == CANNACHAIN_NAME
        assert echo["erp_ref"] == "4421"
        assert echo["crops"] == ["cannabis", "cacao"]
        assert echo["segments"] == ["hemp"]
        assert echo["licenses"]["lic_3"]["number"] == "MAG-AGRO-2026-0031"
        assert echo["thc"]["hemp"] == "0.3"
        assert echo["features"]["pos"] is True

    def test_ruc_lookup_detour_preserves_input_and_never_invents_data(
        self, client_logged, sri_down
    ):
        # Deterministic degradation: the SRI cannot answer (sri_down), so the
        # lookup must say so and invent NOTHING (SFT-32 §7.3).
        r = _post_json(client_logged, "/core/wizard/lookup", {"state": _state_payload()})
        assert r.status_code == 200
        payload = json.loads(r.content)
        assert payload["status"] == "unavailable"
        assert "SRI lookup unavailable" in payload["detail"]
        # Typed values preserved through the lookup detour.
        assert payload["state"]["ruc"] == CANNACHAIN_RUC
        assert payload["state"]["legal_name"] == CANNACHAIN_NAME
        assert payload["state"]["erp_ref"] == "4421"
        # NOTHING invented: no facts, no verified values, nothing stored.
        assert payload["facts"] == []
        assert payload["state"]["sri_status"] == ""
        assert payload["state"]["taxpayer_type"] == ""

    def test_wizard_reopens_with_current_values_after_save(self, client_logged, sri_down):
        r = _post_json(client_logged, "/core/wizard/save", {"state": _state_payload()})
        assert json.loads(r.content)["ok"] is True
        org = Organization.objects.get(ruc=CANNACHAIN_RUC)

        # Reopen via ?org= — the page props carry the CURRENT values.
        state = _page(client_logged, f"{WIZARD_URL}?org={org.id}")["props"]["state"]
        assert state["ruc"] == CANNACHAIN_RUC
        assert state["legal_name"] == CANNACHAIN_NAME
        assert state["erp_ref"] == "4421"
        assert state["org_id"] == org.id
        assert state["industry"] == "agriculture"
        assert state["crops"] == ["cacao", "cannabis"]  # state_from_org sorts
        assert state["segments"] == ["hemp"]
        assert state["licenses"]["lic_3"] == {
            "number": "MAG-AGRO-2026-0031",
            "issuer": "MAG",
            "issued_on": "2026-01-01",
            "expires_on": "2027-01-01",
        }
        # Numeric compare: the limit is a DecimalField(places=3) — the string
        # round-trips as "0.300", the VALUE is what must survive.
        assert Decimal(state["thc"]["hemp"]) == Decimal("0.3")
        assert state["owner_username"] == "cannachain_owner"
        assert state["owner_email"] == "ops@cannachain.ec"
        assert state["features"]["pos"] is True


@pytest.mark.django_db
class TestWizardProvisioning:
    def test_save_provisions_company_and_reports_delivery_honestly(
        self, client_logged, sri_down, monkeypatch
    ):
        for key in ("HOST", "PORT", "USER", "PASSWORD", "FROM"):
            monkeypatch.delenv(f"SOMA_SMTP_{key}", raising=False)  # console fallback (OI-1)
        r = _post_json(client_logged, "/core/wizard/save", {"state": _state_payload()})
        assert r.status_code == 200
        payload = json.loads(r.content)
        assert payload["ok"] is True, payload
        report = payload["report"]
        assert report["created"] is True
        assert report["legalName"] == CANNACHAIN_NAME
        assert report["ruc"] == CANNACHAIN_RUC

        org = Organization.objects.get(ruc=CANNACHAIN_RUC)
        assert org.tenant_id
        crops = {c.crop_key for c in TenantCrop.objects.filter(tenant=org.tenant)}
        assert crops == {"cannabis", "cacao"}
        assert License.objects.filter(tenant=org.tenant, number="MAG-AGRO-2026-0031").exists()
        from apps.identity.models import SomaUser

        assert SomaUser.objects.filter(username="cannachain_owner", tenant=org.tenant).exists()
        # Module assignments: the FEATURES step drives the tenant's exposure.
        features = {
            row.feature: row.enabled for row in TenantFeature.objects.filter(tenant=org.tenant)
        }
        assert features.get("pos") is True
        assert features.get("cannabis") is True
        # The report says exactly how the credentials were delivered.
        assert report["invite"]["mode"] == "console"
        assert "SMTP" in report["invite"]["detail"]

    def test_cannabis_without_licenses_is_flagged_without_losing_input(
        self, client_logged, sri_down
    ):
        state = _state_payload(licenses={})
        r = _post_json(client_logged, "/core/wizard/save", {"state": state})
        assert r.status_code == 200
        payload = json.loads(r.content)
        # Rejected/clearly flagged — and nothing is provisioned.
        assert payload["ok"] is False
        assert "AM 003-2025" in payload["errors"][0]["message"]
        assert not Organization.objects.filter(ruc=CANNACHAIN_RUC).exists()
        assert not License.objects.filter(number="MAG-AGRO-2026-0031").exists()
        # NO dead end: the same typed values provision once the license is in.
        state["licenses"] = {
            "lic_3": {
                "number": "MAG-AGRO-2026-0031",
                "issuer": "MAG",
                "issued_on": "2026-01-01",
                "expires_on": "2027-01-01",
            }
        }
        r = _post_json(client_logged, "/core/wizard/save", {"state": state})
        assert json.loads(r.content)["ok"] is True
        assert License.objects.filter(number="MAG-AGRO-2026-0031").exists()

    def test_edit_reprovisions_idempotently(self, client_logged, sri_down):
        r = _post_json(client_logged, "/core/wizard/save", {"state": _state_payload()})
        assert json.loads(r.content)["ok"] is True
        org = Organization.objects.get(ruc=CANNACHAIN_RUC)

        # Remove cacao through the wizard (re-provisioning with org_id), twice.
        edit = _state_payload(org_id=org.id, crops=["cannabis"])
        for _ in range(2):
            r = _post_json(client_logged, "/core/wizard/save", {"state": edit})
            assert json.loads(r.content)["ok"] is True
        rows = TenantCrop.objects.filter(tenant=org.tenant, crop_key="cacao")
        removed = rows.first()
        assert rows.count() == 1 and removed is not None and removed.is_active is False
        assert Organization.objects.filter(ruc=CANNACHAIN_RUC).count() == 1


@pytest.mark.django_db
class TestFeatureExposure:
    def test_feature_toggles_change_screen_exposure(self, db):
        from apps.core.models import Tenant

        tenant = Tenant.objects.create(name="Exposure", slug="exposure")
        # Agriculture defaults: POS ON (farm-gate sellers), everything else OFF.
        set_feature(tenant, "pos", True, actor="user:sysadmin")
        exposure = exposed_screens(tenant)
        assert exposure["SCR-SFT-15"].visible is False  # cannabis screens hidden
        assert exposure["SOMAPOS"].visible is True  # SomaPos follows feature.pos (§4)
        assert "harvest -> sellable lot" in exposure["SCR-SFT-12"].sections
        assert "cannabis overlay card" not in exposure["SCR-SFT-12"].sections

        set_feature(tenant, "cannabis", True, actor="user:sysadmin")
        set_feature(tenant, "pos", False, actor="user:sysadmin")
        exposure = exposed_screens(tenant)
        assert exposure["SCR-SFT-15"].visible is True
        assert exposure["SOMAPOS"].visible is False  # pos off ⇒ SomaPos hidden (§4)
        assert "cannabis overlay card" in exposure["SCR-SFT-12"].sections
        assert "harvest -> sellable lot" not in exposure["SCR-SFT-12"].sections

    def test_require_feature_blocks_at_the_command_layer(self, db):
        from apps.core.models import Tenant

        tenant = Tenant.objects.create(name="Gated", slug="gated")
        with pytest.raises(FeatureDisabled):
            require_feature(tenant, "market", actor="user:qa")
        set_feature(tenant, "market", True, actor="user:sysadmin")
        require_feature(tenant, "market", actor="user:qa")
        assert AuditLog.objects.filter(tenant=tenant, action="feature.refused").exists()


@pytest.mark.django_db
class TestInviteDelivery:
    def test_smtp_unconfigured_falls_back_to_console_invite(self, db, monkeypatch, capsys):
        for key in ("HOST", "PORT", "USER", "PASSWORD", "FROM"):
            monkeypatch.delenv(f"SOMA_SMTP_{key}", raising=False)
        assert load_mail_config() is None

        result = provision_company(
            CompanyProvisionSpec(
                ruc=CANNACHAIN_RUC,
                legal_name=CANNACHAIN_NAME,
                crops=[],
                licenses=[],
                owner=OwnerSpec("cannachain_owner", email="ops@cannachain.ec"),
                actor="user:sysadmin",
            )
        )
        assert result.invite is not None
        assert result.invite.mode == "console"
        assert "SMTP" in result.invite.detail
        out = capsys.readouterr().out
        assert "cannachain_owner" in out
        assert "console" in out.lower()
        # SEC-SFT-05: the delivered password never lands in the audit trail.
        for row in AuditLog.objects.all():
            assert "password" not in str(row.payload).lower()
        assert result.invite.password not in str([row.payload for row in AuditLog.objects.all()])

    def test_smtp_configured_but_unreachable_fails_closed(self, db, monkeypatch):
        monkeypatch.setenv("SOMA_SMTP_HOST", "127.0.0.1")
        monkeypatch.setenv("SOMA_SMTP_PORT", "1")  # nothing listens here
        monkeypatch.setenv("SOMA_SMTP_FROM", "invites@soma.lat")
        config = load_mail_config()
        assert config is not None
        with pytest.raises(MailDeliveryError):
            send_message(
                to="ops@cannachain.ec",
                subject="Invite",
                body="body",
                config=config,
            )

        result = provision_company(
            CompanyProvisionSpec(
                ruc=CANNACHAIN_RUC,
                legal_name=CANNACHAIN_NAME,
                crops=[],
                licenses=[],
                owner=OwnerSpec("cannachain_owner", email="ops@cannachain.ec"),
                actor="user:sysadmin",
            )
        )
        assert result.invite is not None
        assert result.invite.mode == "failed"
        assert result.invite.error
