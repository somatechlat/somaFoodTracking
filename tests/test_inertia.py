# SPDX-License-Identifier: Apache-2.0
"""Inertia server behavior for the SomaNetworkCore console (SFT-38 §1, WAVE 3).

Pins the server contract between Django and the soma-console Vue app:

* X-Inertia responses carry the page object (component/props/url/version) as
  JSON with the protocol headers;
* shared props include the acting ``user`` and the active ``locale``;
* asset-version handling: a stale ``X-Inertia-Version`` forces a full reload
  (409 + X-Inertia-Location), a matching one passes;
* non-Inertia requests fall back to the root template
  (somafoodtracking/templates/inertia.html) mounting the Vue app;
* the SYS ADMIN gates are unchanged (hidden, never shown-disabled).

The protocol itself (X-Inertia headers, version checks, PRG 303 conversion) is
served by the official inertia-django adapter — these tests pin OUR wiring.
"""
from __future__ import annotations

import json
import re
from datetime import datetime

import pytest
from django.contrib.auth.hashers import check_password
from django.core.exceptions import ImproperlyConfigured
from django.templatetags.static import static
from django.test import Client, override_settings

from apps.core.models import TenantModule
from apps.directory.models import Organization
from apps.directory.sri import SriUnavailable, TaxpayerInfo
from apps.identity.models import SomaUser

PAGE_JSON_RE = re.compile(
    r'<script data-page="app" type="application/json">(.*?)</script>', re.DOTALL
)


def _login_session(client: Client, user: SomaUser) -> None:
    """Act as `user` through the console session key (apps.portal.console)."""
    session = client.session
    session["farm_user_id"] = user.id
    session.save()


@pytest.fixture()
def sysadmin(db):
    return SomaUser.objects.create(username="inertia_sysadmin", is_superuser=True, is_active=True)


@pytest.fixture()
def logged_in(client, sysadmin):
    _login_session(client, sysadmin)
    return client


def _page(response) -> dict:
    """The Inertia page object from an X-Inertia JSON response."""
    assert response["X-Inertia"] == "true"
    assert response["Content-Type"].startswith("application/json")
    return json.loads(response.content)


def _page_from_html(response) -> dict:
    """The Inertia page object embedded in the root template."""
    match = PAGE_JSON_RE.search(response.content.decode())
    assert match, "root template must embed the page object"
    return json.loads(match.group(1))


# --- X-Inertia response shape -------------------------------------------------


@pytest.mark.django_db
class TestInertiaResponseShape:
    def test_x_inertia_visit_returns_page_json(self, logged_in):
        response = logged_in.get("/core/console", HTTP_X_INERTIA="true")
        assert response.status_code == 200
        page = _page(response)
        assert page["component"] == "CoreOverview"
        assert page["url"] == "/core/console"
        assert "X-Inertia" in response.get("Vary", "")

    def test_page_version_matches_settings(self, logged_in):
        from django.conf import settings

        page = _page(logged_in.get("/core/console", HTTP_X_INERTIA="true"))
        assert page["version"] == settings.INERTIA_VERSION

    def test_companies_page_lists_companies_from_queryset(self, logged_in, tenant):
        Organization.objects.create(
            tenant=tenant, name="Soma Farm", kind=Organization.KIND_FARM, ruc="1793125212001"
        )
        TenantModule.objects.create(tenant=tenant, module_key="food_tracking")
        SomaUser.objects.create(username="inertia_admin", tenant=tenant)

        page = _page(logged_in.get("/core/console/companies", HTTP_X_INERTIA="true"))
        assert page["component"] == "CoreCompanies"
        (company,) = page["props"]["companies"]
        created_at = company.pop("createdAt")
        assert company == {
            "id": tenant.id,
            "name": "Soma Farms",
            "slug": "soma-farms",
            "ruc": "1793125212001",
            "organizations": 1,
            "modules": ["food_tracking"],
            "users": 1,
            "active": True,
        }
        datetime.fromisoformat(created_at)  # real ISO timestamp from the QuerySet
        assert page["props"]["totals"] == {
            "companies": 1,
            "active": 1,
            "organizations": 1,
            "users": 1,
            "moduleAssignments": 1,
        }

    def test_overview_cards_count_real_data(self, logged_in, tenant):
        Organization.objects.create(tenant=tenant, name="Soma Farm", kind=Organization.KIND_FARM)
        TenantModule.objects.create(tenant=tenant, module_key="food_tracking")
        TenantModule.objects.create(
            tenant=tenant, module_key="logistics", status=TenantModule.STATUS_SUSPENDED
        )
        SomaUser.objects.create(username="inertia_admin", tenant=tenant)

        page = _page(logged_in.get("/core/console", HTTP_X_INERTIA="true"))
        props = page["props"]
        assert props["companies"] == {"total": 1, "active": 1}
        assert props["moduleAssignments"] == {"active": 1, "suspended": 1}
        usage = {row["key"]: row["count"] for row in props["moduleUsage"]}
        assert usage["food_tracking"] == 1
        assert usage["logistics"] == 0  # suspended is not an active assignment
        # Fully provisioned company: not pending.
        assert props["pendingProvisioning"] == {"count": 0, "companies": []}

    def test_pending_provisioning_reports_missing_essentials(self, logged_in, tenant):
        page = _page(logged_in.get("/core/console", HTTP_X_INERTIA="true"))
        assert page["props"]["pendingProvisioning"] == {
            "count": 1,
            "companies": [
                {
                    "id": tenant.id,
                    "name": "Soma Farms",
                    "missing": ["organization", "owner", "modules"],
                }
            ],
        }


