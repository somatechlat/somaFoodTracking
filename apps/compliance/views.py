# SPDX-License-Identifier: Apache-2.0
"""Compliance console views — FSMA 204 Traceability Plan + FDA spreadsheet.

Access model matches the farm console: session user + FarmMembership for the
farm in the URL. Any member may view/download; managers/owners edit the plan.
"""
from __future__ import annotations

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect

from apps.compliance.forms import TraceabilityPlanForm
from apps.compliance.models import TraceabilityPlan
from apps.directory.models import Facility, Organization
from apps.farm.services import membership_for
from apps.portal.console import current_console_user, render_console


def plan_view(request: HttpRequest, org_id: str) -> HttpResponse:
    user = current_console_user(request)
    if user is None:
        return redirect("farm-login")
    org = Organization.objects.filter(id=org_id, is_active=True).first()
    if org is None:
        raise Http404
    membership = membership_for(user, org)
    if membership is None:
        raise Http404

    plan, _created = TraceabilityPlan.objects.get_or_create(tenant=org.tenant, organization=org)
    error = ""
    if request.method == "POST":
        if not membership.can_manage:
            raise Http404
        form = TraceabilityPlanForm(request.POST, instance=plan)
        if form.is_valid():
            form.save()
            return redirect("compliance-plan", org_id=org.id)
        error = "Please fix the form fields."
    else:
        form = TraceabilityPlanForm(instance=plan)

    return render_console(
        request,
        "compliance/plan_form.html",
        {
            "user": user,
            "org": org,
            "membership": membership,
            "plan": plan,
            "form": form,
            "error": error,
            "fields": Facility.objects.filter(organization=org, is_active=True),
        },
    )


def fda_download(request: HttpRequest, org_id: str) -> HttpResponse:
    """FDA electronic sortable spreadsheet (21 CFR 1.1455) for one farm."""
    user = current_console_user(request)
    if user is None:
        return redirect("farm-login")
    org = Organization.objects.filter(id=org_id, is_active=True).first()
    if org is None or membership_for(user, org) is None:
        raise Http404

    from apps.compliance.fda_export import build_fda_workbook

    base_url = request.build_absolute_uri("/").rstrip("/")
    data = build_fda_workbook(tenant=org.tenant, organization=org, base_url=base_url)
    response = HttpResponse(
        data, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = (
        f'attachment; filename="fda-sortable-spreadsheet-{org.id}.xlsx"'
    )
    return response
