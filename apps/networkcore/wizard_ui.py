# SPDX-License-Identifier: Apache-2.0
"""Inertia console — company provisioning wizard (SFT-38 flagship screen).

Thin Inertia/JSON handlers around the EXISTING domain services. Business logic
is reused, never duplicated:

* ``apps.farm.wizard`` — wizard state, the LIVE SRI lookup (``lookup_ruc``,
  honest degradation: nothing invented, nothing stored when the lookup cannot
  answer), ``build_spec`` (validation) and ``license_rows`` (the EXACT seven
  AM 003-2025 license types);
* ``apps.core.provisioning.provision_company`` — the ONE write path
  (idempotent create / re-provision, audited).

Routes (``apps/networkcore/urls.py``):
* ``GET  /core/wizard``        — the Inertia page (``CoreWizard``) with the
  wizard options (verticals, crop systems, cannabis segments, licenses,
  feature modules, capability gates) and the initial state (blank, or the
  CURRENT provisioned values with ``?org=<id>`` — the reopen path).
* ``POST /core/wizard/lookup`` — live SRI lookup for a typed RUC.
* ``POST /core/wizard/save``   — validate + provision via the domain service.

Honest-data invariant (SFT-32 §7.3): ``sri_status`` / ``taxpayer_type`` are
VERIFIED fields. They are never taken from the client payload — the save
handler re-runs the live domain lookup and records only what the SRI actually
returned (or nothing at all when it cannot answer).

RBAC (R-3): ``platform.company.create`` for the wizard + lookup,
``platform.company.edit`` for re-provisioning an existing company — both
SYS ADMIN only in the access matrix.
"""
from __future__ import annotations

import json
from typing import Any

from django.http import HttpRequest, HttpResponse, HttpResponseBadRequest, JsonResponse

from apps.networkcore import views
from apps.networkcore.inertia import console_render

# Stable keys for the live-verified SRI facts, matching the fixed row order of
# apps.farm.wizard.lookup_ruc (labels are localized in the Vue catalog).
FACT_KEYS: tuple[str, ...] = (
    "legalName",
    "taxpayerStatus",
    "taxpayerType",
    "economicActivity",
    "address",
)

#: Regulatory THC threshold defaults per cannabis segment, as in the legacy
#: wizard (apps/farm/views.sysadmin_wizard) — suggested values, never invented.
THC_DEFAULTS: dict[str, str] = {"hemp": "0.3", "medicinal": "1.0", "adult_use": "1.0"}


def _json_body(request: HttpRequest) -> dict[str, Any]:
    """The JSON request body as a dict (400 on anything else)."""
    if request.content_type != "application/json":
        return {}
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _state_from_payload(payload: object) -> dict:
    """Normalize a client state payload onto the domain state shape.

    Boundary normalization only (types/shape) — no business rules here. The
    VERIFIED fields (``sri_status`` / ``taxpayer_type``) are deliberately left
    at their empty defaults; see the module docstring."""
    from apps.farm.wizard import empty_state

    state = empty_state()
    if not isinstance(payload, dict):
        return state
    for key in (
        "ruc",
        "legal_name",
        "erp_ref",
        "industry",
        "owner_username",
        "owner_email",
        "org_id",
    ):
        value = payload.get(key)
        if isinstance(value, str):
            state[key] = value.strip()
    for key in ("secondary_verticals", "crops", "segments"):
        value = payload.get(key)
        if isinstance(value, list):
            state[key] = [item for item in value if isinstance(item, str) and item]
    licenses = payload.get("licenses")
    if isinstance(licenses, dict):
        for code, row in licenses.items():
            if code in state["licenses"] and isinstance(row, dict):
                state["licenses"][code] = {
                    field: str(row.get(field) or "").strip()
                    for field in ("number", "issuer", "issued_on", "expires_on")
                }
    thc = payload.get("thc")
    if isinstance(thc, dict):
        for segment in state["thc"]:
            if segment in thc:
                state["thc"][segment] = str(thc.get(segment) or "").strip()
    features = payload.get("features")
    if isinstance(features, dict):
        for key in state["features"]:
            if key in features:
                state["features"][key] = bool(features.get(key))
    return state


def _options(state: dict) -> dict[str, Any]:
    """The wizard option catalogs — all real domain data, no invented rows."""
    from apps.agri.crop_packs import CANNABIS_SEGMENTS, CROP_SYSTEMS
    from apps.directory.capability import license_requirements
    from apps.directory.license_catalog import LICENSE_TYPE_BY_CODE
    from apps.directory.verticals import VERTICALS
    from apps.farm.wizard import WIZARD_CROPS, WIZARD_FEATURES, license_rows

    licenses = []
    for row in license_rows(state):
        spec = LICENSE_TYPE_BY_CODE[row["code"]]
        licenses.append(
            {
                "code": row["code"],
                "regulationNumber": spec.number,
                "name": row["name"],
                "conditions": row["conditions"],
                "number": row.get("number", ""),
                "issuer": row.get("issuer", ""),
                "issuedOn": row.get("issued_on", ""),
                "expiresOn": row.get("expires_on", ""),
            }
        )
    return {
        "verticals": [{"key": v.key, "name": v.name, "code": v.code} for v in VERTICALS],
        "crops": [
            {"key": key, "name": CROP_SYSTEMS[key].name}
            for key in WIZARD_CROPS
            if key in CROP_SYSTEMS
        ],
        "segments": [
            {"key": segment, "thcDefault": THC_DEFAULTS.get(segment, "")}
            for segment in CANNABIS_SEGMENTS
        ],
        "licenses": licenses,
        "features": list(WIZARD_FEATURES),
        "capabilities": [
            {"operation": req.operation, "required": list(req.required)}
            for req in license_requirements(crop_key="cannabis")
        ],
    }


