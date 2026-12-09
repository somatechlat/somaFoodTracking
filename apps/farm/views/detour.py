# SPDX-License-Identifier: Apache-2.0
"""Form detour views + helpers: registry detours for master-data combos."""
from __future__ import annotations

from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import redirect
from django.urls import reverse

from apps.core import access
from apps.directory.models import Organization
from apps.portal.console import (
    current_console_user as _current_user,
)

from ._common import _kernel_console_only

# --- create/edit in flow (form detour) ---------------------------------------
# No form field is ever a dead end (user rule). A combo that references master
# data carries "Add new…" / "Edit selected…" buttons which POST the whole
# in-progress form to :func:`farm_detour`; the typed input is stashed in the
# session and the user lands on the REAL registry screen (Land & map registry,
# People registry … — never a reinvented screen). When the record is created or
# edited there, the user is returned to their form with every typed value
# preserved and the new record already selected and cross-referenced.

# kind -> (registry screen, its "edit this record" GET param, form field to
# select, attribute carrying the value the FORM uses for that field — blank
# means the primary key).
_DETOUR_TARGETS = {
    "area": ("farm-land", "edit_parcel", "facility", ""),
    "sector": ("farm-land", "edit_sector", "sector", ""),
    "person": ("farm-people", "edit", "responsible", ""),
    "role": ("farm-people", "edit_role", "role", ""),
    "material": ("farm-inputs", "edit_material", "material", ""),
    "metric": ("farm-sensors", "edit_metric", "sensor_type", "metric_key"),
}

#: Detour kind -> access matrix action (SFT-37 §6): a detour creates/edits
#: master data, so it is gated exactly like the registry screen it opens.
_DETOUR_ACTIONS = {
    "area": "tenant.area.register",
    "sector": "tenant.area.register",
    "person": "tenant.people.manage",
    "role": "tenant.people.manage",
    "material": "farm.inputs.manage",
    "metric": "farm.sensors.manage",
}


@_kernel_console_only
def farm_detour(request: HttpRequest, org_id: str) -> HttpResponse:
    """Stash the in-progress form and send the user to a master-data registry."""
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    org = Organization.objects.filter(id=org_id, is_active=True).first()
    if org is None:
        raise Http404
    if request.method != "POST":
        raise Http404
    detour = request.POST.get("detour", "")
    mode, _, kind = detour.partition("_")
    if mode not in {"new", "edit"} or kind not in _DETOUR_TARGETS:
        raise Http404
    need = _DETOUR_ACTIONS[kind]
    if kind in {"area", "sector"} and mode == "edit":
        need = "tenant.area.edit"
    if not access.can(user, need, org):
        raise Http404
    target_path = request.POST.get("detour_to", "")
    if not target_path.startswith("/") or "//" in target_path:
        raise Http404
    pick = _DETOUR_TARGETS[kind][2]
    data = {
        k: str(v)
        for k, v in request.POST.items()
        if k not in {"csrfmiddlewaretoken", "detour", "detour_to", "action", "org"}
    }
    url_name, edit_param, _, _ = _DETOUR_TARGETS[kind]
    next_url = reverse(url_name)
    if mode == "edit":
        current = (data.get(pick) or "").strip()
        if not current:
            mode = "new"  # nothing selected yet — create one instead
        else:
            next_url = f"{next_url}?{edit_param}={current}"
    request.session["form_detour"] = {
        "target": target_path,
        "pick": pick,
        "data": data,
        "kind": kind,
        "mode": mode,
    }
    joiner = "&" if "?" in next_url else "?"
    return redirect(f"{next_url}{joiner}org={org_id}")


@_kernel_console_only
def farm_detour_back(request: HttpRequest, org_id: str) -> HttpResponse:
    """Cancel a detour: back to the waiting form with the typed input preserved."""
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    org = Organization.objects.filter(id=org_id, is_active=True).first()
    if org is None or not access.can(user, "farm.records.read", org):
        raise Http404
    detour = request.session.pop("form_detour", None)
    if not detour:
        return redirect("farm-crops")
    return _detour_redirect(detour, picked="")


def _detour_redirect(detour: dict, picked: str) -> HttpResponseRedirect:
    from urllib.parse import urlencode

    params = dict(detour["data"])
    params["pick"] = detour["pick"]
    if picked:
        params["picked"] = picked
    joiner = "&" if "?" in detour["target"] else "?"
    return redirect(f"{detour['target']}{joiner}{urlencode(params)}")


def _detour_return(request: HttpRequest, obj, kind: str) -> HttpResponseRedirect | None:
    """After a registry create/edit: return to the waiting form, record selected.

    Returns None when no detour of this kind is pending (plain registry use) so
    the caller falls back to its normal redirect. A pending detour for another
    kind (the user is mid-form on a different screen) is left untouched."""
    detour = request.session.get("form_detour")
    if not detour or detour.get("kind") != kind:
        return None
    request.session.pop("form_detour", None)
    value_attr = _DETOUR_TARGETS[kind][3]
    picked = str(getattr(obj, value_attr)) if value_attr else str(obj.pk)
    return _detour_redirect(detour, picked=picked)


def _detour_apply(request: HttpRequest, form) -> str:
    """Re-apply a returned detour to a form: typed values preserved and the
    picked record pre-selected. Returns the banner text ('' when not returning)."""
    fields = set(form.fields)
    preserved = {k: v for k, v in request.GET.items() if k in fields}
    if preserved:
        form.initial = {**form.initial, **preserved}
    pick = request.GET.get("pick", "")
    picked = request.GET.get("picked", "")
    if pick in fields and picked:
        form.initial[pick] = picked
        return "Done — back on your form: everything you typed is preserved and the new record is selected below."
    return ""
