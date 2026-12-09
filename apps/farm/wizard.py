# SPDX-License-Identifier: Apache-2.0
"""SYS ADMIN tenant wizard — state, honest RUC lookup, spec building (WS-PROD).

The wizard flow (docs/32 SCR-SFT-16 §4 + docs/31 §1.6 "wizard order", DEC-6):
RUC + company data (live SRI/Odoo lookup) → industry → vertical details
(multi-crop, cannabis license types, THC thresholds) → modules + FEATURES →
users → save (provisioning runs).

Repo law — no dead ends: every POST stashes the typed values into the session
and the wizard re-renders with them; navigation and lookup detours never eat
input. Everything is editable after creation: the wizard reopens with the
CURRENT values and re-provisions idempotently (audited, history never deleted).

Real-data honesty (SFT-32 §7.3): the SRI lookup is LIVE; when it cannot answer,
the wizard says "SRI lookup unavailable" and stores NOTHING invented.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation

from apps.agri.crop_packs import CANNABIS_SEGMENTS, CROP_SYSTEMS
from apps.agri.models import SegmentThcLimit, TenantCrop
from apps.core.provisioning import (
    CompanyProvisionSpec,
    CropSpec,
    LicenseSpec,
    OwnerSpec,
    ThcSpec,
)
from apps.directory.license_catalog import LICENSE_TYPES
from apps.directory.models import License, Organization
from apps.directory.sri import SriLookupError, SriUnavailable, lookup_taxpayer

SESSION_KEY = "sysadmin_wizard"

#: The wizard's selectable crop systems (multi-crop). `generic` is declared per
#: crop season with operator stages (FR-SFT-140) and is provisioned via the
#: management command / crop form, not here.
WIZARD_CROPS: tuple[str, ...] = ("banana", "coffee", "cacao", "cannabis")

WIZARD_FEATURES: tuple[str, ...] = ("pos", "logistics", "labs", "cannabis", "market")


def empty_state() -> dict:
    """Blank wizard state — every field the form collects."""
    return {
        "ruc": "",
        "legal_name": "",
        "erp_ref": "",
        "industry": "agriculture",
        "secondary_verticals": [],
        "sri_status": "",
        "taxpayer_type": "",
        "crops": [],
        "segments": [],
        "licenses": {
            spec.code: {"number": "", "issuer": "", "issued_on": "", "expires_on": ""}
            for spec in LICENSE_TYPES
        },
        "thc": {segment: "" for segment in CANNABIS_SEGMENTS},
        "features": {key: False for key in WIZARD_FEATURES},
        "owner_username": "",
        "owner_email": "",
        "org_id": "",
    }


def merge_post(state: dict, post) -> dict:
    """Fold one POST into the state (typed values ALWAYS survive)."""
    for key in ("ruc", "legal_name", "erp_ref", "industry", "owner_username", "owner_email"):
        if key in post:
            state[key] = (post.get(key) or "").strip()
    for key in ("secondary_verticals", "crops", "segments"):
        if key in post:
            state[key] = [v for v in post.getlist(key) if v]
    for spec in LICENSE_TYPES:
        row = dict(state["licenses"].get(spec.code) or {})
        for field in ("number", "issuer", "issued_on", "expires_on"):
            name = f"{spec.code}_{field}"
            if name in post:
                row[field] = (post.get(name) or "").strip()
        state["licenses"][spec.code] = row
    for segment in CANNABIS_SEGMENTS:
        name = f"thc_{segment}"
        if name in post:
            state["thc"][segment] = (post.get(name) or "").strip()
    for key in WIZARD_FEATURES:
        name = f"feature_{key}"
        if name in post:
            state["features"][key] = bool(post.get(name))
    return state


def state_from_org(org: Organization) -> dict:
    """The CURRENT provisioned values of one company — the reopen path (gap 8)."""
    state = empty_state()
    tenant = org.tenant
    state.update(
        {
            "ruc": org.ruc,
            "legal_name": org.legal_name or org.name,
            "erp_ref": org.erp_ref,
            "industry": tenant.primary_vertical,
            "secondary_verticals": list(tenant.secondary_verticals or []),
            "sri_status": org.sri_status,
            "taxpayer_type": org.taxpayer_type,
            "org_id": org.id,
        }
    )
    rows = TenantCrop.objects.filter(tenant=tenant, is_active=True)
    state["crops"] = sorted({row.crop_key for row in rows if row.crop_key in WIZARD_CROPS})
    state["segments"] = sorted(
        {row.segment for row in rows if row.crop_key == "cannabis" and row.segment}
    )
    for lic in License.objects.filter(tenant=tenant, organization=org, is_active=True):
        if lic.license_type in state["licenses"]:
            state["licenses"][lic.license_type] = {
                "number": lic.number,
                "issuer": lic.issuer,
                "issued_on": lic.issued_on.isoformat() if lic.issued_on else "",
                "expires_on": lic.expires_on.isoformat() if lic.expires_on else "",
            }
    for row in SegmentThcLimit.objects.filter(tenant=tenant):
        state["thc"][row.segment] = str(row.limit)
    from apps.core.models import TenantFeature

    for row in TenantFeature.objects.filter(tenant=tenant):
        if row.feature in state["features"]:
            state["features"][row.feature] = row.enabled
    from apps.farm.models import FarmMembership

    membership = (
        FarmMembership.objects.filter(organization=org, role=FarmMembership.ROLE_OWNER)
        .order_by("created_at")
        .first()
    )
    if membership is not None:
        state["owner_username"] = membership.user.username
        state["owner_email"] = membership.user.email
    return state


def lookup_ruc(state: dict) -> tuple[dict, str, list[tuple[str, str]]]:
    """LIVE SRI lookup for the typed RUC — honest degradation.

    Returns (state, status_message, verified_facts). On unavailability NOTHING
    is invented and nothing is stored: the typed values stay exactly as typed
    and the message says the lookup is unavailable."""
    from apps.directory.sri import validate_identification

    facts: list[tuple[str, str]] = []
    ruc = (state.get("ruc") or "").strip()
    validation = validate_identification(ruc)
    if not validation.valid or validation.id_type != "ruc":
        message = (
            "SRI lookup unavailable — the RUC is structurally invalid "
            f"({'; '.join(validation.errors) or 'not a 13-digit RUC'}). "
            "Company data stays exactly as typed; nothing is invented."
        )
        return state, message, facts
    try:
        info = lookup_taxpayer(ruc)
    except (SriUnavailable, SriLookupError) as exc:
        message = (
            "SRI lookup unavailable — company data stays exactly as typed "
            f"(nothing invented): {exc}"
        )
        return state, message, facts
    # Live-verified facts only — shown AND stored as verified (never guessed).
    facts = [
        ("Legal name (SRI)", info.legal_name),
        ("Taxpayer status", info.estado),
        ("Taxpayer type", info.tipo_contribuyente),
        ("Economic activity", info.actividad_economica),
        ("Address", info.direccion),
    ]
    state["sri_status"] = info.estado
    state["taxpayer_type"] = info.tipo_contribuyente
    if info.legal_name and not state.get("legal_name"):
        state["legal_name"] = info.legal_name
    message = f"SRI lookup OK — verified live from the SRI ({info.source})."
    return state, message, facts


def _parse_date(value: str, label: str) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"invalid date for {label}: {value!r} (use YYYY-MM-DD)") from exc


def build_spec(state: dict, *, actor: str) -> CompanyProvisionSpec:
    """Turn wizard state into the provisioning spec (raises on bad input)."""
    crops: list[CropSpec] = []
    for key in state.get("crops", []):
        if key not in CROP_SYSTEMS:
            raise ValueError(f"unknown crop system {key!r}")
        if key == "cannabis":
            segments = state.get("segments") or ["hemp"]
            crops.extend(CropSpec("cannabis", segment=segment) for segment in segments)
        else:
            crops.append(CropSpec(key))
    licenses: list[LicenseSpec] = []
    for spec in LICENSE_TYPES:
        row = state["licenses"].get(spec.code) or {}
        number = (row.get("number") or "").strip()
        if not number:
            continue
        licenses.append(
            LicenseSpec(
                license_type=spec.code,
                number=number,
                issuer=(row.get("issuer") or "").strip(),
                issued_on=_parse_date(row.get("issued_on", ""), f"{spec.code} issued_on"),
                expires_on=_parse_date(row.get("expires_on", ""), f"{spec.code} expires_on"),
            )
        )
    thc: list[ThcSpec] = []
    for segment in CANNABIS_SEGMENTS:
        raw = (state["thc"].get(segment) or "").strip()
        if not raw:
            continue
        try:
            thc.append(ThcSpec(segment=segment, limit=Decimal(raw)))
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(f"invalid THC threshold for {segment}: {raw!r}") from exc
    owner = None
    if (state.get("owner_username") or "").strip():
        owner = OwnerSpec(
            username=state["owner_username"].strip(),
            email=(state.get("owner_email") or "").strip(),
        )
    return CompanyProvisionSpec(
        ruc=(state.get("ruc") or "").strip(),
        legal_name=(state.get("legal_name") or "").strip(),
        industry=(state.get("industry") or "agriculture").strip(),
        secondary_verticals=tuple(state.get("secondary_verticals") or []),
        erp_ref=(state.get("erp_ref") or "").strip(),
        crops=tuple(crops),
        licenses=tuple(licenses),
        features=dict(state.get("features") or {}),
        thc_thresholds=tuple(thc),
        owner=owner,
        actor=actor,
        sri_status=(state.get("sri_status") or "").strip(),
        taxpayer_type=(state.get("taxpayer_type") or "").strip(),
    )


def license_rows(state: dict) -> list[dict]:
    """The seven AM 003-2025 license types + their typed per-license fields."""
    return [
        {
            "code": spec.code,
            "label": f"Lic. {spec.number}",
            "name": spec.name,
            "conditions": spec.conditions,
            **(state["licenses"].get(spec.code) or {}),
        }
        for spec in LICENSE_TYPES
    ]
