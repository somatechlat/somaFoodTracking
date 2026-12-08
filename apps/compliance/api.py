# SPDX-License-Identifier: Apache-2.0
"""Compliance API — FDA sortable spreadsheet for machine actors (REQ-4).

GET /api/v1/compliance/fda-spreadsheet?org=<org_id>&lot=<lot_ref>...
Auth: Bearer API key (SEC-SFT-02). Scope: the credential's tenant, optionally
narrowed to one organization or a set of lots.
"""
from __future__ import annotations

from django.http import HttpResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.compliance.fda_export import build_fda_workbook
from apps.directory.models import Organization
from apps.identity.permissions import SCOPE_COMPLIANCE_EXPORT


class FDASpreadsheetView(APIView):
    required_scope = SCOPE_COMPLIANCE_EXPORT
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> HttpResponse:
        cred = request.auth
        tenant = getattr(cred, "tenant", None)
        if tenant is None:
            return HttpResponse(status=403)
        org = None
        org_id = request.query_params.get("org", "")
        if org_id:
            org = Organization.objects.filter(id=org_id, tenant=tenant, is_active=True).first()
            if org is None:
                return HttpResponse(status=404)
        lot_refs = [v for v in request.query_params.getlist("lot") if v]
        base_url = request.build_absolute_uri("/").rstrip("/")
        data = build_fda_workbook(
            tenant=tenant, organization=org, lot_refs=lot_refs or None, base_url=base_url
        )
        response = HttpResponse(
            data, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = (
            f'attachment; filename="fda-sortable-spreadsheet-{tenant.slug}.xlsx"'
        )
        return response
