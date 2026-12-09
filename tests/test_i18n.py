# SPDX-License-Identifier: Apache-2.0
"""i18n regression tests — Spanish (Latin American) is the DEFAULT (SFT-38 §3,
§2.3 owner ruling, REQ-I18N-02). English is secondary.

Pins the Django-side i18n contract end to end against real requests:

* settings plumbing: ``LANGUAGE_CODE = "es"``, ``LANGUAGES`` es-first with the
  "Español (Latinoamérica)" label, ``LOCALE_PATHS``, ``USE_THOUSAND_SEPARATOR``
  (REQ-I18N-04) and ``LocaleMiddleware`` positioned between SessionMiddleware
  and CommonMiddleware (the documented one-line insertion outside the i18n
  block),
* language resolution order: user preference → ``django_language`` cookie →
  ``Accept-Language`` → **es** (never English by fallback). New users default to
  ``es``; legacy rows with ``""`` fall through to the cookie/header chain,
* the language switcher (POST to Django's built-in ``set_language`` view at
  ``/i18n/setlang/``) sets the cookie AND persists the preference on the
  signed-in ``SomaUser``,
* the default experience really renders Spanish (login, nav, main screens) and
  dates follow es-EC conventions (dd/mm/yyyy) while English uses en-US ones,
* the compiled gettext catalog has no empty Spanish translations (REQ-I18N-03).

Reality rule: no mocks — every assertion is against real responses rendered
with the compiled gettext catalogs.
"""
from __future__ import annotations

import uuid
from datetime import datetime

import pytest
from django.test import Client

PASSWORD = "SomaFarm!2026"

# Canonical Spanish strings (must match locale/es/LC_MESSAGES/django.po).
ES_SIGN_IN = "Iniciar sesión"
ES_FARM_CONSOLE = "Consola de finca"
ES_FARMS = "Fincas"
ES_CROPS = "Cultivos"
ES_PEOPLE = "Personas"
ES_SIGN_OUT = "Cerrar sesión"
ES_USERNAME = "Usuario"
ES_PASSWORD = "Contraseña"
ES_OVERVIEW = "Resumen de la finca"  # dashboard heading
ES_CROP_PORTFOLIO = "Portafolio de cultivos"  # crops screen
ES_MY_FARMS = "Mis fincas"  # farms screen


@pytest.fixture()
def world(tenant, db):
    """One tenant + farm org + active user (owner) with a known password.

    The user is created WITHOUT an explicit ``language`` — the field default
    (``es``, owner ruling) must drive the default experience."""
    from django.contrib.auth.hashers import make_password

    from apps.directory.models import Organization
    from apps.farm.models import FarmMembership
    from apps.identity.models import SomaUser

    org = Organization.objects.create(tenant=tenant, name="i18n Farm", kind="farm")
    user = SomaUser.objects.create(
        username="i18n_user", tenant=tenant, password=make_password(PASSWORD)
    )
    FarmMembership.objects.create(user=user, organization=org, role="owner")
    return {"tenant": tenant, "org": org, "user": user}


def _login(client: Client, world: dict, username: str = "i18n_user") -> None:
    res = client.post("/farm/login", {"username": username, "password": PASSWORD})
    assert res.status_code == 302, res.status_code


# --- settings plumbing ------------------------------------------------------


def test_settings_language_plumbing():
    """LANGUAGE_CODE is es, LANGUAGES is es-first with the owner-mandated label,
    and LocaleMiddleware sits between SessionMiddleware and CommonMiddleware."""
    from django.conf import settings

    assert settings.LANGUAGE_CODE == "es"
    assert settings.LANGUAGES[0] == ("es", "Español (Latinoamérica)")
    assert ("en", "English") in settings.LANGUAGES

    from pathlib import Path

    locale_paths = [Path(p) for p in settings.LOCALE_PATHS]
    assert (Path(settings.BASE_DIR) / "locale") in locale_paths

    # REQ-I18N-04: locale-formatted numbers (es-EC thousands grouping).
    assert settings.USE_THOUSAND_SEPARATOR is True

    mw = settings.MIDDLEWARE
    i_session = mw.index("django.contrib.sessions.middleware.SessionMiddleware")
    i_locale = mw.index("django.middleware.locale.LocaleMiddleware")
    i_common = mw.index("django.middleware.common.CommonMiddleware")
    assert i_session < i_locale < i_common
    assert "apps.core.i18n.LanguagePreferenceMiddleware" in mw


