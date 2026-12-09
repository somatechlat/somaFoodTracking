# SPDX-License-Identifier: Apache-2.0
"""Access control: permission vocabulary, the role × action matrix, resolution.

This module is the CODE transcription of the normative matrix **SFT-37 §6**
(`docs/37_SOMANETWORKCORE_AND_MODULE_PLATFORM.md`). A conformance test parses
that document's table and compares it row-for-row against ``MATRIX`` below —
doc and code cannot drift.

Model (DEC-L31):

* **Profiles** are named bundles of permissions from the fixed ``ACTIONS``
  vocabulary. System profiles (``sys_admin``, ``tenant_admin``, ``farm_*``) are
  defined here; custom profiles are DB rows (``RoleProfile``) managed by the
  SYS ADMIN in SomaNetworkCore and may only grant vocabulary keys — never
  ``platform.*`` keys, which belong to SYS ADMIN alone.
* **Resolution:** superuser ⇒ ``sys_admin`` (platform actions only — R-3);
  same-tenant ``tenant_admin`` ⇒ ``tenant_admin``; ``FarmMembership`` ⇒ the
  matching ``farm_*`` profile; plus custom profile assignments in the user's
  tenant. Cross-tenant ⇒ nothing (RUC boundary).
* **Enforcement:** deny-by-default (R-4). Every mutating view and domain
  command calls :func:`can`. UI hiding is convenience; this check is the
  control (SFT-37 §7.3, ISO 27001 A.5.15).
"""
from __future__ import annotations

from dataclasses import dataclass

from django.http import HttpRequest

#: The fixed permission vocabulary (SFT-37 §6 action keys → short label).
ACTIONS: dict[str, str] = {
    "platform.overview.view": "SomaNetworkCore overview",
    "platform.company.create": "Create companies (provisioning wizard)",
    "platform.company.edit": "Edit companies (re-provision idempotently)",
    "platform.modules.assign": "Assign/suspend tenant modules",
    "platform.roles.manage": "Manage the global Roles & Profiles catalog",
    "platform.provisioning.audit": "View platform audit / provisioning history",
    "tenant.users.manage": "Manage tenant users",
    "tenant.farm.create": "Create farms (New Farm wizard)",
    "tenant.farm.edit": "Edit farms (RUC, details, soft-delete)",
    "tenant.area.register": "Register areas & sectors",
    "tenant.area.edit": "Edit areas & sectors",
    "tenant.people.manage": "Manage people & roles",
    "farm.members.manage": "Manage farm members",
    "farm.crop.manage": "Create & edit crops",
    "farm.activity.log": "Log crop activities & stages",
    "farm.inputs.manage": "Manage inputs & materials",
    "farm.resources.manage": "Manage farm resources (machinery)",
    "farm.sensors.manage": "Manage sensors & metrics",
    "farm.records.read": "Read farm records",
}

#: Action keys that only SYS ADMIN may ever hold (custom profiles cannot grant).
PLATFORM_ACTIONS: frozenset[str] = frozenset(k for k in ACTIONS if k.startswith("platform."))

#: System profiles (SFT-37 §5.1) — seeded, not deletable.
SYSTEM_PROFILES: dict[str, str] = {
    "sys_admin": "SYS ADMIN (platform staff — SomaNetworkCore only)",
    "tenant_admin": "Tenant admin (company administrator)",
    "farm_owner": "Farm owner",
    "farm_manager": "Farm manager",
    "farm_worker": "Farm worker",
    "farm_viewer": "Farm viewer (read-only)",
}

