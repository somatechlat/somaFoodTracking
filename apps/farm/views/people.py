# SPDX-License-Identifier: Apache-2.0
"""People + role registry views (personnel master data)."""
from __future__ import annotations

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect

from apps.core import access
from apps.directory.models import PersonRole
from apps.portal.console import (
    current_console_user as _current_user,
)
from apps.portal.console import (
    render_console as _render,
)

from ._common import (
    _audit_action,
    _back,
    _catalog_ref,
    _kernel_console_only,
    _scope_org,
    _scoped,
    _soft_delete,
)
from .detour import _detour_apply, _detour_return


@_kernel_console_only
def people_registry(request: HttpRequest) -> HttpResponse:
    """People registry (persona master) + role catalog."""
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    from apps.directory.models import Personnel
    from apps.farm.forms import PersonnelForm, RoleForm

    org, memberships = _scope_org(request, user)
    if org is None:
        raise Http404

    error = ""
    if request.method == "POST":
        if not access.can(user, "tenant.people.manage", org):
            raise Http404
        action = request.POST.get("action", "")
        if action == "person_update":
            obj = _scoped(Personnel, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            form = PersonnelForm(request.POST)
            if form.is_valid():
                obj.full_name = form.cleaned_data["full_name"]
                obj.employee_code = form.cleaned_data["employee_code"]
                obj.role = form.cleaned_data["role"]
                obj.phone = form.cleaned_data["phone"]
                obj.email = form.cleaned_data["email"]
                obj.save()
                _audit_action(user, org, "person_update", obj, {"name": obj.full_name})
                return _detour_return(request, obj, "person") or _back(request, org)
            error = "Please fix the person form."
        elif action == "person_delete":
            obj = _scoped(Personnel, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            _soft_delete(user, org, obj, "person_delete", request.POST.get("reason", ""))
            return _back(request, org)
        elif action == "role_create":
            form = RoleForm(request.POST)
            if form.is_valid():
                obj = PersonRole.objects.create(**form.cleaned_data)
                _audit_action(user, org, "role_create", obj, {"name": obj.name})
                return _detour_return(request, obj, "role") or _back(request, org)
            error = "Please fix the role form."
        elif action == "role_update":
            obj = _catalog_ref(PersonRole, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            form = RoleForm(request.POST, instance=obj)
            if form.is_valid():
                obj = form.save()
                _audit_action(user, org, "role_update", obj, {"name": obj.name})
                return _detour_return(request, obj, "role") or _back(request, org)
            error = "Please fix the role form."
        elif action == "role_delete":
            obj = _catalog_ref(PersonRole, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            _audit_action(user, org, "role_delete", obj, {"name": obj.name})
            obj.delete()
            return _back(request, org)
        else:
            form = PersonnelForm(request.POST)
            if form.is_valid():
                obj = Personnel.objects.create(
                    tenant=org.tenant,
                    organization=org,
                    full_name=form.cleaned_data["full_name"],
                    employee_code=form.cleaned_data["employee_code"],
                    role=form.cleaned_data["role"],
                    phone=form.cleaned_data["phone"],
                    email=form.cleaned_data["email"],
                )
                _audit_action(user, org, "person_create", obj, {"name": obj.full_name})
                return _detour_return(request, obj, "person") or _back(request, org)
            error = "Please fix the person form."

    edit_obj = _scoped(Personnel, org, request.GET.get("edit", ""))
    delete_obj = _scoped(Personnel, org, request.GET.get("delete", ""))
    edit_role = _catalog_ref(PersonRole, request.GET.get("edit_role", ""))
    delete_role = _catalog_ref(PersonRole, request.GET.get("delete_role", ""))
    form = PersonnelForm()
    edit_form = (
        PersonnelForm(
            initial={
                "full_name": edit_obj.full_name,
                "employee_code": edit_obj.employee_code,
                "role": edit_obj.role,
                "phone": edit_obj.phone,
                "email": edit_obj.email,
            }
        )
        if edit_obj
        else None
    )
    pick_notice = _detour_apply(request, edit_form or form)
    return _render(
        request,
        "farm/people.html",
        {
            "user": user,
            "nav": "people",
            "org": org,
            "farms": [{"organization": m.organization} for m in memberships],
            "people": Personnel.objects.filter(organization=org, is_active=True).select_related(
                "role", "user"
            ),
            "roles": PersonRole.objects.all(),
            "form": form,
            "pick_notice": pick_notice,
            "detour_back": request.session.get("form_detour") is not None,
            "role_form": RoleForm(
                initial=(
                    {
                        "code": edit_role.code,
                        "name": edit_role.name,
                        "description": edit_role.description,
                    }
                    if edit_role
                    else None
                )
            ),
            "role_edit": edit_role,
            "role_delete_obj": delete_role,
            "error": error,
            "edit_obj": edit_obj,
            "delete_obj": delete_obj,
            "edit_form": edit_form,
        },
    )
