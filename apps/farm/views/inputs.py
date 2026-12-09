# SPDX-License-Identifier: Apache-2.0
"""Input catalog + per-farm input stock registry views."""
from __future__ import annotations

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect

from apps.core import access
from apps.farm.models import Crop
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
def inputs_catalog(request: HttpRequest) -> HttpResponse:
    """Input catalog browser (JADAM + permaculture) + real usage chart.

    The catalog itself is GLOBAL built-in master data — the same agronomy
    reference for every tenant, maintained by admins (not per-farm records).
    The editable per-farm records here are INPUT STOCK rows (a catalog material
    held at a site): create/edit/soft-delete with reason + audit, role-gated.
    """
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    from django.http import HttpResponseForbidden

    from apps.catalog.models import InputMaterial
    from apps.directory.models import InputStock
    from apps.farm import ui
    from apps.farm.forms import InputMaterialForm, InputStockForm

    org, memberships = _scope_org(request, user)
    if org is None:
        raise Http404

    error = ""
    form = InputStockForm(organization=org)
    if request.method == "POST":
        if not access.can(user, "farm.inputs.manage", org):
            return HttpResponseForbidden("role required: farm.inputs.manage (DEC-L31)")
        action = request.POST.get("action", "")
        if action == "input_stock_create":
            form = InputStockForm(request.POST, organization=org)
            if form.is_valid():
                InputStock.objects.create(
                    tenant=org.tenant,
                    organization=org,
                    material=form.cleaned_data["material"],
                    facility=form.cleaned_data["facility"],
                    quantity=form.cleaned_data["quantity"],
                    uom=form.cleaned_data["uom"],
                )
                return _back(request, org)
            error = "Please fix the input stock form."
        elif action == "input_stock_update":
            obj = _scoped(InputStock, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            form = InputStockForm(request.POST, organization=org)
            if form.is_valid():
                obj.material = form.cleaned_data["material"]
                obj.facility = form.cleaned_data["facility"]
                obj.quantity = form.cleaned_data["quantity"]
                obj.uom = form.cleaned_data["uom"]
                obj.save()
                _audit_action(user, org, "input_stock_update", obj, {"material": obj.material.code})
                return _back(request, org)
            error = "Please fix the input stock form."
        elif action == "input_stock_delete":
            obj = _scoped(InputStock, org, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            _soft_delete(user, org, obj, "input_stock_delete", request.POST.get("reason", ""))
            return _back(request, org)
        elif action == "material_create":
            from apps.farm.forms import InputMaterialForm

            mform = InputMaterialForm(request.POST)
            if mform.is_valid():
                obj = mform.save()
                _audit_action(user, org, "material_create", obj, {"name": obj.name})
                return _detour_return(request, obj, "material") or _back(request, org)
            error = "Please fix the material form."
        elif action == "material_update":
            from apps.farm.forms import InputMaterialForm

            obj = _catalog_ref(InputMaterial, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            mform = InputMaterialForm(request.POST, instance=obj)
            if mform.is_valid():
                obj = mform.save()
                _audit_action(user, org, "material_update", obj, {"name": obj.name})
                return _detour_return(request, obj, "material") or _back(request, org)
            error = "Please fix the material form."
        elif action == "material_delete":
            from django.db.models import ProtectedError

            obj = _catalog_ref(InputMaterial, request.POST.get("id", ""))
            if obj is None:
                raise Http404
            try:
                obj.delete()
            except ProtectedError:
                error = "This material is referenced by stock records and cannot be removed."
            else:
                _audit_action(user, org, "material_delete", obj, {"name": obj.name})
                return _back(request, org)

    crops = Crop.objects.filter(
        organization__in=[m.organization for m in memberships], is_active=True
    )
    events = [e for crop in crops for e in ui.events_for_crop(crop)]
    usage = ui.input_usage(events)

    systems: dict[str, list] = {}
    for material in InputMaterial.objects.all():
        # get_system_display is generated by Django for choice fields (stub gap).
        systems.setdefault(
            material.get_system_display(),  # pyright: ignore[reportAttributeAccessIssue]
            [],
        ).append({"m": material, "logged": usage.get(material.code, 0)})

    edit_obj = _scoped(InputStock, org, request.GET.get("edit", ""))
    delete_obj = _scoped(InputStock, org, request.GET.get("delete", ""))
    material_edit = _catalog_ref(InputMaterial, request.GET.get("edit_material", ""))
    material_delete = _catalog_ref(InputMaterial, request.GET.get("delete_material", ""))
    edit_form = (
        InputStockForm(
            organization=org,
            initial={
                "material": edit_obj.material,
                "facility": edit_obj.facility,
                "quantity": edit_obj.quantity,
                "uom": edit_obj.uom,
            },
        )
        if edit_obj
        else None
    )
    if not (error and form.is_bound):
        form = InputStockForm(organization=org)
    pick_notice = _detour_apply(request, edit_form or form)
    return _render(
        request,
        "farm/inputs.html",
        {
            "user": user,
            "nav": "inputs",
            "org": org,
            "systems": systems,
            "usage_series": ui.input_usage_series(events),
            "farms": [{"organization": m.organization} for m in memberships],
            "stock": InputStock.objects.filter(organization=org, is_active=True).select_related(
                "material", "facility"
            ),
            "form": form,
            "pick_notice": pick_notice,
            "detour_back": request.session.get("form_detour") is not None,
            "material_form": (
                InputMaterialForm(instance=material_edit) if material_edit else InputMaterialForm()
            ),
            "material_edit": material_edit,
            "material_delete_obj": material_delete,
            "error": error,
            "edit_obj": edit_obj,
            "delete_obj": delete_obj,
            "edit_form": edit_form,
        },
    )
