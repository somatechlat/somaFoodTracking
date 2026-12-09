# SPDX-License-Identifier: Apache-2.0
"""SomaNetworkCore — the kernel console (DEC-L29/DEC-L30, SFT-37 §2–§5).

Pins the model the owner approved (2026-12-08):

* one login, routed by principal — SYS ADMIN lands in SomaNetworkCore,
  tenant users in their module console;
* the kernel console is SYS ADMIN only, deny-by-default (R-4);
* SYS ADMIN performs NO tenant-record writes (R-3) — the old
  superuser-creates-farms crash path is gone (2026-12-08 IntegrityError);
* module assignment is `Tenant × Module`, fail-closed, synced with the legacy
  toggles so the two stores cannot drift (DEC-L30);
* the global Roles & Profiles catalog refuses unknown and platform keys.
"""
from __future__ import annotations

import pytest
from django.test import Client

from apps.core import features
from apps.core.models import AuditLog, RoleProfile, TenantModule
from apps.directory.models import Organization

PASSWORD = "SomaAdmin!2026"
FARM_PASSWORD = "SomaFarm!2026"


def _login(client: Client, username: str, password: str) -> None:
    r = client.post("/farm/login", {"username": username, "password": password})
    assert r.status_code == 302


@pytest.fixture()
def kernel_world(tenant, db):
    from django.contrib.auth.hashers import make_password

    from apps.identity.models import SomaUser

    sysadmin = SomaUser.objects.create(
        username="k_sysadmin",
        is_superuser=True,
        is_staff=True,
        is_active=True,
        password=make_password(PASSWORD),
    )
    admin = SomaUser.objects.create(
        username="k_admin",
        tenant=tenant,
        role=SomaUser.ROLE_TENANT_ADMIN,
        password=make_password(FARM_PASSWORD),
    )
    return {"tenant": tenant, "sysadmin": sysadmin, "admin": admin}


# --- login routing (DEC-L29) -----------------------------------------------


@pytest.mark.django_db
class TestLoginRouting:
    def test_sys_admin_lands_in_the_kernel_console(self, kernel_world):
        client = Client()
        _login(client, "k_sysadmin", PASSWORD)
        res = client.get("/farm/login", follow=False)
        assert res.status_code == 302
        assert res["Location"] == "/core/"

    def test_tenant_user_lands_in_the_module_console(self, kernel_world):
        client = Client()
        _login(client, "k_admin", FARM_PASSWORD)
        res = client.get("/farm/login", follow=False)
        assert res.status_code == 302
        assert res["Location"] != "/core/"
        assert res["Location"].startswith("/farm")


# --- kernel console is SYS ADMIN only --------------------------------------


@pytest.mark.django_db
class TestKernelGate:
    def test_sys_admin_sees_every_kernel_screen(self, kernel_world):
        client = Client()
        _login(client, "k_sysadmin", PASSWORD)
        for url in (
            "/core/",
            "/core/companies",
            "/core/modules",
            "/core/roles",
            "/core/roles/new",
            "/core/audit",
            "/core/wizard",
        ):
            res = client.get(url)
            assert res.status_code == 200, url

    def test_tenant_users_are_denied_by_default(self, kernel_world):
        client = Client()
        _login(client, "k_admin", FARM_PASSWORD)
        for url in ("/core/", "/core/companies", "/core/modules", "/core/roles", "/core/audit"):
            res = client.get(url)
            assert res.status_code == 403, url

    def test_anonymous_is_sent_to_login(self, db):
        client = Client()
        assert client.get("/core/").status_code == 302
        assert client.get("/core/")["Location"] == "/farm/login"


# --- R-3: SYS ADMIN writes no tenant records --------------------------------


@pytest.mark.django_db
class TestSysAdminDoesNotOperateTenantRecords:
    def test_farm_console_redirects_sysadmin_to_the_kernel(self, kernel_world):
        client = Client()
        _login(client, "k_sysadmin", PASSWORD)
        for url in ("/farm/farms", "/farm/land", "/farm/people", "/farm/crops"):
            res = client.get(url, follow=False)
            assert res.status_code == 302
            assert res["Location"] == "/core/", url

    def test_farm_create_crash_path_is_gone(self, kernel_world):
        """Regression — 2026-12-08 IntegrityError (NULL tenant_id): SYS ADMIN
        posted `farm_create` from the farms screen. Now he never reaches the
        write at all and NO organization is created."""
        client = Client()
        _login(client, "k_sysadmin", PASSWORD)
        res = client.post(
            "/farm/farms",
            {"action": "farm_create", "name": "Ghost", "kind": "farm", "description": ""},
            follow=False,
        )
        assert res.status_code == 302
        assert res["Location"] == "/core/"
        assert not Organization.objects.filter(name="Ghost").exists()


# --- module assignment (DEC-L30) -------------------------------------------


