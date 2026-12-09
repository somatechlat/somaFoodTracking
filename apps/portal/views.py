# SPDX-License-Identifier: Apache-2.0
"""Portal web views — TrustQR consumer journey + local landing page (FR-SFT-11..16).

Server-rendered (no install needed): a QR scan opens `/t/<lot_ref>` in any mobile
browser. All personalization comes from `BrandingConfig` — the same document the
Flutter app consumes (ADR-SFT-005).
"""
from __future__ import annotations

import logging

from django.core.cache import cache
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render

logger = logging.getLogger(__name__)

from apps.core.models import Tenant
from apps.portal.models import BrandingConfig
from apps.traceability.domain.redaction import redact_kdes
from apps.traceability.models import EventLot, Lot

_VISITOR_COOKIE = "sft_visitor"
_VISITOR_MAX_AGE = 365 * 24 * 3600


def scan_actor(request: HttpRequest) -> str:
    """Per-visitor chat identity for consumer TrustQR scans (DEC-L28).

    Every chat is TENANT + USER with one single open window. Anonymous scan
    visitors are identified by a first-party cookie, so each visitor keeps their
    own persistent story chat and consumer traffic never enters any operator's
    window.
    """
    from apps.core.ulids import prefixed_id

    visitor_id = request.COOKIES.get(_VISITOR_COOKIE) or prefixed_id("scan")
    return f"scan:{visitor_id}"


def _single_tenant() -> Tenant:
    tenants = list(Tenant.objects.filter(is_active=True))
    if not tenants:
        raise Http404("No active tenant")
    return tenants[0]


def _branding_context(tenant: Tenant) -> dict:
    branding, _ = BrandingConfig.objects.get_or_create(tenant=tenant)
    tokens = branding.tokens()
    dt = tokens["design_tokens"]
    return {
        "branding": branding,
        "tokens": tokens,
        "css": {
            "primary": dt["primary"],
            "secondary": dt["secondary"],
            "accent": dt["accent"],
            "background": dt["background"],
            "surface": dt["surface"],
            "text": dt["text"],
            "font": dt["font_family"],
            "font_heading": dt.get("heading_font_family", dt["font_family"]),
            "dark_background": dt["dark"]["background"],
            "dark_surface": dt["dark"]["surface"],
            "dark_text": dt["dark"]["text"],
        },
    }


def landing(request: HttpRequest) -> HttpResponse:
    tenant = _single_tenant()
    ctx = _branding_context(tenant)
    return render(request, "portal/landing.html", ctx)


def _story_cache_key(tenant: Tenant, lot: Lot, last_event_id: str) -> str:
    """Story cache key bound to the lot's latest event — auto-invalidates on change."""
    return f"lot-story:{tenant.id}:{lot.id}:{last_event_id}"


def journey(request: HttpRequest, lot_ref: str) -> HttpResponse:
    tenant = _single_tenant()
    lot = Lot.objects.filter(tenant=tenant, lot_ref=lot_ref).first()
    if lot is None:
        raise Http404(f"No lot '{lot_ref}'")

    links = (
        EventLot.objects.filter(lot=lot)
        .select_related("event", "event__organization", "event__facility")
        .order_by("event__occurred_at")
    )
    steps = []
    for link in links:
        event = link.event
        steps.append(
            {
                "event": event,
                "side": link.side,
                "summary": redact_kdes(event.kdes),
            }
        )

    ctx = _branding_context(tenant)
    ctx.update({"lot": lot, "steps": steps})

    # SOMA AI product story (ADR-SFT-006) — decoupled from the QR path (architect
    # F-08): the scan renders instantly; the story is served from cache when warm
    # and fetched by the page itself (GET /t/<lot>/story) when not. No inline
    # Agent Zero call ever blocks the consumer.
    last_event_id = steps[-1]["event"].id if steps else "none"
    ctx["ai_story"] = cache.get(_story_cache_key(tenant, lot, last_event_id)) or ""
    ctx["ai_story_pending"] = not ctx["ai_story"]
    return render(request, "portal/journey.html", ctx)


def story(request: HttpRequest, lot_ref: str) -> JsonResponse:
    """GET /t/<lot_ref>/story — the SOMA AI story for one lot (JSON).

    Real Agent Zero agent (ADR-SFT-006); honest 503 when unavailable. The result
    is cached per latest event, so repeat scans are instant and never re-call the
    agent while the lot is unchanged.
    """
    tenant = _single_tenant()
    lot = Lot.objects.filter(tenant=tenant, lot_ref=lot_ref).first()
    if lot is None:
        return JsonResponse({"status": "error", "detail": f"No lot '{lot_ref}'"}, status=404)

    last_event_id = (
        EventLot.objects.filter(lot=lot)
        .order_by("-event__occurred_at")
        .values_list("event_id", flat=True)
        .first()
        or "none"
    )
    key = _story_cache_key(tenant, lot, last_event_id)
    cached = cache.get(key)
    if cached:
        return JsonResponse({"status": "ok", "story": cached, "cached": True})

    actor = scan_actor(request)
    is_new_visitor = _VISITOR_COOKIE not in request.COOKIES

    def _json(payload: dict, status: int = 200) -> JsonResponse:
        response = JsonResponse(payload, status=status)
        if is_new_visitor:
            # Persist the visitor's chat identity across scans (DEC-L28).
            response.set_cookie(
                _VISITOR_COOKIE,
                actor.split(":", 1)[1],
                max_age=_VISITOR_MAX_AGE,
                httponly=True,
                samesite="Lax",
            )
        return response

    try:
        from apps.ai import service as ai_service

        result = ai_service.lot_story(tenant, lot.lot_ref, actor=actor)
    except Exception as exc:  # noqa: BLE001 — honest failure, never a fake story
        logger.warning("SOMA AI story failed for %s: %s", lot.lot_ref, exc)
        return _json({"status": "unavailable", "detail": "AI story temporarily unavailable."}, 503)
    if result.get("status") != "ok":
        return _json(
            {"status": "unavailable", "detail": str(result.get("detail", "AI unavailable"))}, 503
        )
    text = result["response"]
    cache.set(key, text, 6 * 3600)
    return _json({"status": "ok", "story": text, "cached": False})


def qr(request: HttpRequest, lot_ref: str) -> HttpResponse:
    """QR landing alias — same journey, short URL for printed codes."""
    return redirect("portal-journey", lot_ref=lot_ref)
