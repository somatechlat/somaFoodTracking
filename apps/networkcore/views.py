# SPDX-License-Identifier: Apache-2.0
"""SomaNetworkCore — the platform kernel console (SYS ADMIN only).

DEC-L29 / SFT-37 §2–§3: the kernel console is where the platform staff operate
companies, module assignment and the global Roles & Profiles catalog. It holds
ZERO vertical logic and ZERO tenant-record writes (R-3). Every view resolves the
acting principal through `apps.core.access` and denies by default (R-4).
"""
from __future__ import annotations

from django.http import Http404, HttpRequest, HttpResponse, HttpResponseForbidden
from django.shortcuts import redirect

from apps.core import access
from apps.core.models import AuditLog, Tenant
from apps.core.modules import LEGACY_MODULE_FEATURES, manifests
from apps.portal.console import current_console_user, render_console

DENIED = "SomaNetworkCore is the platform kernel — SYS ADMIN only (DEC-L29, SFT-37 §2)."


def _require(request: HttpRequest, action: str):
    """The acting principal when it may do `action`; else a redirect/403 response.

    Call sites narrow with ``isinstance(user, HttpResponse)`` — the principal is
    never ``None`` past that check."""
    user = current_console_user(request)
    if user is None:
        return redirect("farm-login")
    if not access.can(user, action):
        return HttpResponseForbidden(DENIED)
    return user


def core_dashboard(request: HttpRequest) -> HttpResponse:
    """Platform overview: companies, module usage, users, recent activity."""
    user = _require(request, "platform.overview.view")
    if isinstance(user, HttpResponse):
        return user
    from apps.directory.models import Organization

    tenants = list(Tenant.objects.order_by("name"))
    from apps.core.models import TenantModule
    from apps.identity.models import SomaUser

    module_rows = [
        {
            "key": m.key,
            "product": m.product,
            "count": TenantModule.objects.filter(
                module_key=m.key, status=TenantModule.STATUS_ACTIVE
            ).count(),
        }
        for m in manifests()
    ]
    org_counts = {t.id: Organization.objects.filter(tenant=t).count() for t in tenants}
    ctx = {
        "user": user,
        "nav": "overview",
        "tenants": tenants,
        "module_rows": module_rows,
        "module_total": sum(row["count"] for row in module_rows),
        "tenant_count": len(tenants),
        "org_count": sum(org_counts.values()),
        "user_count": SomaUser.objects.filter(is_active=True).count(),
        "recent": AuditLog.objects.order_by("-created_at")[:15],
    }
    return render_console(request, "networkcore/dashboard.html", ctx)


def core_companies(request: HttpRequest) -> HttpResponse:
    """Companies (tenants) — identity, orgs, RUC, module chips, users."""
    user = _require(request, "platform.overview.view")
    if isinstance(user, HttpResponse):
        return user
    from apps.core.models import TenantModule

    companies = []
    from apps.directory.models import Organization
    from apps.identity.models import SomaUser

    for tenant in Tenant.objects.order_by("name"):
        orgs = list(Organization.objects.filter(tenant=tenant))
        modules = list(TenantModule.objects.filter(tenant=tenant))
        primary = next((o for o in orgs if getattr(o, "ruc", "")), orgs[0] if orgs else None)
        companies.append(
            {
                "tenant": tenant,
                "orgs": orgs,
                "primary": primary,
                "modules": modules,
                "user_count": SomaUser.objects.filter(tenant=tenant).count(),
            }
        )
    return render_console(
        request,
        "networkcore/companies.html",
        {"user": user, "nav": "companies", "companies": companies},
    )


def core_modules(request: HttpRequest) -> HttpResponse:
    """Global module usage grid — tenant × module (assignment hub)."""
    user = _require(request, "platform.modules.assign")
    if isinstance(user, HttpResponse):
        return user
    from apps.core.models import TenantModule

    rows = []
    for tenant in Tenant.objects.order_by("name"):
        by_key = {m.module_key: m for m in TenantModule.objects.filter(tenant=tenant)}
        rows.append({"tenant": tenant, "cells": [by_key.get(m.key) for m in manifests()]})
    return render_console(
        request,
        "networkcore/modules.html",
        {"user": user, "nav": "modules", "manifests": manifests(), "rows": rows},
    )


