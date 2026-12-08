# SPDX-License-Identifier: Apache-2.0
"""GS1 views — EPCIS 2.0 export API (REQ-7), Digital Link resolver (REQ-8),
identifier display API (REQ-6).

Auth follows the same pattern as ``apps/traceability/api/views.py``: the DRF
defaults already carry ``BearerTokenAuthentication``; the export endpoint is
explicitly ``IsAuthenticated`` and resolves its tenant through
``apps.core.api.resolve_tenant`` (never reimplemented here).  The Digital Link
resolver is public — it serves consumer journeys, like the portal QR endpoint.
Errors follow the RFC 9457 problem+json pattern from ``apps.core.api``.
"""
from __future__ import annotations

from urllib.parse import urlsplit

from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.urls import NoReverseMatch, reverse
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import APIException
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.api import resolve_tenant
from apps.gs1.digital_link import DigitalLinkSyntaxError, parse_digital_link
from apps.gs1.epcis import build_epcis_document
from apps.gs1.models import Gln, Gtin, Sscc
from apps.traceability.models import Lot


def _problem(code: str, title: str, status_code: int, detail: str = "") -> HttpResponse:
    """RFC 9457 problem+json document (same shape as apps/core/api.py).

    A plain ``HttpResponse`` subclass, so it renders correctly both inside DRF
    views and in the bare-Django Digital Link resolver (a DRF ``Response`` has
    no accepted renderer outside a DRF view).
    """
    body = {
        "type": f"https://somafoodtracking.problems/{code}",
        "title": title,
        "status": status_code,
        "detail": detail,
        "errors": [],
    }
    return JsonResponse(body, status=status_code, content_type="application/problem+json")


class EpcisExportView(APIView):
    """GET /api/v1/gs1/epcis/<lot_ref> — EPCIS 2.0 JSON-LD export for one lot (REQ-7).

    Tenant-scoped and read-only.  Events whose CTE type has no CBV 2.0 mapping
    are skipped and reported inside the document (never mapped by guess).
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: dict}, description="EPCIS 2.0 JSON-LD document for one lot")
    def get(self, request: Request, lot_ref: str) -> Response | HttpResponse:
        tenant = resolve_tenant(request)
        if tenant is None:
            return _problem(
                "tenant-required",
                "Tenant could not be resolved",
                400,
                "Provide the X-Tenant header when more than one tenant exists.",
            )
        lot = Lot.objects.filter(tenant=tenant, lot_ref=lot_ref).first()
        if lot is None:
            return _problem(
                "lot-not-found", "Unknown lot", 404, f"No lot '{lot_ref}' for this tenant."
            )
        links = lot.event_lots.select_related(
            "event", "event__facility", "event__organization"
        ).order_by("event__occurred_at", "event__id")
        ordered_events = [link.event for link in links]
        document = build_epcis_document(tenant, ordered_events)
        return Response(document, content_type="application/ld+json")


class IdentifiersView(APIView):
    """GET /api/v1/gs1/identifiers — GS1 keys of the tenant, for display (REQ-6)."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: dict}, description="GTIN / GLN / SSCC identifiers of the tenant")
    def get(self, request: Request) -> Response | HttpResponse:
        tenant = resolve_tenant(request)
        if tenant is None:
            return _problem(
                "tenant-required",
                "Tenant could not be resolved",
                400,
                "Provide the X-Tenant header when more than one tenant exists.",
            )
        return Response(
            {
                "gtins": [
                    {
                        "gtin": g.gtin,
                        "product_name": g.product_name,
                        "company_prefix": g.company_prefix,
                        "count_ai37": g.count_ai37,
                        "measure_uom": g.measure_uom,
                    }
                    for g in Gtin.objects.filter(tenant=tenant)
                ],
                "glns": [
                    {
                        "gln": g.gln,
                        "name": g.name,
                        "extension": g.extension,
                        "company_prefix": g.company_prefix,
                    }
                    for g in Gln.objects.filter(tenant=tenant)
                ],
                "ssccs": [
                    {"sscc": s.sscc, "status": s.status} for s in Sscc.objects.filter(tenant=tenant)
                ],
            }
        )


def _raw_dl_path(request, dl_path: str) -> str:
    """Prefer the raw (still percent-encoded) request path when the server exposes it.

    Apache/mod_wsgi with ``AllowEncodedSlashes``, gunicorn (``RAW_URI``) and
    uWSGI (``REQUEST_URI``) keep ``%2F`` intact; that lets the parser split the
    path before unescaping, so a lot containing ``/`` is unambiguous.  When the
    raw form is unavailable the parser falls back to a deterministic
    re-joining of decoded segments (see apps/gs1/digital_link.py).
    """
    raw = request.META.get("RAW_URI") or request.META.get("REQUEST_URI")
    if raw:
        raw_path = urlsplit(raw).path
        marker = "/id/"
        index = raw_path.find(marker)
        if index != -1:
            return raw_path[index + len(marker) :]
    return dl_path


def digital_link_redirect(request, dl_path: str):
    """GET /id/<digital-link> — GS1 Digital Link resolver (REQ-8).

    Key-value pair syntax only (``/id/01/{gtin}/10/{lot}``).  A link whose batch
    resolves to a known lot redirects (302) to the consumer journey; anything
    else is an honest RFC 9457 problem+json — never a fabricated landing page.
    """
    try:
        link = parse_digital_link(
            _raw_dl_path(request, dl_path), request.META.get("QUERY_STRING", "")
        )
    except DigitalLinkSyntaxError as exc:
        return _problem(exc.code, "Invalid GS1 Digital Link URI", 400, exc.detail)

    if not link.lot:
        return _problem(
            "lot-not-in-link",
            "No batch/lot in the Digital Link",
            404,
            "SFT resolves at batch level: the Digital Link must carry AI 10 " "(batch/lot).",
        )

    try:
        # resolve_tenant() speaks the DRF request dialect (query_params, auth);
        # wrap the plain Django request so the shared helper can be reused.
        tenant = resolve_tenant(Request(request))
    except APIException as exc:  # X-Tenant contradicts the presented credential
        return _problem("tenant-mismatch", "Tenant mismatch", exc.status_code, str(exc.detail))
    if tenant is None:
        return _problem(
            "tenant-required",
            "Tenant could not be resolved",
            400,
            "Provide the X-Tenant header when more than one tenant exists.",
        )
    lot = Lot.objects.filter(tenant=tenant, lot_ref=link.lot).first()
    if lot is None:
        return _problem(
            "lot-not-found", "Unknown lot", 404, f"No lot '{link.lot}' for this tenant."
        )

    # Identifier consistency: when the link's GTIN is registered in SFT and that
    # GTIN is bound to a *different* product than the lot, the link contradicts
    # the traceability data and must not resolve (404).  An unregistered GTIN
    # cannot contradict anything and is accepted.
    gtin = Gtin.objects.filter(tenant=tenant, gtin=link.gtin).first()
    if (
        gtin is not None
        and gtin.product_id
        and lot.product_id
        and gtin.product_id != lot.product_id
    ):
        return _problem(
            "gtin-lot-mismatch",
            "GTIN does not match the lot's product",
            404,
            f"GTIN {link.gtin} is registered to a different product than lot " f"'{link.lot}'.",
        )

    try:
        journey_url = reverse("portal-journey", args=[lot.lot_ref])
    except NoReverseMatch:
        journey_url = f"/t/{lot.lot_ref}"
    return HttpResponseRedirect(journey_url)
