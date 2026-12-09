# SPDX-License-Identifier: Apache-2.0
"""Inertia pages for the SomaNetworkCore console (SFT-38 §4, WAVE 3).

Read-only views feeding the Vue console (soma-console) over the Inertia
protocol. The SYS ADMIN gates are the same as the template console — hidden,
never shown-disabled (R-4), deny by default. All writes stay in the existing
Django wizard (SFT-38 §4, ``core_wizard``); these pages read real QuerySets
(Tenant / Organization / TenantModule / SomaUser) only.

The page component names (``CoreOverview``, ``CoreCompanies``) are the Inertia
contract with soma-console: ``soma-console/src/pages/<Name>.vue``.
"""
from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse

from apps.core.models import Tenant, TenantModule
from apps.core.modules import manifests
from apps.networkcore import views
from apps.networkcore.inertia import console_render


def _overview_props() -> dict[str, Any]:
    """Companies, module assignments and provisioning state — real counts."""
    tenants = list(Tenant.objects.order_by("name"))
    module_usage = [
        {
            "key": manifest.key,
            "product": manifest.product,
            "count": TenantModule.objects.filter(
                module_key=manifest.key, status=TenantModule.STATUS_ACTIVE
            ).count(),
        }
        for manifest in manifests()
    ]
    return {
        "companies": {
            "total": len(tenants),
            "active": sum(1 for tenant in tenants if tenant.is_active),
        },
        "moduleAssignments": {
            "active": TenantModule.objects.filter(status=TenantModule.STATUS_ACTIVE).count(),
            "suspended": TenantModule.objects.filter(status=TenantModule.STATUS_SUSPENDED).count(),
        },
        "moduleUsage": module_usage,
        "pendingProvisioning": _pending_provisioning(tenants),
    }


def _pending_provisioning(tenants: list[Tenant]) -> dict[str, Any]:
    """Companies whose provisioning is incomplete (SFT-37 §8.1).

    Real-data signal only — there is no invented "pending" state in the model.
    A company is pending while the provision flow's essentials are missing: an
    organization to hold the farms, an owner user (credential hand-off), or any
    module assignment. The wizard (`core_wizard`) resolves each gap.
    """
    from apps.directory.models import Organization
    from apps.identity.models import SomaUser

    pending: list[dict[str, Any]] = []
    for tenant in tenants:
        missing: list[str] = []
        if not Organization.objects.filter(tenant=tenant).exists():
            missing.append("organization")
        if not SomaUser.objects.filter(tenant=tenant).exists():
            missing.append("owner")
        if not TenantModule.objects.filter(tenant=tenant).exists():
            missing.append("modules")
        if missing:
            pending.append({"id": tenant.id, "name": tenant.name, "missing": missing})
    return {"count": len(pending), "companies": pending}


def _companies_props() -> dict[str, Any]:
    """Company list + KPI totals for the companies page (SFT-38 §4)."""
    from apps.directory.models import Organization
    from apps.identity.models import SomaUser

    rows: list[dict[str, Any]] = []
    totals = {
        "companies": 0,
        "active": 0,
        "organizations": 0,
        "users": 0,
        "moduleAssignments": 0,
    }
    for tenant in Tenant.objects.order_by("name"):
        orgs = list(Organization.objects.filter(tenant=tenant))
        primary = next((org for org in orgs if org.ruc), orgs[0] if orgs else None)
        modules = sorted(
            TenantModule.objects.filter(
                tenant=tenant, status=TenantModule.STATUS_ACTIVE
            ).values_list("module_key", flat=True)
        )
        user_count = SomaUser.objects.filter(tenant=tenant).count()
        rows.append(
            {
                "id": tenant.id,
                "name": tenant.name,
                "slug": tenant.slug,
                "ruc": primary.ruc if primary else "",
                "organizations": len(orgs),
                "modules": modules,
                "users": user_count,
                "active": tenant.is_active,
                "createdAt": tenant.created_at.isoformat() if tenant.created_at else "",
            }
        )
        totals["companies"] += 1
        totals["active"] += 1 if tenant.is_active else 0
        totals["organizations"] += len(orgs)
        totals["users"] += user_count
        totals["moduleAssignments"] += len(modules)
    return {"companies": rows, "totals": totals}


def console_overview(request: HttpRequest) -> HttpResponse:
    """Platform overview page (Inertia component ``CoreOverview``)."""
    user = views._require(request, "platform.overview.view")
    if isinstance(user, HttpResponse):
        return user
    return console_render(request, "CoreOverview", _overview_props())


def console_companies(request: HttpRequest) -> HttpResponse:
    """Company KPI/list page (Inertia component ``CoreCompanies``)."""
    user = views._require(request, "platform.overview.view")
    if isinstance(user, HttpResponse):
        return user
    return console_render(request, "CoreCompanies", _companies_props())
