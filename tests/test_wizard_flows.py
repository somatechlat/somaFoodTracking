# SPDX-License-Identifier: Apache-2.0
"""SYS ADMIN tenant wizard + credential-delivery seam (WS-PROD) — flow tests.

The wizard (docs/32 SCR-SFT-16 §4 + docs/31 §1.6 "wizard order", DEC-6):
RUC + company data (live SRI/Odoo lookup) → industry → vertical details
(multi-crop, cannabis license types, THC thresholds) → modules + FEATURES →
users → save (provisioning runs). Everything is editable after creation: the
wizard reopens with the current values and re-provisions idempotently.

No-dead-end rule (repo law, tests/test_form_detour.py patterns): typed values
survive every navigation and every lookup detour — the wizard never eats input.

Real-data honesty (SFT-32 §7.3): when SRI/Odoo is unreachable the wizard says
so and stores NOTHING invented; when SMTP is not configured the invite is
printed to the console (documented fallback, OI-1) and the UI says exactly
that; a configured-but-failing SMTP fails closed (never fakes success).
"""
from __future__ import annotations

import pytest
from django.test import Client

from apps.agri.models import TenantCrop
from apps.core.features import FeatureDisabled, exposed_screens, require_feature, set_feature
from apps.core.mailer import MailDeliveryError, load_mail_config, send_message
from apps.core.models import AuditLog
from apps.core.provisioning import CompanyProvisionSpec, OwnerSpec, provision_company
from apps.directory.models import License, Organization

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


def _company_fields(**extra) -> dict:
    fields = {
        "company_submitted": "1",
        "ruc": CANNACHAIN_RUC,
        "legal_name": CANNACHAIN_NAME,
        "erp_ref": "4421",
    }
    fields.update(extra)
    return fields


def _full_payload(**extra) -> dict:
    payload = {
        "save": "1",
        "ruc": CANNACHAIN_RUC,
        "legal_name": CANNACHAIN_NAME,
        "erp_ref": "4421",
        "industry": "agriculture",
        "secondary_verticals": ["restaurant"],
        "crops": ["cannabis", "cacao"],
        "segments": ["hemp"],
        "lic_3_number": "MAG-AGRO-2026-0031",
        "lic_3_issuer": "MAG",
        "lic_3_issued_on": "2026-01-01",
        "lic_3_expires_on": "2027-01-01",
        "thc_hemp": "0.3",
        "feature_pos": "1",
        "feature_cannabis": "1",
        "owner_username": "cannachain_owner",
        "owner_email": "ops@cannachain.ec",
    }
    payload.update(extra)
    return payload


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

    def test_typed_values_survive_step_navigation(self, client_logged):
        # Step 1 typed → jump to verticals.
        r = client_logged.post(WIZARD_URL, _company_fields(goto="verticals"))
        assert r.status_code == 200
        # Verticals typed → jump BACK to the company step.
        r = client_logged.post(
            WIZARD_URL,
            {
                "verticals_submitted": "1",
                "crops": ["cannabis", "cacao"],
                "segments": ["hemp"],
                "lic_3_number": "MAG-AGRO-2026-0031",
                "thc_hemp": "0.3",
                "goto": "company",
            },
        )
        html = r.content.decode()
        assert r.status_code == 200
        assert f'value="{CANNACHAIN_RUC}"' in html
        assert f'value="{CANNACHAIN_NAME}"' in html
        assert 'value="4421"' in html

        # And the verticals step still holds what was typed there.
        r = client_logged.post(WIZARD_URL, {"goto": "verticals"})
        html = r.content.decode()
        assert 'value="cannabis" checked' in html
        assert 'value="cacao" checked' in html
        assert 'value="MAG-AGRO-2026-0031"' in html

    def test_ruc_lookup_detour_preserves_input_and_never_invents_data(
        self, client_logged, settings
    ):
        # Real SRI path, deterministic endpoint (same pattern as
        # tests/test_odoo_bridge.py): nothing listens on 127.0.0.1:9, so the
        # LIVE consult fails and the wizard must degrade honestly.
        # NOTE: assign through the pytest-django `settings` fixture (repo
        # convention) — it restores via override_settings at teardown.
        settings.SECRETS = {
            **settings.SECRETS,
            "ODOO": {
                "URL": "http://127.0.0.1:9",
                "DB": "test",
                "USER": "test",
                "PASSWORD": "test",
            },
        }
        r = client_logged.post(WIZARD_URL, _company_fields(action="lookup_ruc"))
        html = r.content.decode()
        assert r.status_code == 200
        # Typed values preserved through the lookup detour.
        assert f'value="{CANNACHAIN_RUC}"' in html
        assert f'value="{CANNACHAIN_NAME}"' in html
        # Honest degradation: the lookup is unavailable and NOTHING is invented.
        assert "SRI lookup unavailable" in html
        assert "ACTIVO" not in html
        assert "PERSONA JURIDICA" not in html.upper().replace("JURÍDICA", "JURIDICA")

    def test_wizard_reopens_with_current_values_after_save(self, client_logged):
        r = client_logged.post(WIZARD_URL, _full_payload())
        assert r.status_code == 200
        org = Organization.objects.get(ruc=CANNACHAIN_RUC)

        r = client_logged.get(f"{WIZARD_URL}?org={org.id}")
        html = r.content.decode()
        assert r.status_code == 200
        assert f'value="{CANNACHAIN_RUC}"' in html
        assert f'value="{CANNACHAIN_NAME}"' in html
        assert 'value="cannabis" checked' in html
        assert 'value="cacao" checked' in html
        assert 'value="MAG-AGRO-2026-0031"' in html
        assert 'value="MAG"' in html
        assert 'value="agriculture" selected' in html
        assert 'value="cannachain_owner"' in html
        assert 'value="ops@cannachain.ec"' in html
        assert 'value="feature_pos" checked' in html or "POS" in html


