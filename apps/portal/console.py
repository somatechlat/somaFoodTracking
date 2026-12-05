# SPDX-License-Identifier: Apache-2.0
"""Shared console glue for operator consoles (farm, compliance): Soma shell
rendering + session user lookup. One place, no duplication (SFT-06)."""
from __future__ import annotations

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from apps.identity.models import SomaUser

SESSION_USER_KEY = "farm_user_id"


def current_console_user(request: HttpRequest) -> SomaUser | None:
    user_id = request.session.get(SESSION_USER_KEY)
    return SomaUser.objects.filter(id=user_id, is_active=True).first() if user_id else None


def render_console(request: HttpRequest, template: str, ctx: dict,
                   status: int = 200) -> HttpResponse:
    """Render on the Soma shell (portal base needs branding/css context)."""
    from apps.core.models import Tenant
    from apps.portal.views import _branding_context

    user = ctx.get("user")
    if user is not None and user.tenant_id:
        tenant = user.tenant
    else:
        # No arbitrary-tenant branding (architect F-10): fall back ONLY when the
        # deployment has exactly one active tenant; otherwise render unbranded.
        tenants = list(Tenant.objects.filter(is_active=True)[:2])
        tenant = tenants[0] if len(tenants) == 1 else None
    if tenant is not None:
        ctx = {**_branding_context(tenant), **ctx}
    return render(request, template, ctx, status=status)