# --- shared props (locale + user) --------------------------------------------


@pytest.mark.django_db
class TestSharedProps:
    def test_shared_props_include_locale_and_user(self, logged_in, sysadmin):
        page = _page(logged_in.get("/core/console", HTTP_X_INERTIA="true"))
        assert set(page["sharedProps"]) >= {"locale", "user"}
        # §2.3 owner ruling: Spanish (LatAm) is the DEFAULT language.
        assert page["props"]["locale"] == "es"
        user = page["props"]["user"]
        assert user["username"] == sysadmin.username
        assert user["isSuperuser"] is True
        assert user["tenant"] is None
        assert "password" not in user

    def test_user_preference_drives_locale(self, client, db):
        user = SomaUser.objects.create(
            username="inertia_english", is_superuser=True, is_active=True, language="en"
        )
        _login_session(client, user)
        page = _page(client.get("/core/console", HTTP_X_INERTIA="true"))
        assert page["props"]["locale"] == "en"

    def test_tenant_user_props_carry_tenant(self, client, tenant, db):
        # user_props serializes the tenant for any acting user; the console
        # pages themselves stay SYS ADMIN gated (TestGates pins the 403).
        user = SomaUser.objects.create(
            username="inertia_tenant_admin",
            tenant=tenant,
            role=SomaUser.ROLE_TENANT_ADMIN,
            is_superuser=True,
        )
        _login_session(client, user)
        page = _page(client.get("/core/console", HTTP_X_INERTIA="true"))
        assert page["props"]["user"]["tenant"] == {
            "id": tenant.id,
            "name": tenant.name,
            "slug": tenant.slug,
        }


# --- version / asset checks ---------------------------------------------------


@pytest.mark.django_db
class TestVersionHandling:
    def test_stale_version_forces_full_reload(self, logged_in):
        response = logged_in.get(
            "/core/console",
            HTTP_X_INERTIA="true",
            HTTP_X_INERTIA_VERSION="stale-build",
        )
        assert response.status_code == 409
        assert response["X-Inertia-Location"] == "http://testserver/core/console"

    def test_current_version_passes(self, logged_in):
        from django.conf import settings

        response = logged_in.get(
            "/core/console",
            HTTP_X_INERTIA="true",
            HTTP_X_INERTIA_VERSION=settings.INERTIA_VERSION,
        )
        assert response.status_code == 200


# --- history / redirect handling ----------------------------------------------