#: The role × action matrix — transcription of SFT-37 §6. Default deny (R-4):
#: an action absent here is denied to every system profile.
MATRIX: dict[str, frozenset[str]] = {
    "platform.overview.view": frozenset({"sys_admin"}),
    "platform.company.create": frozenset({"sys_admin"}),
    "platform.company.edit": frozenset({"sys_admin"}),
    "platform.modules.assign": frozenset({"sys_admin"}),
    "platform.roles.manage": frozenset({"sys_admin"}),
    "platform.provisioning.audit": frozenset({"sys_admin"}),
    "tenant.users.manage": frozenset({"tenant_admin"}),
    "tenant.farm.create": frozenset({"tenant_admin"}),
    "tenant.farm.edit": frozenset({"tenant_admin", "farm_owner"}),
    "tenant.area.register": frozenset({"tenant_admin"}),
    "tenant.area.edit": frozenset({"tenant_admin"}),
    "tenant.people.manage": frozenset({"tenant_admin", "farm_owner"}),
    "farm.members.manage": frozenset({"tenant_admin", "farm_owner"}),
    "farm.crop.manage": frozenset({"tenant_admin", "farm_owner", "farm_manager"}),
    "farm.activity.log": frozenset({"tenant_admin", "farm_owner", "farm_manager", "farm_worker"}),
    "farm.inputs.manage": frozenset({"tenant_admin", "farm_owner", "farm_manager"}),
    "farm.resources.manage": frozenset({"tenant_admin", "farm_owner", "farm_manager"}),
    "farm.sensors.manage": frozenset({"tenant_admin", "farm_owner", "farm_manager"}),
    "farm.records.read": frozenset(
        {"tenant_admin", "farm_owner", "farm_manager", "farm_worker", "farm_viewer"}
    ),
}


@dataclass(frozen=True)
class MenuItem:
    """One console menu entry, derived from the matrix at render (SFT-37 §7)."""

    id: str
    label: str
    icon: str
    url_name: str
    action: str


#: SomaNetworkCore menu (SYS ADMIN console — SFT-37 §3).
MENU_KERNEL: tuple[MenuItem, ...] = (
    MenuItem("overview", "Overview", "🏛️", "core-dashboard", "platform.overview.view"),
    MenuItem("companies", "Companies", "🏢", "core-companies", "platform.overview.view"),
    MenuItem("modules", "Modules", "🧩", "core-modules", "platform.modules.assign"),
    MenuItem("roles", "Roles & Profiles", "🔐", "core-roles", "platform.roles.manage"),
    MenuItem("audit", "Audit", "📜", "core-audit", "platform.provisioning.audit"),
    MenuItem("wizard", "New company", "➕", "core-wizard", "platform.company.create"),
)

#: SomaFoodTracking module menu (tenant console). Screens are readable by every
#: farm profile (``farm.records.read``); the ACTION buttons inside each screen
#: derive from the caller's permissions (hidden, never shown-disabled).
MENU_FARM: tuple[MenuItem, ...] = (
    MenuItem("farm", "Overview", "📊", "farm-dashboard", "farm.records.read"),
    MenuItem("farms", "Farms", "🌾", "farm-farms", "farm.records.read"),
    MenuItem("land", "Land & Map", "🗺️", "farm-land", "farm.records.read"),
    MenuItem("crops", "Crops", "🌱", "farm-crops", "farm.records.read"),
    MenuItem("people", "People", "👥", "farm-people", "farm.records.read"),
    MenuItem("resources", "Resources", "🚜", "farm-resources", "farm.records.read"),
    MenuItem("inputs", "Inputs", "🧪", "farm-inputs", "farm.records.read"),
    MenuItem("sensors", "Sensors", "📡", "farm-sensors", "farm.records.read"),
)


# --- resolution -------------------------------------------------------------


def profiles_for(user, org=None) -> set[str]:
    """System-profile keys effective for ``user`` in ``org``'s scope.

    Cross-tenant access resolves empty (RUC boundary, DEC-7). No membership and
    no tenant-admin role resolves empty — default deny (R-4).
    """
    if user is None or not getattr(user, "is_active", False):
        return set()
    if getattr(user, "is_superuser", False):
        # R-3 (DEC-L31): SYS ADMIN is a platform principal only — he never
        # resolves tenant/farm profiles, so no tenant action can ever pass.
        return {"sys_admin"}
    if org is not None and getattr(org, "tenant_id", None) != getattr(user, "tenant_id", None):
        return set()
    out: set[str] = set()
    if getattr(user, "role", "") == "tenant_admin":
        out.add("tenant_admin")
    if org is not None:
        from apps.farm.models import FarmMembership

        membership = FarmMembership.objects.filter(user=user, organization=org).first()
        if membership is not None:
            out.add(f"farm_{membership.role}")
    return out