def core_company_modules(request: HttpRequest, tenant_id: str) -> HttpResponse:
    """Assign/suspend a company's modules + per-module features (DEC-L30).

    Fail-closed: unassigned modules are absent from the tenant. Writes are
    audited settings changes — never re-provisioning, never data deletion.
    """
    user = _require(request, "platform.modules.assign")
    if isinstance(user, HttpResponse):
        return user
    from apps.core import features
    from apps.core.models import TenantFeature, TenantModule

    tenant = Tenant.objects.filter(id=tenant_id).first()
    if tenant is None:
        raise Http404
    error = ""
    if request.method == "POST":
        wanted = {m.key: bool(request.POST.get(f"module:{m.key}")) for m in manifests()}
        toggles = {}
        for manifest in manifests():
            for feature in manifest.features:
                toggles[feature.key] = bool(request.POST.get(f"feature:{feature.key}"))
        try:
            for key, active in wanted.items():
                row = TenantModule.objects.filter(tenant=tenant, module_key=key).first()
                if active:
                    if row is None:
                        row = TenantModule(
                            tenant=tenant, module_key=key, assigned_by=f"user:{user.username}"
                        )
                    row.status = TenantModule.STATUS_ACTIVE
                    row.save()
                    if key in LEGACY_MODULE_FEATURES:
                        features.set_feature(tenant, key, True, actor=f"user:{user.username}")
                elif row is not None:
                    row.status = TenantModule.STATUS_SUSPENDED
                    row.save()
                    if key in LEGACY_MODULE_FEATURES:
                        features.set_feature(tenant, key, False, actor=f"user:{user.username}")
            for key, enabled in toggles.items():
                features.set_feature(tenant, key, enabled, actor=f"user:{user.username}")
        except ValueError as exc:
            error = str(exc)
        else:
            AuditLog.objects.create(
                tenant=tenant,
                actor=f"user:{user.username}",
                action="modules_assign",
                target=tenant.id,
                payload={"modules": wanted, "features": toggles},
            )
            return redirect("core-company-modules", tenant_id=tenant.id)

    selected = {m.module_key: m for m in TenantModule.objects.filter(tenant=tenant)}
    panels = []
    for manifest in manifests():
        row = selected.get(manifest.key)
        panels.append(
            {
                "manifest": manifest,
                "active": row is not None and row.status == TenantModule.STATUS_ACTIVE,
                "row": row,
                "features": [
                    {
                        "key": f.key,
                        "name": f.name,
                        "enabled": features.feature_enabled(tenant, f.key),
                    }
                    for f in manifest.features
                ],
            }
        )
    return render_console(
        request,
        "networkcore/company_modules.html",
        {
            "user": user,
            "nav": "modules",
            "tenant": tenant,
            "panels": panels,
            "error": error,
            "tenant_feature_keys": [c[0] for c in TenantFeature.FEATURE_CHOICES],
        },
    )


def core_roles(request: HttpRequest) -> HttpResponse:
    """Global Roles & Profiles catalog: system matrix + custom profiles."""
    user = _require(request, "platform.roles.manage")
    if isinstance(user, HttpResponse):
        return user
    from apps.core.models import RoleProfile

    return render_console(
        request,
        "networkcore/roles.html",
        {
            "user": user,
            "nav": "roles",
            "profiles": access.SYSTEM_PROFILES,
            "actions": access.ACTIONS,
            "matrix": access.MATRIX,
            "custom": RoleProfile.objects.all(),
        },
    )


def core_role_form(request: HttpRequest, profile_id: str = "") -> HttpResponse:
    """Create/edit a custom profile (vocabulary keys only — never platform.*)."""
    user = _require(request, "platform.roles.manage")
    if isinstance(user, HttpResponse):
        return user
    from apps.core.models import RoleProfile
    from apps.core.modules import is_module_key

    profile = RoleProfile.objects.filter(id=profile_id).first() if profile_id else None
    if profile_id and profile is None:
        raise Http404
    error = ""
    if request.method == "POST":
        keys = request.POST.getlist("permission")
        errors = access.validate_profile_permissions(keys)
        scope = (request.POST.get("scope") or "").strip()
        if scope and not is_module_key(scope):
            errors.append(f"unknown module scope: {scope!r}")
        name = (request.POST.get("name") or "").strip()
        if not name:
            errors.append("name is required")
        if errors:
            error = " · ".join(errors)
        else:
            key = (request.POST.get("key") or "").strip()
            if profile is None:
                if not key:
                    error = "key is required"
                elif RoleProfile.objects.filter(key=key).exists():
                    error = f"profile key already exists: {key!r}"
                else:
                    profile = RoleProfile.objects.create(
                        key=key,
                        name=name,
                        description=request.POST.get("description", ""),
                        scope=scope,
                        permissions=sorted(keys),
                        created_by=f"user:{user.username}",
                    )
                    _audit(user, "role_profile_create", profile.id, {"keys": sorted(keys)})
                    return redirect("core-roles")
            else:
                profile.name = name
                profile.description = request.POST.get("description", "")
                profile.scope = scope
                profile.permissions = sorted(keys)
                profile.save()
                _audit(user, "role_profile_update", profile.id, {"keys": sorted(keys)})
                return redirect("core-roles")
    return render_console(
        request,
        "networkcore/role_form.html",
        {
            "user": user,
            "nav": "roles",
            "profile": profile,
            "error": error,
            "grants": sorted(profile.permissions) if profile else [],
            "actions": access.ACTIONS,
            "scopes": [m.key for m in manifests()],
        },
    )


def core_role_delete(request: HttpRequest, profile_id: str) -> HttpResponse:
    """Delete a custom profile (its assignments cascade; audited)."""
    user = _require(request, "platform.roles.manage")
    if isinstance(user, HttpResponse):
        return user
    from apps.core.models import RoleProfile

    profile = RoleProfile.objects.filter(id=profile_id).first()
    if profile is None:
        raise Http404
    if request.method != "POST":
        return HttpResponseForbidden("POST required")
    _audit(user, "role_profile_delete", profile.id, {"key": profile.key})
    profile.delete()
    return redirect("core-roles")


def core_audit(request: HttpRequest) -> HttpResponse:
    """Platform audit trail (provisioning, assignments, profile changes)."""
    user = _require(request, "platform.provisioning.audit")
    if isinstance(user, HttpResponse):
        return user
    return render_console(
        request,
        "networkcore/audit.html",
        {"user": user, "nav": "audit", "events": AuditLog.objects.order_by("-created_at")[:200]},
    )


def core_wizard(request: HttpRequest) -> HttpResponse:
    """Company creation / re-edit wizard — the provisioning flow (SFT-37 §8.1)."""
    from apps.farm.views import sysadmin_wizard

    return sysadmin_wizard(request)


def _audit(user, action: str, target: str, payload: dict) -> None:
    AuditLog.objects.create(
        actor=f"user:{user.username}", action=action, target=target, payload=payload
    )