@pytest.mark.django_db
class TestRedirectHandling:
    def test_anonymous_inertia_visit_redirects_to_login(self, client, db):
        response = client.get("/core/console", HTTP_X_INERTIA="true")
        assert response.status_code == 302
        assert "/farm/login" in response["Location"]

    def test_non_get_redirect_converted_to_303(self, client, db):
        # PRG contract (adapter middleware): PUT/PATCH/DELETE redirects become
        # 303 so the follow-up request is a GET.
        response = client.put("/core/console", HTTP_X_INERTIA="true")
        assert response.status_code == 303
        assert "/farm/login" in response["Location"]

    def test_anonymous_non_inertia_visit_redirects_to_login(self, client, db):
        response = client.get("/core/console")
        assert response.status_code == 302
        assert "/farm/login" in response["Location"]


# --- non-Inertia fallback renders the root template ----------------------------


@pytest.mark.django_db
class TestRootTemplate:
    def test_full_page_load_renders_root_template(self, logged_in):
        # Root-template rendering runs the sft_vite tag; pin DEBUG=True so the
        # template takes the Vite dev-server branch (pytest forces DEBUG=False
        # and no build manifest exists in the test run).
        with override_settings(DEBUG=True, SOMA_VITE_DEV_URL="http://localhost:5173"):
            response = logged_in.get("/core/console")
        assert response.status_code == 200
        assert response["Content-Type"].startswith("text/html")
        html = response.content.decode()
        assert '<div id="app"></div>' in html
        assert 'data-page="app"' in html
        # Development: the root template loads the entry from the Vite dev server.
        assert '<script type="module" src="http://localhost:5173/src/main.ts">' in html
        page = _page_from_html(response)
        assert page["component"] == "CoreOverview"
        assert page["props"]["user"]["username"] == "inertia_sysadmin"

    def test_root_template_lang_follows_locale(self, client, db):
        user = SomaUser.objects.create(
            username="inertia_es", is_superuser=True, is_active=True, language="es"
        )
        _login_session(client, user)
        with override_settings(DEBUG=True):
            html = client.get("/core/console").content.decode()
        assert '<html lang="es">' in html

    def test_vite_tag_uses_build_manifest_when_not_debug(self, logged_in, tmp_path):
        manifest = tmp_path / "manifest.json"
        manifest.write_text(
            json.dumps(
                {
                    "src/main.ts": {
                        "file": "assets/main-abc123.js",
                        "css": ["assets/main-abc123.css"],
                        "isEntry": True,
                    }
                }
            )
        )
        with override_settings(DEBUG=False, SOMA_VITE_MANIFEST=str(manifest)):
            html = logged_in.get("/core/console").content.decode()
        assert f'src="{static("soma-console/assets/main-abc123.js")}"' in html
        assert f'href="{static("soma-console/assets/main-abc123.css")}"' in html

    def test_vite_tag_fails_closed_without_build(self, logged_in, tmp_path):
        with (
            override_settings(DEBUG=False, SOMA_VITE_MANIFEST=str(tmp_path / "missing.json")),
            pytest.raises(ImproperlyConfigured, match="build manifest"),
        ):
            logged_in.get("/core/console")


# --- gates: hidden, never shown-disabled ---------------------------------------


@pytest.mark.django_db
class TestGates:
    def test_tenant_user_is_denied(self, client, tenant, db):
        user = SomaUser.objects.create(
            username="inertia_denied", tenant=tenant, role=SomaUser.ROLE_TENANT_ADMIN
        )
        _login_session(client, user)
        for url in ("/core/console", "/core/console/companies"):
            assert client.get(url, HTTP_X_INERTIA="true").status_code == 403

    def test_every_page_is_behind_the_gate(self, client, db):
        assert client.get("/core/console/companies", HTTP_X_INERTIA="true").status_code == 302


# --- company provisioning wizard (SFT-38 flagship screen) ----------------------


