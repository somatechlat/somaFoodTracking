# SPDX-License-Identifier: Apache-2.0
"""Inertia glue for the SomaNetworkCore console pages (SFT-38 §1, WAVE 3).

The Inertia server protocol itself — X-Inertia JSON responses, asset-version
409s, PUT/PATCH/DELETE redirect conversion, root-template rendering — is served
by the official ``inertia-django`` adapter (v2.0.0; evaluated 2026-12-09:
maintained by the inertiajs org, requires Django >= 5.2, speaks the Inertia v3
protocol). This module holds the parts that belong to SomaFoodTracking: the
shared props every Inertia page receives (``user`` + ``locale``, SFT-38 §3) and
the render helper the console views call.
"""
from __future__ import annotations

from typing import Any

from django.conf import settings
from django.http import HttpRequest
from django.utils import translation
from inertia import InertiaResponse, render, share

from apps.identity.models import SomaUser

LOCALE_EN = "en"
LOCALE_ES = "es"
SUPPORTED_LOCALES = (LOCALE_EN, LOCALE_ES)


def resolve_locale(user: SomaUser | None) -> str:
    """The active UI locale for this request (SFT-38 §3).

    Preference chain: the signed-in user's ``language`` field (SomaUser, set
    from the app-chrome switcher), then whatever language request resolution
    activated (``django_language`` cookie → ``Accept-Language`` →
    ``LANGUAGE_CODE`` — apps.core.i18n), normalized to the supported en/es pair.
    """
    if user is not None and user.language in SUPPORTED_LOCALES:
        return user.language
    active = (translation.get_language() or settings.LANGUAGE_CODE).lower()
    return LOCALE_ES if active.startswith("es") else LOCALE_EN


def user_props(user: SomaUser | None) -> dict[str, Any] | None:
    """Serializable acting user for the app chrome (never the password hash)."""
    if user is None:
        return None
    tenant = user.tenant
    return {
        "id": user.id,
        "username": user.username,
        "displayName": user.display_name,
        "email": user.email,
        "role": user.role,
        "isSuperuser": bool(user.is_superuser),
        "language": user.language,
        "tenant": ({"id": tenant.id, "name": tenant.name, "slug": tenant.slug} if tenant else None),
    }


def shared_props(request: HttpRequest) -> dict[str, Any]:
    """Props merged into every Inertia page: the acting user + active locale.

    The acting principal is resolved through the console session key
    (apps.portal.console) — the same identity the template console uses.
    """
    from apps.portal.console import current_console_user

    user = current_console_user(request)
    return {"locale": resolve_locale(user), "user": user_props(user)}


def console_render(request: HttpRequest, component: str, props: dict[str, Any]) -> InertiaResponse:
    """Render one console page over the Inertia protocol with shared props.

    Non-Inertia requests get the root template
    (somafoodtracking/templates/inertia.html) with the page object embedded;
    X-Inertia requests get the bare page JSON (adapter behavior).
    """
    shared = shared_props(request)
    share(request, **shared)
    return render(
        request,
        component,
        props,
        template_data={"html_lang": shared["locale"]},
    )