# --- default experience is Spanish (REQ-I18N-02) ---------------------------


def test_default_rendering_is_spanish(db):
    """First-visit fallback chain ends in es: no preference, no cookie, no
    Accept-Language → the login page renders Spanish."""
    content = Client().get("/farm/login").content.decode()
    assert ES_FARM_CONSOLE in content
    assert ES_SIGN_IN in content
    assert ES_USERNAME in content
    assert ES_PASSWORD in content
    assert 'lang="es"' in content


def test_default_experience_is_spanish_across_main_screens(world):
    """The signed-in default experience (nav + main screens) is Spanish: the
    user preference defaults to es, so no header or cookie is needed."""
    client = Client()
    _login(client, world)

    dash = client.get("/farm/").content.decode()
    for expected in (ES_FARMS, ES_CROPS, ES_PEOPLE, ES_SIGN_OUT, ES_OVERVIEW):
        assert expected in dash, expected

    crops = client.get("/farm/crops").content.decode()
    assert ES_CROP_PORTFOLIO in crops

    farms = client.get("/farm/farms").content.decode()
    assert ES_MY_FARMS in farms


def test_new_user_preference_defaults_to_spanish(world):
    """New SomaUsers carry the es preference (§2.3): even an English browser
    (Accept-Language) cannot flip the default experience of a fresh account —
    user preference is the first link of the chain."""
    assert world["user"].language == "es"

    client = Client()
    _login(client, world)
    content = client.get("/farm/", HTTP_ACCEPT_LANGUAGE="en-US,en;q=0.9").content.decode()
    assert ES_FARMS in content
    assert ES_SIGN_OUT in content


# --- language resolution ----------------------------------------------------


def test_accept_language_autodetect_renders_english(db):
    """Accept-Language (chain step 3) auto-detects for visitors without a stored
    preference: anonymous English browsers get English, not Spanish."""
    res = Client().get("/farm/login", HTTP_ACCEPT_LANGUAGE="en-US,en;q=0.9")
    assert res.status_code == 200
    content = res.content.decode()
    assert "Sign in" in content
    assert ES_SIGN_IN not in content


def test_legacy_empty_preference_falls_through_to_accept_language(world):
    """Legacy rows with language="" (no explicit preference) continue down the
    chain — cookie → Accept-Language decides."""
    world["user"].language = ""
    world["user"].save(update_fields=["language"])

    client = Client()
    _login(client, world)
    content = client.get("/farm/", HTTP_ACCEPT_LANGUAGE="en-US,en;q=0.9").content.decode()
    assert "Sign out" in content
    assert ES_SIGN_OUT not in content


def test_cookie_overrides_accept_language(db):
    """The django_language cookie (explicit switch) beats the Accept-Language
    header (browser default) in both directions."""
    es = Client()
    es.cookies["django_language"] = "es"
    assert (
        ES_SIGN_IN in es.get("/farm/login", HTTP_ACCEPT_LANGUAGE="en-US,en;q=0.9").content.decode()
    )

    en = Client()
    en.cookies["django_language"] = "en"
    assert (
        "Sign in" in en.get("/farm/login", HTTP_ACCEPT_LANGUAGE="es-EC,es;q=0.9").content.decode()
    )