WIZARD_STATE = {
    "ruc": "1793125212001",  # a REAL mod-11-valid RUC (apps/directory/sri.validate_identification)
    "legal_name": "Soma Farms Test",
    "erp_ref": "ERP-1",
    "industry": "agriculture",
    "secondary_verticals": ["aquaculture_fishing"],
    # Client-claimed VERIFIED fields: the server must never trust these.
    "sri_status": "CLIENT-CLAIMED-STATUS",
    "taxpayer_type": "CLIENT-CLAIMED-TYPE",
    "crops": ["banana"],
    "segments": [],
    "licenses": {},
    "thc": {},
    "features": {"pos": True},
    "owner_username": "owner_wiz",
    "owner_email": "owner@example.com",
    "org_id": "",
}


@pytest.fixture()
def sri_down(monkeypatch):
    """The SRI cannot answer — the honest-degradation path."""

    def _raise(_vat, secrets=None):
        raise SriUnavailable("test: SRI cannot answer")

    monkeypatch.setattr("apps.farm.wizard.lookup_taxpayer", _raise)


@pytest.fixture()
def sri_live(monkeypatch):
    """The SRI answers — the live-verified path."""

    def _lookup(_vat, secrets=None):
        return TaxpayerInfo(
            vat="1793125212001",
            id_type="ruc",
            legal_name="Soma Farms S.A.",
            estado="ACTIVO",
            tipo_contribuyente="SOCIEDAD",
            regimen="RIMPE",
            actividad_economica="AGRICULTURA",
            obligado_contabilidad=True,
            direccion="Quito",
        )

    monkeypatch.setattr("apps.farm.wizard.lookup_taxpayer", _lookup)


