# SPDX-License-Identifier: Apache-2.0
"""Per-user language preference + request language resolution (SFT-38 §3).

Language policy per owner ruling (design §2.3): **Spanish (Latin American) is
the default**, English is secondary. The active language of a request is
resolved strictly in this order:

1. the signed-in user's ``language`` preference (new users default to ``es``;
   ``""`` on legacy rows = no preference),
2. the ``django_language`` cookie (set by the language switcher, which posts to
   Django's built-in ``set_language`` view — ``somafoodtracking/urls.py`` wires
   ``django.conf.urls.i18n`` under ``/i18n/``),
3. the ``Accept-Language`` header (first visit auto-detect),
4. ``es`` — the default, never English by fallback.

:func:`resolve_language` / :func:`activate_language` implement the chain;
:class:`LanguagePreferenceMiddleware` (appended LAST to ``MIDDLEWARE`` from the
settings i18n block, so it runs after authentication) activates the resolved
language before view rendering and persists an explicit switch onto the signed-in
user so the preference survives sessions and devices.

Note on the console auth model: the operator consoles do not use Django
sessions auth — they store ``farm_user_id`` in the session (apps.portal.console),
so the acting user is resolved from that key first, then ``request.user``.
"""
from __future__ import annotations

import importlib
from typing import Any

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.utils import translation
from django.utils.translation import gettext_lazy

# --- es-EC number grouping (REQ-I18N-04) ------------------------------------
# Django ships the *Spain* locale formats for ``"es"`` — thousands separated by
# a non-breaking space ("12 345"). Ecuador and most of Latin America group
# thousands with a dot ("12.345") and use the comma for decimals, so the shared
# formats module is corrected once at import time (before the first request).
# Date formats shipped for ``es`` (d/m/Y short dates) are already es-EC.
_es_formats: Any = importlib.import_module("django.conf.locale.es.formats")
_es_formats.THOUSAND_SEPARATOR = "."
_es_formats.DECIMAL_SEPARATOR = ","

# --- Runtime-looked-up msgids ------------------------------------------------
# Templates translate data-driven labels with ``{% translate variable %}``
# (console menu entries from apps/core/access.py, login form labels from
# apps/farm/forms.py, dashboard stat labels from apps/farm/views.py). Those
# msgids live in Python data, not in templates, so they cannot be extracted by
# ``makemessages`` — they are declared here so the catalog keeps them.
RUNTIME_MSGIDS: tuple[Any, ...] = (
    # SomaNetworkCore kernel menu (apps/core/access.py MENU_KERNEL).
    gettext_lazy("Overview"),
    gettext_lazy("Companies"),
    gettext_lazy("Modules"),
    gettext_lazy("Roles & Profiles"),
    gettext_lazy("Audit"),
    gettext_lazy("New company"),
    # SomaFoodTracking module menu (apps/core/access.py MENU_FARM).
    gettext_lazy("Farms"),
    gettext_lazy("Land & Map"),
    gettext_lazy("Crops"),
    gettext_lazy("People"),
    gettext_lazy("Resources"),
    gettext_lazy("Inputs"),
    gettext_lazy("Sensors"),
    # Login form labels (apps/farm/forms.py LoginForm).
    gettext_lazy("Username"),
    gettext_lazy("Password"),
    # Farm dashboard stat cards (apps/farm/views.py dashboard).
    gettext_lazy("Active crops"),
    gettext_lazy("Parcels"),
    gettext_lazy("CTE events"),
    gettext_lazy("Last 30 days"),
    gettext_lazy("fields & blocks"),
    gettext_lazy("all recorded activities"),
    gettext_lazy("recent activity"),
    # Login error messages (apps/farm/views.py farm_login).
    gettext_lazy("Invalid username or password."),
    gettext_lazy("Too many failed login attempts. Try again in a few minutes."),
)


def supported_languages() -> dict[str, str]:
    """``{code: name}`` for every language declared in ``settings.LANGUAGES``."""
    return dict(settings.LANGUAGES)


#: Default language when nothing else resolves (owner ruling, design §2.3).
DEFAULT_LANGUAGE = "es"


def _acting_user(request: HttpRequest) -> Any | None:
    """The signed-in principal: console session user first, else ``request.user``."""
    from apps.portal.console import current_console_user

    user = current_console_user(request)
    if user is not None:
        return user
    user = getattr(request, "user", None)
    if user is not None and getattr(user, "is_authenticated", False):
        return user
    return None


def resolve_language(request: HttpRequest) -> str:
    """The active language for this request: user preference → cookie →
    Accept-Language → **es** (owner ruling, design §2.3). Always a supported
    code — never garbage, and never English by fallback."""
    user = _acting_user(request)
    if user is not None:
        preference = (getattr(user, "language", "") or "").strip()
        if preference in supported_languages():
            return preference
    language = translation.get_language_from_request(request)
    if language in supported_languages():
        return language
    return DEFAULT_LANGUAGE


def activate_language(request: HttpRequest) -> str:
    """Activate :func:`resolve_language`'s result for this request/thread and
    mirror it on ``request.LANGUAGE_CODE``. Returns the active code."""
    language = resolve_language(request)
    translation.activate(language)
    request.LANGUAGE_CODE = translation.get_language() or language
    return request.LANGUAGE_CODE


class LanguagePreferenceMiddleware:
    """Activate the resolved language and persist explicit switches (SFT-38 §3).

    Registered LAST in ``MIDDLEWARE`` from the settings i18n block so it runs
    after AuthenticationMiddleware: the full chain (user preference first) is
    known by the time views and templates render. When the request is a POST to
    the built-in ``set_language`` view (the EN | ES switcher in the base
    templates), the chosen language is stored on the signed-in ``SomaUser`` —
    cookie + preference move together.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        activate_language(request)
        response = self.get_response(request)
        self._persist_switch(request)
        # LocaleMiddleware (outer) only sets this if absent — ours reflects the
        # full resolution chain, not just cookie/Accept-Language.
        response.headers.setdefault("Content-Language", translation.get_language())
        return response

    @staticmethod
    def _persist_switch(request: HttpRequest) -> None:
        """Store an explicit switch on the user; unknown languages are ignored."""
        if request.method != "POST":
            return
        match = getattr(request, "resolver_match", None)
        if match is None or match.url_name != "set_language":
            return
        user = _acting_user(request)
        if user is None or not getattr(user, "is_authenticated", False):
            return
        language = (request.POST.get("language") or "").strip()
        if language not in supported_languages() or language == user.language:
            return
        user.language = language
        user.save(update_fields=["language"])