def test_user_preference_beats_cookie(world):
    """The stored per-user preference is the strongest signal of the chain
    user preference → cookie → Accept-Language."""
    world["user"].language = "en"
    world["user"].save(update_fields=["language"])

    client = Client()
    _login(client, world)
    client.cookies["django_language"] = "es"
    res = client.get("/farm/", HTTP_ACCEPT_LANGUAGE="es-EC,es;q=0.9")
    assert res.status_code == 200
    content = res.content.decode()
    assert "Sign out" in content
    assert ES_SIGN_OUT not in content


# --- the language switcher --------------------------------------------------


def test_switch_sets_cookie_and_persists_user_preference(world):
    """POST to the built-in set_language view sets the django_language cookie
    AND the middleware persists the choice on the signed-in SomaUser."""
    client = Client()
    _login(client, world)

    res = client.post("/i18n/setlang/", {"language": "es", "next": "/farm/"})
    assert res.status_code == 302
    assert res.cookies["django_language"].value == "es"

    world["user"].refresh_from_db()
    assert world["user"].language == "es"

    # The redirect target now renders in Spanish (nav spot-check).
    res2 = client.get("/farm/")
    content = res2.content.decode()
    assert ES_FARMS in content
    assert ES_CROPS in content
    assert ES_PEOPLE in content
    assert ES_SIGN_OUT in content


def test_switch_to_english_persists_too(world):
    """Switching to English stores "en" — the preference always mirrors the
    switch and survives sessions/devices."""
    world["user"].language = "es"
    world["user"].save(update_fields=["language"])
    client = Client()
    _login(client, world)

    res = client.post("/i18n/setlang/", {"language": "en", "next": "/farm/"})
    assert res.cookies["django_language"].value == "en"
    world["user"].refresh_from_db()
    assert world["user"].language == "en"

    content = client.get("/farm/").content.decode()
    assert "Sign out" in content
    assert ES_SIGN_OUT not in content


def test_unsupported_switch_language_is_ignored(world):
    """A language outside LANGUAGES is never persisted — fail closed.

    Note: Django's built-in set_language only checks *installed catalogs* (it
    may even set a cookie for a language Django itself ships), but our resolver
    restricts the active language to settings.LANGUAGES and the middleware
    never stores an unsupported code on the user."""
    client = Client()
    _login(client, world)

    res = client.post("/i18n/setlang/", {"language": "fr", "next": "/farm/"})
    assert res.status_code == 302
    world["user"].refresh_from_db()
    assert world["user"].language == "es"

    # The active language stays Spanish — "fr" is outside LANGUAGES.
    res2 = client.get("/farm/")
    assert ES_SIGN_OUT in res2.content.decode()


def test_anonymous_switch_sets_cookie_only(db):
    """Anonymous visitors (login/portal) can switch too: cookie only, no user."""
    client = Client()
    res = client.post("/i18n/setlang/", {"language": "en", "next": "/farm/login"})
    assert res.status_code == 302
    assert res.cookies["django_language"].value == "en"
    # The redirect target (login page) renders English.
    res2 = client.get("/farm/login")
    assert "Sign in" in res2.content.decode()
    assert ES_SIGN_IN not in res2.content.decode()


# --- rendering spot-checks --------------------------------------------------


def test_es_login_page_strings(db):
    """Spanish login page (default): hero, heading, labels and button."""
    content = Client().get("/farm/login").content.decode()
    assert ES_FARM_CONSOLE in content
    assert ES_SIGN_IN in content
    assert ES_USERNAME in content
    assert ES_PASSWORD in content
    assert "Inicia sesión para gestionar tus fincas, cultivos y actividades de campo." in content


def test_en_login_page_strings(db):
    """English login page keeps its original copy (no translation drift)."""
    client = Client()
    client.cookies["django_language"] = "en"
    content = client.get("/farm/login").content.decode()
    assert "Sign in to manage your farms, crops and field activities." in content
    assert "Username" in content
    assert "Password" in content