@pytest.mark.django_db
class TestCompanyWizard:
    def test_wizard_page_props(self, logged_in):
        page = _page(logged_in.get("/core/wizard", HTTP_X_INERTIA="true"))
        assert page["component"] == "CoreWizard"
        props = page["props"]
        assert props["state"]["ruc"] == ""  # blank start
        options = props["options"]
        assert [row["key"] for row in options["crops"]] == ["banana", "coffee", "cacao", "cannabis"]
        assert [row["key"] for row in options["segments"]] == ["hemp", "medicinal", "adult_use"]
        assert len(options["licenses"]) == 7  # AM 003-2025: the EXACT seven types
        assert options["features"] == ["pos", "logistics", "labs", "cannabis", "market"]
        assert {row["code"] for row in options["licenses"]} == {f"lic_{n}" for n in range(1, 8)}

    def test_wizard_reopens_current_values(self, logged_in, tenant):
        org = Organization.objects.create(
            tenant=tenant, name="Soma Farms", legal_name="Soma Farms S.A.", ruc="1793125212001"
        )
        page = _page(logged_in.get(f"/core/wizard?org={org.id}", HTTP_X_INERTIA="true"))
        state = page["props"]["state"]
        assert state["ruc"] == "1793125212001"
        assert state["legal_name"] == "Soma Farms S.A."
        assert state["org_id"] == org.id

    def test_lookup_invalid_ruc(self, logged_in):
        response = logged_in.post(
            "/core/wizard/lookup",
            data=json.dumps({"state": {**WIZARD_STATE, "ruc": "123"}}),
            content_type="application/json",
        )
        payload = json.loads(response.content)
        assert payload["status"] == "invalid"
        assert payload["facts"] == []

    def test_lookup_unavailable_invents_nothing(self, logged_in, sri_down):
        response = logged_in.post(
            "/core/wizard/lookup",
            data=json.dumps({"state": WIZARD_STATE}),
            content_type="application/json",
        )
        payload = json.loads(response.content)
        assert payload["status"] == "unavailable"
        assert payload["facts"] == []
        # Nothing invented and nothing stored: typed values stay as typed and
        # the verified fields stay empty (SFT-32 §7.3).
        assert payload["state"]["ruc"] == "1793125212001"
        assert payload["state"]["sri_status"] == ""
        assert payload["state"]["taxpayer_type"] == ""

    def test_lookup_ok_records_verified_facts(self, logged_in, sri_live):
        response = logged_in.post(
            "/core/wizard/lookup",
            data=json.dumps({"state": WIZARD_STATE}),
            content_type="application/json",
        )
        payload = json.loads(response.content)
        assert payload["status"] == "ok"
        assert [fact["key"] for fact in payload["facts"]] == [
            "legalName",
            "taxpayerStatus",
            "taxpayerType",
            "economicActivity",
            "address",
        ]
        assert payload["state"]["sri_status"] == "ACTIVO"
        assert payload["state"]["taxpayer_type"] == "SOCIEDAD"

    def test_save_provisions_through_the_domain(self, logged_in, sri_down):
        response = logged_in.post(
            "/core/wizard/save",
            data=json.dumps({"state": WIZARD_STATE}),
            content_type="application/json",
        )
        payload = json.loads(response.content)
        assert payload["ok"] is True, payload
        assert payload["report"]["created"] is True
        assert payload["report"]["ruc"] == "1793125212001"
        org = Organization.objects.get(ruc="1793125212001")
        # The client-claimed verified fields are NEVER stored (wizard_ui._verify_sri).
        assert org.sri_status == ""
        assert org.taxpayer_type == ""
        assert SomaUser.objects.filter(username="owner_wiz").exists()

    def test_save_never_fakes_success(self, logged_in, sri_down):
        # Cannabis without an AM 003-2025 license: the domain refuses — the
        # error is reported, nothing is provisioned.
        state = {**WIZARD_STATE, "crops": ["cannabis"], "segments": ["hemp"], "licenses": {}}
        response = logged_in.post(
            "/core/wizard/save",
            data=json.dumps({"state": state}),
            content_type="application/json",
        )
        payload = json.loads(response.content)
        assert payload["ok"] is False
        assert "AM 003-2025" in payload["errors"][0]["message"]
        assert not Organization.objects.filter(ruc="1793125212001").exists()

    def test_save_ignores_client_claimed_sri_status(self, logged_in, sri_live):
        response = logged_in.post(
            "/core/wizard/save",
            data=json.dumps({"state": WIZARD_STATE}),
            content_type="application/json",
        )
        assert json.loads(response.content)["ok"] is True
        # Verified fields come from the LIVE lookup only, never from the client.
        org = Organization.objects.get(ruc="1793125212001")
        assert org.sri_status == "ACTIVO"
        assert org.taxpayer_type == "SOCIEDAD"

    def test_wizard_requires_sysadmin(self, client, tenant, sri_down):
        user = SomaUser.objects.create(
            username="inertia_wiz_denied", tenant=tenant, role=SomaUser.ROLE_TENANT_ADMIN
        )
        _login_session(client, user)
        assert client.get("/core/wizard", HTTP_X_INERTIA="true").status_code == 403
        for url in ("/core/wizard/lookup", "/core/wizard/save"):
            response = client.post(
                url, data=json.dumps({"state": WIZARD_STATE}), content_type="application/json"
            )
            assert response.status_code == 403
        client.logout()
        assert client.get("/core/wizard", HTTP_X_INERTIA="true").status_code == 302


# --- settings area (REQ-UI-05) ------------------------------------------------


@pytest.fixture()
def settings_user(client, tenant):
    """A SYS ADMIN with a real local password + tenant (the settings subject)."""
    user = SomaUser.objects.create(
        username="inertia_settings_user",
        tenant=tenant,
        is_superuser=True,
        display_name="Ada Admin",
        email="ada@example.com",
    )
    user.set_password_checked("SomaFarm!2025")  # G-SEC-07 policy path
    user.save()
    _login_session(client, user)
    return user


