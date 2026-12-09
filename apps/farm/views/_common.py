# SPDX-License-Identifier: Apache-2.0
"""Shared helpers for the farm console views (auth guard, tenant scoping, audit).

Part of the ``apps.farm.views`` package (REQ-QUAL-04 file-size split). Every
helper here is used by two or more view modules and moved VERBATIM from the
former single ``views.py`` — behavior is unchanged.
"""
from __future__ import annotations

import functools

from django.http import HttpRequest, HttpResponseRedirect
from django.shortcuts import redirect

from apps.directory.models import Organization
from apps.farm.models import FarmMembership
from apps.farm.services import membership_for
from apps.identity.models import SomaUser
from apps.portal.console import (
    current_console_user as _current_user,
)


def _kernel_console_only(view_func):
    """Guard every module-console view (DEC-L29 / DEC-L31 R-3, SFT-37 §3):
    SYS ADMIN is redirected to SomaNetworkCore — he never operates tenant
    records and never sees module-console screens."""

    @functools.wraps(view_func)
    def wrapper(request: HttpRequest, *args, **kwargs):
        user = _current_user(request)
        if user is not None and user.is_superuser:
            return redirect("core-dashboard")
        return view_func(request, *args, **kwargs)

    return wrapper


def _memberships(user: SomaUser):
    # DEC-L31 R-3: SYS ADMIN is a platform principal — he holds NO farm
    # memberships and never operates tenant records. The old "superuser sees
    # every farm as owner" shortcut is retired (it caused the 2026-12-08
    # IntegrityError: a UI affordance without an entitlement check).
    return FarmMembership.objects.filter(user=user, organization__is_active=True).select_related(
        "organization"
    )


def _membership_or_none(user: SomaUser, org_id: str) -> FarmMembership | None:
    org = Organization.objects.filter(id=org_id, is_active=True).first()
    if org is None:
        return None
    return membership_for(user, org)


def _can_manage(user: SomaUser, org: Organization) -> bool:
    """True when the user may mutate this org's records.

    None-safe (FIX-2): ``membership_for`` returns ``None`` when the user has no
    membership here — never dereference it blindly.
    """
    membership = membership_for(user, org)
    return membership is not None and membership.can_manage


def _scoped(model, org: Organization, record_id: str):
    """An active record of ``model`` owned by ``org``, or None (tenant isolation)."""
    return model.objects.filter(id=record_id, organization=org, is_active=True).first()


def _soft_delete(user, org: Organization, obj, action: str, reason: str) -> None:
    """Deactivate a record (never hard-delete) and record who/when/why (FR-SFT-65/66)."""
    from apps.core.models import AuditLog

    obj.is_active = False
    obj.save(update_fields=["is_active"])
    AuditLog.objects.create(
        tenant=org.tenant,
        actor=f"user:{getattr(user, 'username', '')}",
        action=action,
        target=str(obj.id),
        payload={"reason": (reason or "").strip()[:200]},
    )


def _audit_action(user, org: Organization, action: str, obj, payload: dict) -> None:
    """Record a record-level edit in the audit trail (FR-SFT-42/65/66)."""
    from apps.core.models import AuditLog

    AuditLog.objects.create(
        tenant=org.tenant,
        actor=f"user:{getattr(user, 'username', '')}",
        action=action,
        target=str(obj.id),
        payload=payload,
    )


def _catalog_ref(model, ref: str):
    """Look up global catalog rows by PK, tolerating blank/garbage refs."""
    ref = (ref or "").strip()
    if not ref.isdigit():
        return None
    return model.objects.filter(pk=int(ref)).first()


def _back(request: HttpRequest, org: Organization) -> HttpResponseRedirect:
    return redirect(f"{request.path}?org={org.id}")


# --- master-data registry (docs/22: masters before processes) --------------


def _scoped_orgs(user) -> list[tuple[Organization, FarmMembership | None]]:
    """Farms in the user's scope as ``(org, membership)`` pairs.

        * every farm the user is a member of;
    * for a tenant admin (DEC-L31 R-1/R-2: tenant-scoped rows) every active
      farm of the tenant, membership or not.

    A principal with neither resolves empty — default deny (R-4)."""
    memberships = list(_memberships(user))
    rows: list[tuple[Organization, FarmMembership | None]] = [
        (m.organization, m) for m in memberships
    ]
    if getattr(user, "role", "") == "tenant_admin" and user.tenant_id:
        member_ids = {m.organization.id for m in memberships}
        rows += [
            (org, None)
            for org in Organization.objects.filter(tenant=user.tenant, is_active=True)
            if org.id not in member_ids
        ]
    return rows


def _scope_org(request: HttpRequest, user):
    """Organization in ?org= (or the tenant default farm, else first eligible)."""
    memberships = _memberships(user)
    org_id = request.GET.get("org") or request.POST.get("org")
    candidates = _scoped_orgs(user)
    if not org_id:
        # No explicit farm: prefer the tenant's default console farm (FR-SFT-116).
        default_id = getattr(getattr(user, "tenant", None), "default_organization_id", None)
        candidates.sort(key=lambda row: row[0].id != default_id)
    for org, _membership in candidates:
        if org_id and org.id != org_id:
            continue
        return org, memberships
    return None, memberships