def effective_permissions(user, org=None) -> frozenset[str]:
    """Every action key ``user`` may perform in ``org``'s scope (deny-by-default)."""
    if user is None or not getattr(user, "is_active", False):
        return frozenset()
    if getattr(user, "is_superuser", False):
        # R-3: SYS ADMIN resolves the platform row only — and the custom-profile
        # branch below is skipped for him by construction.
        return _PROFILE_GRANTS["sys_admin"]
    if org is not None and getattr(org, "tenant_id", None) != getattr(user, "tenant_id", None):
        return frozenset()  # cross-tenant (RUC boundary, DEC-7)
    perms: set[str] = set()
    for profile in profiles_for(user, org):
        perms |= set(_PROFILE_GRANTS.get(profile, frozenset()))
    from apps.core.models import RoleProfileAssignment

    assignments = RoleProfileAssignment.objects.filter(
        user=user, tenant_id=getattr(user, "tenant_id", None)
    ).select_related("profile")
    for assignment in assignments:
        perms |= set(assignment.profile.permissions)
    # Defense in depth: platform actions are SYS ADMIN's alone (R-3).
    perms -= set(PLATFORM_ACTIONS)
    return frozenset(perms)


def can(user, action: str, org=None) -> bool:
    """True only when ``action`` is a known key AND the principal holds it."""
    if action not in ACTIONS:
        return False
    return action in effective_permissions(user, org)


#: action → profiles, inverted once for O(1) grants lookups.
_PROFILE_GRANTS: dict[str, frozenset[str]] = {
    profile: frozenset(action for action, holders in MATRIX.items() if profile in holders)
    for profile in SYSTEM_PROFILES
}


def validate_profile_permissions(keys: list[str]) -> list[str]:
    """Errors for a custom profile's permission keys (empty list = valid).

    Unknown vocabulary keys and ``platform.*`` keys are refused — a custom
    profile can never mint a permission SYS ADMIN alone holds (R-3).
    """
    errors: list[str] = []
    for key in keys:
        if key not in ACTIONS:
            errors.append(f"unknown permission key: {key!r}")
        elif key in PLATFORM_ACTIONS:
            errors.append(f"platform permission cannot be granted to a custom profile: {key!r}")
    return errors


def menu_for(user, console: str, org=None) -> list[MenuItem]:
    """Console menu entries the principal may see (hidden, never shown-disabled)."""
    items = MENU_KERNEL if console == "kernel" else MENU_FARM
    return [item for item in items if can(user, item.action, org)]


# --- template integration ---------------------------------------------------


def access_context(request: HttpRequest) -> dict:
    """Context processor: both consoles' derived menus + the acting principal.

    Farm permissions are org-scoped (``FarmMembership``), so a default scope is
    resolved from the user's first active farm — views with a specific org in
    context override ``soma_perms`` with the org-scoped set.
    """
    from apps.portal.console import current_console_user

    user = current_console_user(request)
    org = None
    if user is not None and not getattr(user, "is_superuser", False):
        from apps.farm.models import FarmMembership

        membership = (
            FarmMembership.objects.filter(user=user, organization__is_active=True)
            .select_related("organization")
            .first()
        )
        org = membership.organization if membership else None
    return {
        "soma_user": user,
        "soma_menu_kernel": menu_for(user, "kernel"),
        "soma_menu_farm": menu_for(user, "farm", org),
        "soma_perms": effective_permissions(user, org),
    }