@pytest.mark.django_db
class TestSettings:
    def test_settings_page_props(self, client, settings_user, tenant):
        Organization.objects.create(
            tenant=tenant, name="Soma Farms HQ", legal_name="Soma Farms S.A.", ruc="1793125212001"
        )
        page = _page(client.get("/core/console/settings", HTTP_X_INERTIA="true"))
        assert page["component"] == "Settings"
        props = page["props"]
        assert props["profile"] == {
            "username": "inertia_settings_user",
            "displayName": "Ada Admin",
            "email": "ada@example.com",
            "role": SomaUser.ROLE_FIELD,
            "isSuperuser": True,
        }
        assert props["tenant"] == {
            "id": tenant.id,
            "name": tenant.name,
            "slug": tenant.slug,
            "active": True,
        }
        assert [(org["name"], org["ruc"]) for org in props["organizations"]] == [
            ("Soma Farms HQ", "1793125212001")
        ]

    def test_profile_save_persists_and_never_touches_identity(self, client, settings_user):
        response = client.post(
            "/core/console/settings/profile",
            data=json.dumps({"displayName": "Ada Lovelace", "email": "lovelace@example.com"}),
            content_type="application/json",
        )
        payload = json.loads(response.content)
        assert payload["ok"] is True
        assert payload["profile"]["displayName"] == "Ada Lovelace"
        settings_user.refresh_from_db()
        assert settings_user.display_name == "Ada Lovelace"
        assert settings_user.email == "lovelace@example.com"
        # Identity/RBAC facts never change through settings.
        assert settings_user.username == "inertia_settings_user"
        assert settings_user.role == SomaUser.ROLE_FIELD

    def test_profile_rejects_invalid_email(self, client, settings_user):
        response = client.post(
            "/core/console/settings/profile",
            data=json.dumps({"displayName": "Ada", "email": "not-an-email"}),
            content_type="application/json",
        )
        payload = json.loads(response.content)
        assert payload["ok"] is False
        assert payload["errors"] == [{"key": "settings.profile.errors.emailInvalid"}]
        settings_user.refresh_from_db()
        assert settings_user.email == "ada@example.com"  # nothing written

    def test_profile_rejects_bad_payload(self, client, settings_user):
        response = client.post(
            "/core/console/settings/profile",
            data=json.dumps({"displayName": 5, "email": "a@b.com"}),
            content_type="application/json",
        )
        payload = json.loads(response.content)
        assert payload["ok"] is False
        assert payload["errors"] == [{"key": "settings.errors.badRequest"}]
        assert client.get("/core/console/settings/profile").status_code == 405

    def test_password_change_happy_path(self, client, settings_user):
        response = client.post(
            "/core/console/settings/password",
            data=json.dumps({"currentPassword": "SomaFarm!2025", "newPassword": "SomaFarm!2026"}),
            content_type="application/json",
        )
        assert json.loads(response.content) == {"ok": True}
        settings_user.refresh_from_db()
        assert check_password("SomaFarm!2026", settings_user.password)
        assert not check_password("SomaFarm!2025", settings_user.password)

    def test_password_change_requires_the_current_password(self, client, settings_user):
        response = client.post(
            "/core/console/settings/password",
            data=json.dumps({"currentPassword": "wrong", "newPassword": "SomaFarm!2026"}),
            content_type="application/json",
        )
        payload = json.loads(response.content)
        assert payload["ok"] is False
        assert payload["errors"] == [{"key": "settings.password.errors.currentInvalid"}]
        settings_user.refresh_from_db()
        assert check_password("SomaFarm!2025", settings_user.password)  # unchanged

    def test_password_change_enforces_the_policy(self, client, settings_user):
        response = client.post(
            "/core/console/settings/password",
            data=json.dumps({"currentPassword": "SomaFarm!2025", "newPassword": "short"}),
            content_type="application/json",
        )
        payload = json.loads(response.content)
        assert payload["ok"] is False
        error = payload["errors"][0]
        assert error["key"] == "settings.password.errors.policy"
        # G-SEC-07 domain detail renders verbatim as data.
        assert "must be at least 12 characters long" in error["params"]["detail"]
        settings_user.refresh_from_db()
        assert check_password("SomaFarm!2025", settings_user.password)  # weak never stored

    def test_settings_requires_sysadmin(self, client, tenant):
        user = SomaUser.objects.create(
            username="inertia_settings_denied", tenant=tenant, role=SomaUser.ROLE_TENANT_ADMIN
        )
        _login_session(client, user)
        assert client.get("/core/console/settings", HTTP_X_INERTIA="true").status_code == 403
        for url in ("/core/console/settings/profile", "/core/console/settings/password"):
            response = client.post(
                url,
                data=json.dumps(
                    {"displayName": "x", "email": "", "currentPassword": "", "newPassword": ""}
                ),
                content_type="application/json",
            )
            assert response.status_code == 403