def _verify_sri(state: dict) -> dict:
    """Re-verify the SRI facts through the domain lookup before provisioning.

    Client-claimed ``sri_status`` / ``taxpayer_type`` are dropped first — only
    what the LIVE lookup returns is recorded (nothing invented when the lookup
    cannot answer). On a re-provision where the lookup cannot answer, the
    RECORDED values of the server-side row are carried over (an edit must not
    erase recorded verification — apps/farm/wizard state_from_org contract)."""
    from apps.directory.models import Organization
    from apps.farm.wizard import lookup_ruc

    state["sri_status"] = ""
    state["taxpayer_type"] = ""
    state, _message, _facts = lookup_ruc(state)  # stores verified status/type when it can answer
    if not state["sri_status"] and state.get("org_id"):
        org = Organization.objects.filter(id=state["org_id"]).first()
        if org is not None:
            state["sri_status"] = org.sri_status or ""
            state["taxpayer_type"] = org.taxpayer_type or ""
    return state


def _report(result) -> dict[str, Any]:
    """The provision report as structured data (labels localized client-side)."""
    invite = result.invite
    return {
        "created": result.created,
        "legalName": result.organization.legal_name or result.organization.name,
        "ruc": result.organization.ruc,
        "tenant": {"name": result.tenant.name, "slug": result.tenant.slug},
        "changes": list(result.changes),
        "owner": result.owner.username if result.owner is not None else "",
        "invite": (
            {
                "mode": invite.mode,
                "detail": invite.detail,
                "to": invite.to,
                "error": invite.error,
            }
            if invite is not None
            else None
        ),
    }


def core_wizard(request: HttpRequest) -> HttpResponse:
    """GET — the Inertia wizard page with its option catalogs and state."""
    user = views._require(request, "platform.company.create")
    if isinstance(user, HttpResponse):
        return user
    from apps.directory.models import Organization
    from apps.farm.wizard import empty_state, state_from_org

    state = empty_state()
    org_id = (request.GET.get("org") or "").strip()
    if org_id:
        org = Organization.objects.filter(id=org_id).first()
        if org is not None:
            editor = views._require(request, "platform.company.edit")
            if isinstance(editor, HttpResponse):
                return editor
            state = state_from_org(org)  # reopen with the CURRENT values
    return console_render(
        request,
        "CoreWizard",
        {"state": state, "orgId": state.get("org_id", ""), "options": _options(state)},
    )


def core_wizard_lookup(request: HttpRequest) -> HttpResponse:
    """POST — live SRI lookup for the typed RUC (honest degradation).

    Returns ``status``: ``ok`` (live-verified facts), ``invalid`` (structurally
    invalid RUC) or ``unavailable`` (the SRI cannot answer — nothing invented,
    typed values stay exactly as typed)."""
    user = views._require(request, "platform.company.create")
    if isinstance(user, HttpResponse):
        return user
    if request.method != "POST":
        return HttpResponseBadRequest("POST only")
    from apps.directory.sri import validate_identification
    from apps.farm.wizard import lookup_ruc

    state = _state_from_payload(_json_body(request).get("state"))
    state, message, facts = lookup_ruc(state)
    if facts:
        status = "ok"
    else:
        validation = validate_identification((state.get("ruc") or "").strip())
        status = (
            "invalid" if (not validation.valid or validation.id_type != "ruc") else "unavailable"
        )
    return JsonResponse(
        {
            "ok": True,
            "status": status,
            "detail": message,  # domain diagnostic (exception/validation text)
            "facts": [
                {"key": key, "value": value}
                for key, (_label, value) in zip(FACT_KEYS, facts, strict=False)
            ],
            "state": state,
        }
    )


def core_wizard_save(request: HttpRequest) -> HttpResponse:
    """POST — validate the wizard state and provision via the domain service.

    Success returns the structured provision report; validation/provisioning
    errors return ``ok: false`` with the domain diagnostics (nothing is
    provisioned — typed values stay client-side)."""
    if request.method != "POST":
        return HttpResponseBadRequest("POST only")
    payload = _json_body(request)
    state = _state_from_payload(payload.get("state"))
    action = "platform.company.edit" if state.get("org_id") else "platform.company.create"
    user = views._require(request, action)
    if isinstance(user, HttpResponse):
        return user
    from apps.core.provisioning import ProvisioningError, provision_company
    from apps.farm.wizard import build_spec, state_from_org

    state = _verify_sri(state)
    try:
        spec = build_spec(state, actor=f"user:{user.username}")
        result = provision_company(spec)
    except (ProvisioningError, ValueError) as exc:
        return JsonResponse({"ok": False, "errors": [{"message": str(exc)}]})
    return JsonResponse(
        {
            "ok": True,
            "report": _report(result),
            "state": state_from_org(result.organization),  # keep editing after save
        }
    )
