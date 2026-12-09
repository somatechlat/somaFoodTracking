# SPDX-License-Identifier: Apache-2.0
"""Resource registry views (machinery, irrigation, vehicles, storage)."""
from __future__ import annotations

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect

from apps.core import access
from apps.portal.console import (
    current_console_user as _current_user,
)
from apps.portal.console import (
    render_console as _render,
)

from ._common import (
    _audit_action,
    _back,
    _kernel_console_only,
    _scope_org,
    _scoped,
    _soft_delete,
)
from .detour import _detour_apply


@_kernel_console_only
def resources_registry(request: HttpRequest) -> HttpResponse:
    """Resource registry: machinery, irrigation, vehicles, storage, sensors."""
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    from apps.directory.models import Resource
    from apps.farm.forms import ResourceForm

    org, memberships = _scope_org(request, user)
    if org is None:
        raise Http404

    error = ""
    form = ResourceForm(organization=org)
    if request.method == "POST":
        if not access.can(user, "farm.resources.manage", org):
            raise Http404
        action = request.POST.get("action", "")
        if action == "resource_update":
            obj = _scoped(Resource, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            form = ResourceForm(request.POST, organization=org)
            if form.is_valid():
                obj.name = form.cleaned_data["name"]
                obj.code = form.cleaned_data["code"]
                obj.category = form.cleaned_data["category"] or "other"
                obj.status = form.cleaned_data["status"] or "available"
                obj.facility = form.cleaned_data["facility"]
                obj.notes = form.cleaned_data["notes"]
                obj.save()
                _audit_action(user, org, "resource_update", obj, {"name": obj.name})
                return _back(request, org)
            error = "Please fix the resource form."
        elif action == "resource_delete":
            obj = _scoped(Resource, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            _soft_delete(user, org, obj, "resource_delete", request.POST.get("reason", ""))
            return _back(request, org)
        else:
            form = ResourceForm(request.POST, organization=org)
            if form.is_valid():
                Resource.objects.create(
                    tenant=org.tenant,
                    organization=org,
                    name=form.cleaned_data["name"],
                    code=form.cleaned_data["code"],
                    category=form.cleaned_data["category"] or "other",
                    status=form.cleaned_data["status"] or "available",
                    facility=form.cleaned_data["facility"],
                    notes=form.cleaned_data["notes"],
                )
                return _back(request, org)
            error = "Please fix the resource form."

    edit_obj = _scoped(Resource, org, request.GET.get("edit", ""))
    delete_obj = _scoped(Resource, org, request.GET.get("delete", ""))
    edit_form = (
        ResourceForm(
            organization=org,
            initial={
                "name": edit_obj.name,
                "code": edit_obj.code,
                "category": edit_obj.category,
                "status": edit_obj.status,
                "facility": edit_obj.facility,
                "notes": edit_obj.notes,
            },
        )
        if edit_obj
        else None
    )
    if not (error and form.is_bound):
        form = ResourceForm(organization=org)
    pick_notice = _detour_apply(request, edit_form or form)
    return _render(
        request,
        "farm/resources.html",
        {
            "user": user,
            "nav": "resources",
            "org": org,
            "farms": [{"organization": m.organization} for m in memberships],
            "resources": Resource.objects.filter(organization=org, is_active=True).select_related(
                "facility"
            ),
            "form": form,
            "pick_notice": pick_notice,
            "error": error,
            "edit_obj": edit_obj,
            "delete_obj": delete_obj,
            "edit_form": edit_form,
        },
    )
