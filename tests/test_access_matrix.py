# SPDX-License-Identifier: Apache-2.0
"""Access matrix conformance & enforcement (DEC-L31, SFT-37 §6).

The normative matrix lives in `docs/37_SOMANETWORKCORE_AND_MODULE_PLATFORM.md`
§6. The first test PARSES that table and compares it row-for-row with
`apps.core.access.MATRIX` — doc and code cannot drift.

Standing rulings pinned here: R-1 area registration is tenant-admin-only;
R-2 farm creation is tenant-admin-only; R-3 SYS ADMIN performs no tenant-record
writes; R-4 default deny.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from apps.core import access
from apps.core.models import RoleProfile, RoleProfileAssignment
from apps.directory.models import Organization
from apps.farm.models import FarmMembership
from apps.identity.models import SomaUser

DOC = Path(__file__).resolve().parent.parent / "docs" / "37_SOMANETWORKCORE_AND_MODULE_PLATFORM.md"
PROFILE_COLUMNS = (
    "sys_admin",
    "tenant_admin",
    "farm_owner",
    "farm_manager",
    "farm_worker",
    "farm_viewer",
)


def _doc_matrix() -> dict[str, frozenset[str]]:
    """Parse the SFT-37 §6 table: action key -> profiles holding it."""
    text = DOC.read_text(encoding="utf-8")
    section = text.split("## 6. Access matrix")[1].split("**Derived rulings")[0]
    parsed: dict[str, frozenset[str]] = {}
    for line in section.splitlines():
        m = re.match(r"^\|\s*`([a-z_.]+)`\s*\|(.+)\|\s*$", line)
        if not m:
            continue
        cells = [c.strip() for c in m.group(2).split("|")]
        holders = frozenset(
            PROFILE_COLUMNS[i] for i, cell in enumerate(cells) if cell.startswith("✅")
        )
        parsed[m.group(1)] = holders
    return parsed


class TestDocConformance:
    def test_doc_table_parses(self):
        parsed = _doc_matrix()
        assert len(parsed) == len(access.MATRIX), "SFT-37 §6 row count drifted from MATRIX"

    def test_matrix_matches_sft37_row_for_row(self):
        assert _doc_matrix() == dict(access.MATRIX)

    def test_vocabulary_matches_matrix(self):
        assert set(access.ACTIONS) == set(access.MATRIX)

    def test_every_system_profile_column_exists(self):
        assert set(access.SYSTEM_PROFILES) == set(PROFILE_COLUMNS)


@pytest.fixture()
def world(tenant, db):
    from django.contrib.auth.hashers import make_password

    from apps.identity.models import SomaUser

    org = Organization.objects.create(tenant=tenant, name="Matrix Farm", kind="farm")
    users: dict[str, SomaUser] = {}
    users["sys_admin"] = SomaUser.objects.create(
        username="mx_sysadmin", is_superuser=True, is_staff=True
    )
    users["tenant_admin"] = SomaUser.objects.create(
        username="mx_admin",
        tenant=tenant,
        role=SomaUser.ROLE_TENANT_ADMIN,
        password=make_password("SomaFarm!2026"),
    )
    for role in ("owner", "manager", "worker", "viewer"):
        user = SomaUser.objects.create(
            username=f"mx_{role}",
            tenant=tenant,
            password=make_password("SomaFarm!2026"),
        )
        FarmMembership.objects.create(user=user, organization=org, role=role)
        users[f"farm_{role}"] = user
    users["stranger"] = SomaUser.objects.create(username="mx_stranger")
    return {"tenant": tenant, "org": org, "users": users}


class TestResolution:
    @pytest.mark.parametrize("profile", PROFILE_COLUMNS)
    def test_matrix_row_is_enforced_per_profile(self, world, profile):
        user = world["users"][profile]
        for action, holders in access.MATRIX.items():
            assert access.can(user, action, world["org"]) is (
                profile in holders
            ), f"{profile} vs {action}"

    def test_sys_admin_holds_no_tenant_actions(self, world):
        user = world["users"]["sys_admin"]
        for action in access.ACTIONS:
            if action.startswith("platform."):
                assert access.can(user, action, world["org"])
            else:
                assert not access.can(user, action, world["org"])

    def test_stranger_is_denied_everything(self, world):
        user = world["users"]["stranger"]
        for action in access.ACTIONS:
            assert not access.can(user, action, world["org"])

    def test_cross_tenant_is_denied(self, world):
        from apps.core.models import Tenant

        other_tenant = Tenant.objects.create(name="Other Co", slug="other-co")
        from apps.identity.models import SomaUser

        other_admin = SomaUser.objects.create(
            username="mx_other_admin", tenant=other_tenant, role=SomaUser.ROLE_TENANT_ADMIN
        )
        assert not access.can(other_admin, "tenant.area.register", world["org"])
        # Same tenant, different org: tenant_admin still holds tenant rows.
        other_org = Organization.objects.create(
            tenant=world["tenant"], name="Neighbour", kind="farm"
        )
        assert access.can(world["users"]["tenant_admin"], "tenant.area.register", other_org)

    def test_inactive_user_is_denied(self, world):
        user = world["users"]["tenant_admin"]
        user.is_active = False
        user.save()
        assert not access.can(user, "tenant.farm.create", world["org"])

    def test_unknown_action_key_is_denied(self, world):
        assert not access.can(world["users"]["sys_admin"], "platform.nuke", None)

    def test_no_org_scope_resolves_tenant_admin_only(self, world):
        assert access.can(world["users"]["tenant_admin"], "tenant.farm.create", None)
        assert not access.can(world["users"]["farm_owner"], "tenant.farm.create", None)


class TestStandingRulings:
    def test_r1_area_registration_is_tenant_admin_only(self, world):
        for profile, user in world["users"].items():
            expected = profile == "tenant_admin"
            assert access.can(user, "tenant.area.register", world["org"]) is expected, profile
            assert access.can(user, "tenant.area.edit", world["org"]) is expected, profile

    def test_r2_farm_creation_is_tenant_admin_only(self, world):
        for profile, user in world["users"].items():
            expected = profile == "tenant_admin"
            assert access.can(user, "tenant.farm.create", world["org"]) is expected, profile

    def test_r3_sys_admin_cannot_touch_tenant_records(self, world):
        admin = world["users"]["sys_admin"]
        for action in (
            "tenant.farm.create",
            "tenant.area.register",
            "tenant.area.edit",
            "tenant.people.manage",
            "farm.crop.manage",
            "farm.activity.log",
        ):
            assert not access.can(admin, action, world["org"])

    def test_r4_default_deny(self, world):
        assert not access.can(world["users"]["stranger"], "farm.records.read", world["org"])


class TestCustomProfiles:
    def test_custom_profile_grants_vocabulary_keys(self, world):
        profile = RoleProfile.objects.create(
            key="seasonal-lead",
            name="Seasonal lead",
            permissions=["farm.activity.log", "farm.records.read"],
        )
        user = world["users"]["farm_viewer"]
        assert not access.can(user, "farm.activity.log", world["org"])
        RoleProfileAssignment.objects.create(
            user=user, tenant=world["tenant"], profile=profile, assigned_by="user:mx_sysadmin"
        )
        assert access.can(user, "farm.activity.log", world["org"])

    def test_unknown_permission_key_is_refused(self, world):
        assert access.validate_profile_permissions(["farm.crop.manage"]) == []
        errors = access.validate_profile_permissions(["farm.crop.manage", "farm.explode"])
        assert any("unknown permission key" in e for e in errors)

    def test_platform_permissions_cannot_be_granted(self, world):
        errors = access.validate_profile_permissions(["platform.company.create"])
        assert any("platform permission" in e for e in errors)

    def test_platform_permissions_are_stripped_even_if_stored(self, world):
        """Defense in depth (R-3): a tampered row never elevates a tenant user."""
        profile = RoleProfile.objects.create(
            key="tampered", name="Tampered", permissions=["platform.company.create"]
        )
        user = world["users"]["tenant_admin"]
        RoleProfileAssignment.objects.create(user=user, tenant=world["tenant"], profile=profile)
        assert not access.can(user, "platform.company.create", None)


class TestMenus:
    def test_kernel_menu_is_exactly_the_sysadmin_console(self, world):
        labels = [i.label for i in access.menu_for(world["users"]["sys_admin"], "kernel")]
        assert labels == [
            "Overview",
            "Companies",
            "Modules",
            "Roles & Profiles",
            "Audit",
            "New company",
        ]

    def test_kernel_menu_is_empty_for_tenant_users(self, world):
        for profile in ("tenant_admin", "farm_owner", "farm_viewer"):
            assert access.menu_for(world["users"][profile], "kernel") == []

    def test_farm_menu_hidden_for_sysadmin(self, world):
        assert access.menu_for(world["users"]["sys_admin"], "farm", world["org"]) == []

    def test_farm_menu_visible_to_farm_profiles(self, world):
        labels = [
            i.id for i in access.menu_for(world["users"]["farm_viewer"], "farm", world["org"])
        ]
        assert labels == [i.id for i in access.MENU_FARM]