@pytest.mark.django_db
class TestWizardProvisioning:
    def test_save_provisions_company_and_reports_delivery_honestly(self, client_logged):
        r = client_logged.post(WIZARD_URL, _full_payload())
        html = r.content.decode()
        assert r.status_code == 200
        assert "CANNACHAIN" in html

        org = Organization.objects.get(ruc=CANNACHAIN_RUC)
        assert org.tenant_id
        crops = {c.crop_key for c in TenantCrop.objects.filter(tenant=org.tenant)}
        assert crops == {"cannabis", "cacao"}
        assert License.objects.filter(tenant=org.tenant, number="MAG-AGRO-2026-0031").exists()
        from apps.identity.models import SomaUser

        assert SomaUser.objects.filter(username="cannachain_owner", tenant=org.tenant).exists()
        # The report says exactly how the credentials were delivered.
        assert "console" in html.lower()
        assert "smtp" in html.lower()

    def test_cannabis_without_licenses_is_flagged_without_losing_input(self, client_logged):
        payload = _full_payload()
        payload.pop("lic_3_number")
        r = client_logged.post(WIZARD_URL, payload)
        html = r.content.decode()
        assert r.status_code == 200
        # Rejected/clearly flagged — and NO dead end: typed input is still there.
        assert "license" in html.lower()
        assert f'value="{CANNACHAIN_RUC}"' in html
        assert f'value="{CANNACHAIN_NAME}"' in html
        assert not License.objects.filter(number="MAG-AGRO-2026-0031").exists()

    def test_edit_reprovisions_idempotently(self, client_logged):
        client_logged.post(WIZARD_URL, _full_payload())
        org = Organization.objects.get(ruc=CANNACHAIN_RUC)

        # Remove cacao through the wizard (re-provisioning), twice.
        payload = _full_payload(crops=["cannabis"])
        client_logged.post(WIZARD_URL + f"?org={org.id}", payload)
        client_logged.post(WIZARD_URL + f"?org={org.id}", payload)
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
