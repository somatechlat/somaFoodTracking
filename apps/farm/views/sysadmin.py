# SPDX-License-Identifier: Apache-2.0
"""SYS ADMIN tenant wizard (WS-PROD): company-driven provisioning flow."""
from __future__ import annotations

from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect

from apps.core import access
from apps.directory.models import Organization
from apps.portal.console import (
    current_console_user as _current_user,
)
from apps.portal.console import (
    render_console as _render,
)

# --- SYS ADMIN tenant wizard (WS-PROD) --------------------------------------


def sysadmin_wizard_redirect(request: HttpRequest) -> HttpResponse:
    """Old URL — the company wizard lives in SomaNetworkCore now (DEC-L29)."""
    return redirect("core-wizard", permanent=True)


def sysadmin_wizard(request: HttpRequest) -> HttpResponse:
    """Tenant creation / re-edit wizard — the company-driven provisioning flow.

    RUC + company data (live SRI lookup) → industry → vertical details (multi-crop,
    cannabis license types, THC thresholds) → modules + features → users → save
    (provisioning runs). No dead ends: typed values survive every navigation and
    lookup detour; everything is editable after creation (the wizard reopens with
    the CURRENT values and re-provisions idempotently, audited).
    """
    from django.http import HttpResponse as _HttpResponse

    from apps.agri.crop_packs import CANNABIS_SEGMENTS, CROP_SYSTEMS
    from apps.core.features import FEATURE_MEANING
    from apps.core.provisioning import ProvisioningError, provision_company
    from apps.directory.capability import license_requirements
    from apps.directory.verticals import VERTICALS
    from apps.farm import wizard

    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    if not access.can(user, "platform.company.create"):
        return _HttpResponse("SYS ADMIN only — this wizard provisions whole tenants.", status=403)

    state = request.session.get(wizard.SESSION_KEY)
    if not isinstance(state, dict):
        state = wizard.empty_state()

    org_id = (request.GET.get("org") or "").strip()
    if org_id:
        org = Organization.objects.filter(id=org_id).first()
        if org is not None:
            state = wizard.state_from_org(org)  # reopen with the CURRENT values
            request.session[wizard.SESSION_KEY] = state

    error = ""
    report = None
    lookup_message = ""
    lookup_facts: list[tuple[str, str]] = []
    goto = "company"

    if request.method == "POST":
        goto = (request.POST.get("goto") or "company").strip() or "company"
        state = wizard.merge_post(state, request.POST)
        request.session[wizard.SESSION_KEY] = state
        action = (request.POST.get("action") or "").strip()
        if action == "lookup_ruc":
            state, lookup_message, lookup_facts = wizard.lookup_ruc(state)
            request.session[wizard.SESSION_KEY] = state
        elif (request.POST.get("save") or "").strip():
            try:
                spec = wizard.build_spec(state, actor=f"user:{user.username}")
                result = provision_company(spec)
            except (ProvisioningError, ValueError) as exc:
                error = str(exc)  # nothing provisioned — typed values stay below
            else:
                invite = result.invite
                report = {
                    "title": "PROVISIONED" if result.created else "RE-PROVISIONED (idempotent)",
                    "legal_name": result.organization.legal_name or result.organization.name,
                    "ruc": result.organization.ruc,
                    "tenant": f"{result.tenant.name} ({result.tenant.slug})",
                    "changes": list(result.changes),
                    "owner": result.owner.username if result.owner is not None else "",
                    "invite_mode": invite.mode if invite is not None else "",
                    "invite_detail": (
                        invite.detail
                        if invite is not None
                        else "no new user was created — no credential hand-off"
                    ),
                    "invite_error": invite.error if invite is not None else "",
                    "delivery_policy": (
                        "Credential delivery: real SMTP when SOMA_SMTP_* is configured; console "
                        "fallback when not (documented, OI-1); a configured-but-failing relay "
                        "FAILS CLOSED — success is never faked."
                    ),
                }
                state = wizard.state_from_org(result.organization)
                request.session[wizard.SESSION_KEY] = state

    segment_labels = {
        "hemp": "Hemp — fiber / grain / CBD chains (hmp_*)",
        "medicinal": "Medicinal — controlled environment (can_*)",
        "adult_use": "Adult-use — controlled environment (can_*)",
    }
    thc_defaults = {"hemp": "0.3", "medicinal": "1.0", "adult_use": "1.0"}
    ctx = {
        "user": user,
        "nav": "wizard",
        "goto": goto,
        "state": state,
        "verticals": VERTICALS,
        "crop_options": [
            {"key": key, "name": CROP_SYSTEMS[key].name}
            for key in wizard.WIZARD_CROPS
            if key in CROP_SYSTEMS
        ],
        "segment_options": [
            {
                "key": segment,
                "label": segment_labels.get(segment, segment),
                "checked": segment in (state.get("segments") or []),
            }
            for segment in CANNABIS_SEGMENTS
        ],
        "license_rows": wizard.license_rows(state),
        "thc_rows": [
            {
                "segment": segment,
                "label": segment_labels.get(segment, segment),
                "value": (state.get("thc") or {}).get(segment, ""),
                "default": thc_defaults.get(segment, ""),
            }
            for segment in CANNABIS_SEGMENTS
        ],
        "feature_rows": [
            {
                "key": key,
                "name": key.upper(),
                "meaning": FEATURE_MEANING[key],
                "enabled": bool((state.get("features") or {}).get(key)),
            }
            for key in wizard.WIZARD_FEATURES
        ],
        "capability_rows": license_requirements(crop_key="cannabis"),
        "lookup_message": lookup_message,
        "lookup_facts": lookup_facts,
        "error": error,
        "report": report,
    }
    return _render(request, "farm/sysadmin_wizard.html", ctx)
