# SPDX-License-Identifier: Apache-2.0
"""Public portal API — branding (personalization-as-data, ADR-SFT-005).

`GET /api/v1/config/branding?tenant=<slug>` is public: it returns design tokens,
locales and feature flags — the single personalization document consumed by the
Flutter app (Android/iOS/web) and the web portal.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_control
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.authentication import BaseAuthentication
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

if TYPE_CHECKING:
    from rest_framework.permissions import _PermissionClass

from apps.core.models import Tenant
from apps.portal.models import BrandingConfig


@method_decorator(cache_control(max_age=300), name="dispatch")
class BrandingView(APIView):
    """Public, read-only personalization document for one tenant."""

    authentication_classes: Sequence[type[BaseAuthentication]] = []
    permission_classes: Sequence[_PermissionClass] = []

    @extend_schema(responses={200: dict}, description="Tenant personalization tokens (ADR-SFT-005)")
    def get(self, request: Request) -> Response:
        slug = request.query_params.get("tenant")
        if slug:
            try:
                tenant = Tenant.objects.get(slug=slug, is_active=True)
            except Tenant.DoesNotExist:
                return Response(
                    {
                        "type": "https://somafoodtracking.problems/tenant-not-found",
                        "title": "Unknown tenant",
                        "status": 404,
                        "detail": f"No active tenant with slug '{slug}'.",
                        "errors": [],
                    },
                    status=status.HTTP_404_NOT_FOUND,
                    content_type="application/problem+json",
                )
        else:
            tenants = list(Tenant.objects.filter(is_active=True))
            if len(tenants) != 1:
                return Response(
                    {
                        "type": "https://somafoodtracking.problems/tenant-required",
                        "title": "Tenant parameter required",
                        "status": 400,
                        "detail": "Provide ?tenant=<slug> when more than one tenant exists.",
                        "errors": [],
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                    content_type="application/problem+json",
                )
            tenant = tenants[0]

        branding, _created = BrandingConfig.objects.get_or_create(tenant=tenant)
        return Response(branding.tokens())
