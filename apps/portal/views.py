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
from apps.traceability.models import Event, EventLot, Lot

# Consumer-safe KDE subset — must stay in lockstep with the API redaction (FR-SFT-16).
_REDACT_KEYS = {"inspector_name", "supplier_name", "receiver_org", "transferring_org",
                "carrier", "exporter_id"}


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

    links = (EventLot.objects
             .filter(lot=lot)
             .select_related("event", "event__organization", "event__facility")
             .order_by("event__occurred_at"))
    steps = []
    for link in links:
        event = link.event
        steps.append({
            "event": event,
            "side": link.side,
            "summary": {k: v for k, v in (event.kdes or {}).items() if k not in _REDACT_KEYS},
        })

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

    last_event_id = (EventLot.objects.filter(lot=lot)
                     .order_by("-event__occurred_at")
                     .values_list("event_id", flat=True).first() or "none")
    key = _story_cache_key(tenant, lot, last_event_id)
    cached = cache.get(key)
    if cached:
        return JsonResponse({"status": "ok", "story": cached, "cached": True})

    try:
        from apps.ai import service as ai_service

        result = ai_service.lot_story(tenant, lot.lot_ref, actor="portal")
    except Exception as exc:  # noqa: BLE001 — honest failure, never a fake story
        logger.warning("SOMA AI story failed for %s: %s", lot.lot_ref, exc)
        return JsonResponse({"status": "unavailable",
                             "detail": "AI story temporarily unavailable."}, status=503)
    if result.get("status") != "ok":
        return JsonResponse({"status": "unavailable",
                             "detail": str(result.get("detail", "AI unavailable"))}, status=503)
    text = result["response"]
    cache.set(key, text, 6 * 3600)
    return JsonResponse({"status": "ok", "story": text, "cached": False})


def qr(request: HttpRequest, lot_ref: str) -> HttpResponse:
    """QR landing alias — same journey, short URL for printed codes."""
    return redirect("portal-journey", lot_ref=lot_ref)