def test_language_switcher_rendered_in_base_templates(world):
    """The EN | ES switcher form (posting to set_language) is present in the
    shared shells of all three consoles."""
    client = Client()
    _login(client, world)
    farm = client.get("/farm/").content.decode()
    assert "/i18n/setlang/" in farm
    assert 'name="language"' in farm

    portal = Client().get("/farm/login").content.decode()
    assert "/i18n/setlang/" in portal


def test_html_lang_reflects_active_language(db):
    """<html lang="..."> tracks the active language."""
    client = Client()
    client.cookies["django_language"] = "es"
    assert 'lang="es"' in client.get("/farm/login").content.decode()
    client.cookies["django_language"] = "en"
    assert 'lang="en' in client.get("/farm/login").content.decode()


# --- es-EC formatting (REQ-I18N-04) -----------------------------------------


def test_es_ec_date_formatting_on_page(tenant, db):
    """Dates on real pages follow locale conventions: dd/mm/yyyy (es-EC) in the
    default experience, mm/dd/yyyy when English is active. Never concatenated
    by hand — the |date filter resolves the active locale's formats."""
    from django.utils import timezone

    from apps.traceability.domain.hashing import GENESIS_HASH
    from apps.traceability.models import Event, EventLot, Lot

    lot = Lot.objects.create(tenant=tenant, lot_ref="I18N-LOT-1")
    event = Event.objects.create(
        tenant=tenant,
        cte_type="harvest",
        occurred_at=timezone.make_aware(datetime(2026, 12, 9, 14, 30)),
        kdes={},
        chain_index=0,
        prev_hash=GENESIS_HASH,
        event_hash=uuid.uuid4().hex * 2,
    )
    EventLot.objects.create(event=event, lot=lot, side="output")

    es = Client().get(f"/t/{lot.lot_ref}").content.decode()
    assert "09/12/2026" in es

    en_client = Client()
    en_client.cookies["django_language"] = "en"
    en = en_client.get(f"/t/{lot.lot_ref}").content.decode()
    assert "12/09/2026" in en
    assert "09/12/2026" not in en


def test_es_ec_number_formatting():
    """Numbers use locale grouping (REQ-I18N-04): es-EC "12.345", en "12,345" —
    rendered by the |localize filter, never hand-concatenated."""
    from django.template import engines
    from django.utils import translation

    tpl = engines["django"].from_string("{% load l10n %}{{ n|localize }}")
    translation.activate("es")
    assert tpl.render({"n": 12345}) == "12.345"
    translation.activate("en")
    assert tpl.render({"n": 12345}) == "12,345"


# --- catalog completeness (REQ-I18N-03) ------------------------------------


def test_es_catalog_is_fully_translated():
    """The shipped Spanish catalog has no fuzzy and no empty translations —
    a missing msgstr silently renders English into the Spanish default."""
    import re
    from pathlib import Path

    from django.conf import settings

    po = Path(settings.BASE_DIR) / "locale" / "es" / "LC_MESSAGES" / "django.po"
    text = po.read_text()
    entries = [e for e in text.split("\n\n") if "msgid " in e]
    for entry in entries:
        msgid_block = re.search(r'^msgid ((?:"(?:[^"\\]|\\.)*"\s*)+)', entry, re.MULTILINE)
        msgid = (
            "".join(re.findall(r'"((?:[^"\\]|\\.)*)"', msgid_block.group(1))) if msgid_block else ""
        )
        if not msgid:
            continue  # header (and obsolete #~ entries, which don't match ^msgid)
        head = entry.split("msgid", 1)[0]
        assert "#, fuzzy" not in head, f"fuzzy translation: {msgid!r}"
        msgstrs = re.findall(r'^msgstr(?:\[\d\])? ((?:"(?:[^"\\]|\\.)*"\s*)+)', entry, re.MULTILINE)
        assert msgstrs, f"no translation at all: {msgid!r}"
        for ms in msgstrs:
            translated = "".join(re.findall(r'"((?:[^"\\]|\\.)*)"', ms))
            assert translated.strip(), f"empty translation: {msgid!r}"