@pytest.mark.django_db
class TestModuleAssignment:
    def _post(self, client, tenant_id, data):
        return client.post(f"/core/companies/{tenant_id}/modules", data)

    def test_assign_writes_module_rows_and_legacy_toggles(self, kernel_world):
        client = Client()
        _login(client, "k_sysadmin", PASSWORD)
        tenant = kernel_world["tenant"]
        res = self._post(
            client,
            tenant.id,
            {
                "module:food_tracking": "on",
                "module:logistics": "on",
                "feature:labs": "on",
            },
        )
        assert res.status_code == 302
        rows = {m.module_key: m for m in TenantModule.objects.filter(tenant=tenant)}
        assert rows["food_tracking"].status == TenantModule.STATUS_ACTIVE
        assert rows["logistics"].status == TenantModule.STATUS_ACTIVE
        assert "pos" not in rows and "market" not in rows  # fail-closed
        # Legacy toggles cannot drift from the module store (DEC-L30).
        assert features.feature_enabled(tenant, "logistics") is True
        assert features.feature_enabled(tenant, "labs") is True
        assert features.feature_enabled(tenant, "pos") is False
        assert AuditLog.objects.filter(action="modules_assign", tenant=tenant).exists()

    def test_unassign_suspends_and_never_deletes(self, kernel_world):
        client = Client()
        _login(client, "k_sysadmin", PASSWORD)
        tenant = kernel_world["tenant"]
        TenantModule.objects.create(tenant=tenant, module_key="logistics")
        features.set_feature(tenant, "logistics", True, actor="user:k_sysadmin")
        res = self._post(client, tenant.id, {})
        assert res.status_code == 302
        row = TenantModule.objects.get(tenant=tenant, module_key="logistics")
        assert row.status == TenantModule.STATUS_SUSPENDED
        assert features.feature_enabled(tenant, "logistics") is False
        # Suspended ≠ deleted: the subscription row is kept (history is kept).
        assert TenantModule.objects.filter(tenant=tenant, module_key="logistics").count() == 1

    def test_unknown_module_key_is_refused(self, kernel_world):
        client = Client()
        _login(client, "k_sysadmin", PASSWORD)
        tenant = kernel_world["tenant"]
        res = self._post(client, tenant.id, {"module:evil": "on", "module:food_tracking": "on"})
        assert res.status_code == 302
        assert not TenantModule.objects.filter(tenant=tenant, module_key="evil").exists()
        assert TenantModule.objects.filter(tenant=tenant, module_key="food_tracking").exists()

    def test_assignment_denied_to_tenant_users(self, kernel_world):
        client = Client()
        _login(client, "k_admin", FARM_PASSWORD)
        res = self._post(client, kernel_world["tenant"].id, {"module:food_tracking": "on"})
        assert res.status_code == 403
        assert not TenantModule.objects.exists()


# --- Roles & Profiles catalog (DEC-L31) ------------------------------------


@pytest.mark.django_db
class TestRolesCatalog:
    def test_custom_profile_grants_only_vocabulary_keys(self, kernel_world):
        client = Client()
        _login(client, "k_sysadmin", PASSWORD)
        res = client.post(
            "/core/roles/new",
            {
                "key": "seasonal-lead",
                "name": "Seasonal lead",
                "description": "harvest season",
                "scope": "",
                "permission": ["farm.activity.log", "farm.records.read"],
            },
        )
        assert res.status_code == 302
        profile = RoleProfile.objects.get(key="seasonal-lead")
        assert profile.permissions == ["farm.activity.log", "farm.records.read"]
        assert AuditLog.objects.filter(action="role_profile_create").exists()

    def test_unknown_permission_key_is_refused(self, kernel_world):
        client = Client()
        _login(client, "k_sysadmin", PASSWORD)
        res = client.post(
            "/core/roles/new",
            {"key": "bad", "name": "Bad", "permission": ["farm.explode"]},
        )
        assert res.status_code == 200
        assert b"unknown permission key" in res.content
        assert not RoleProfile.objects.filter(key="bad").exists()

    def test_platform_permissions_cannot_be_minted(self, kernel_world):
        client = Client()
        _login(client, "k_sysadmin", PASSWORD)
        res = client.post(
            "/core/roles/new",
            {"key": "sneaky", "name": "Sneaky", "permission": ["platform.company.create"]},
        )
        assert res.status_code == 200
        assert b"platform permission" in res.content
        assert not RoleProfile.objects.filter(key="sneaky").exists()

    def test_unknown_module_scope_is_refused(self, kernel_world):
        client = Client()
        _login(client, "k_sysadmin", PASSWORD)
        res = client.post(
            "/core/roles/new",
            {
                "key": "scoped",
                "name": "Scoped",
                "scope": "teleportation",
                "permission": ["farm.records.read"],
            },
        )
        assert res.status_code == 200
        assert b"unknown module scope" in res.content
        assert not RoleProfile.objects.filter(key="scoped").exists()

    def test_delete_profile_is_post_only_and_cascades(self, kernel_world):
        client = Client()
        _login(client, "k_sysadmin", PASSWORD)
        profile = RoleProfile.objects.create(key="temp", name="Temp", permissions=[])
        assert client.get(f"/core/roles/{profile.id}/delete").status_code == 403
        res = client.post(f"/core/roles/{profile.id}/delete")
        assert res.status_code == 302
        assert not RoleProfile.objects.filter(key="temp").exists()
        assert AuditLog.objects.filter(action="role_profile_delete").exists()

    def test_roles_screens_denied_to_tenant_users(self, kernel_world):
        client = Client()
        _login(client, "k_admin", FARM_PASSWORD)
        assert client.get("/core/roles").status_code == 403
        assert client.post("/core/roles/new", {"key": "x", "name": "X"}).status_code == 403
