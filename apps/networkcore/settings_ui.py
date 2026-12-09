# SPDX-License-Identifier: Apache-2.0
"""Settings area for the SYS ADMIN console (SFT-38 §4, REQ-UI-05).

The read model (``console_settings`` → Inertia component ``Settings``) plus two
JSON write endpoints for the acting user's OWN settings: profile (display name,
email) and local password change. Password writes go through Django's auth
hashers + ``SomaUser.set_password_checked`` — the G-SEC-07 policy path and the
only local password write path in the codebase (same verification contract as
the local login view, ``apps/farm/views/auth.py``). Tenant/organization info is
READ-ONLY by requirement.

Error contract (mirrors ``wizard_ui``): every refusal is JSON with
``{"ok": False, "errors": [{"key": ..., "params": {...}}]}`` where ``key`` is a
soma-console catalog key (the UI owns the wording — REQ-I18N-01) and domain
diagnostics ride verbatim in ``params.detail``. Nothing is invented and success
is never faked: the tests pin both directions.
"""
from __future__ import annotations

import json
from typing import Any

from django.contrib.auth.hashers import check_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import HttpRequest, HttpResponse, HttpResponseNotAllowed, JsonResponse

from apps.directory.models import Organization
from apps.identity.models import SomaUser
from apps.networkcore import views
from apps.networkcore.inertia import console_render

#: Shared contract-refusal key (malformed body / wrong field types).
BAD_REQUEST = {"key": "settings.errors.badRequest"}

#: SomaUser.display_name max_length — enforced before the write.
DISPLAY_NAME_MAX = 200


def _payload(request: HttpRequest) -> dict[str, Any]:
    """The JSON request body as a dict ({} when absent or malformed).

    The typed-field checks in the write handlers classify every gap, so a
    malformed body surfaces as an honest refusal instead of silent defaults."""
    if request.content_type != "application/json":
        return {}
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _refusal(error: dict[str, Any]) -> JsonResponse:
    return JsonResponse({"ok": False, "errors": [error]})


def _profile_props(user: SomaUser) -> dict[str, Any]:
    """The acting user's profile row (username is identity — never written)."""
    return {
        "username": user.username,
        "displayName": user.display_name,
        "email": user.email,
        "role": user.role,
        "isSuperuser": bool(user.is_superuser),
    }


def _tenant_props(user: SomaUser) -> dict[str, Any] | None:
    tenant = user.tenant
    if tenant is None:
        return None
    return {
        "id": tenant.id,
        "name": tenant.name,
        "slug": tenant.slug,
        "active": bool(tenant.is_active),
    }


def _organization_rows(user: SomaUser) -> list[dict[str, Any]]:
    if user.tenant is None:
        return []
    return [
        {"id": org.id, "name": org.name, "ruc": org.ruc}
        for org in Organization.objects.filter(tenant=user.tenant).order_by("name")
    ]


def console_settings(request: HttpRequest) -> HttpResponse:
    """Settings page (Inertia component ``Settings``) for the acting user."""
    user = views._require(request, "platform.overview.view")
    if isinstance(user, HttpResponse):
        return user
    return console_render(
        request,
        "Settings",
        {
            "profile": _profile_props(user),
            "tenant": _tenant_props(user),
            "organizations": _organization_rows(user),
        },
    )


def console_settings_profile(request: HttpRequest) -> HttpResponse:
    """POST — save the acting user's display name and email.

    Username, role and tenant are identity/RBAC facts and never change here."""
    user = views._require(request, "platform.overview.view")
    if isinstance(user, HttpResponse):
        return user
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    payload = _payload(request)
    display_name = payload.get("displayName")
    email = payload.get("email")
    if not isinstance(display_name, str) or not isinstance(email, str):
        return _refusal(BAD_REQUEST)
    display_name = display_name.strip()
    email = email.strip()
    if len(display_name) > DISPLAY_NAME_MAX:
        return _refusal({"key": "settings.profile.errors.displayNameTooLong"})
    if email:
        try:
            validate_email(email)
        except ValidationError:
            return _refusal({"key": "settings.profile.errors.emailInvalid"})
    user.display_name = display_name
    user.email = email
    user.save(update_fields=["display_name", "email"])
    return JsonResponse({"ok": True, "profile": _profile_props(user)})


def console_settings_password(request: HttpRequest) -> HttpResponse:
    """POST — change the acting user's local password.

    The CURRENT credential is verified through the Django auth hashers and the
    NEW one is stored only through ``set_password_checked`` (G-SEC-07: it raises
    on policy violations, so weak credentials cannot be stored). A wrong
    current password or a policy violation is reported — success is never
    faked."""
    user = views._require(request, "platform.overview.view")
    if isinstance(user, HttpResponse):
        return user
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    payload = _payload(request)
    current = payload.get("currentPassword")
    new = payload.get("newPassword")
    if not isinstance(current, str) or not isinstance(new, str):
        return _refusal(BAD_REQUEST)
    if not check_password(current, user.password):
        return _refusal({"key": "settings.password.errors.currentInvalid"})
    try:
        user.set_password_checked(new)
    except ValueError as exc:  # policy violation — domain detail, verbatim
        return _refusal({"key": "settings.password.errors.policy", "params": {"detail": str(exc)}})
    user.save(update_fields=["password"])
    return JsonResponse({"ok": True})
