# SPDX-License-Identifier: Apache-2.0
"""Capability gate — license-driven operation gating (docs/31 §10.2, CAN-F1).

The gate answers one question per (tenant, operation, crop): **may this company
perform this operation right now?** The answer comes from the data-driven
requirement matrix (`LicenseRequirement`, seeded from the frozen AM 003-2025
catalog) and the tenant's active licenses.

Gate mechanics (docs/31 §10.2 rules 1-5), normative:
1. Enforced at the COMMAND/DOMAIN layer with an explicit "license required
   (Lic. N)" reason — API, console, mobile and AI actions are all covered. UI
   hiding is a courtesy, never the control.
2. Requirements are DATA, never hard-coded branches on crops or stages.
3. Segments/minimum areas are recorded as license attributes.
4. License changes take effect immediately for NEW events and never
   retro-delete history.
5. Every gated event carries the license reference that unlocked it.

Non-cannabis crops have ZERO requirements (docs/31 §10.1). Fail-closed: an
unknown operation under the cannabis scope is refused.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from apps.agri.crop_packs import crop_scope
from apps.core.models import AuditLog, Tenant
from apps.directory.license_catalog import GATE_MATRIX, Requirement, license_label
from apps.directory.models import License, LicenseRequirement, Organization

FOOD_SCOPE = "food"
CANNABIS_SCOPE = "cannabis"


class LicenseRequiredError(PermissionError):
    """The operation is gated and no acceptable license is held (audited)."""


@dataclass(frozen=True)
class GateDecision:
    """Outcome of one gate evaluation — explainable, never a bare boolean."""

    operation: str
    crop_key: str
    allowed: bool
    reason: str = ""
    required: tuple[str, ...] = field(default_factory=tuple)
    unlocked_by: tuple[str, ...] = field(default_factory=tuple)
    license_refs: tuple[str, ...] = field(default_factory=tuple)


def _scope_for(crop_key: str) -> str:
    return CANNABIS_SCOPE if crop_scope(crop_key) == CANNABIS_SCOPE else FOOD_SCOPE


def _required_codes(operation: str, scope: str) -> tuple[str, ...]:
    """Requirement rows for (operation, scope) — DATA first.

    Falls back to the frozen catalog when the table has no rows for a known
    operation (fail-closed: the gate never opens by data loss), and returns ()
    for operations outside the matrix."""
    rows = tuple(
        LicenseRequirement.objects.filter(operation=operation, crop_scope=scope).order_by(
            "license_type__number"
        )
    )
    if rows:
        return tuple(row.license_type.code for row in rows)
    if scope == CANNABIS_SCOPE:
        return GATE_MATRIX.get(operation, ())
    return ()


def _required_all(scope: str) -> list[Requirement]:
    """Every requirement row of one scope (the crop's capability matrix)."""
    if scope != CANNABIS_SCOPE:
        return []
    operations = sorted(
        set(GATE_MATRIX)
        | set(
            LicenseRequirement.objects.filter(crop_scope=scope).values_list("operation", flat=True)
        )
    )
    requirements = []
    for operation in operations:
        codes = _required_codes(operation, scope)
        if codes:
            requirements.append(Requirement(operation=operation, required=codes))
    return requirements


def license_requirements(*, crop_key: str) -> list[Requirement]:
    """Capability requirements of one crop key — [] for every non-cannabis crop
    (docs/31 §10.1: no permissions beyond RBAC)."""
    return _required_all(_scope_for(crop_key))


def _tenant_ruc(tenant: Tenant | None, organization: Organization | None) -> str:
    if organization is not None and organization.ruc:
        return organization.ruc
    if tenant is not None:
        found = (
            Organization.objects.filter(tenant=tenant).exclude(ruc="").values_list("ruc", flat=True)
        )
        for ruc in found:
            return ruc
    return ""


def _active_held_codes(tenant: Tenant | None, codes: tuple[str, ...]) -> tuple[str, ...]:
    """Codes of the tenant's ACTIVE, UNEXPIRED licenses among ``codes``."""
    if tenant is None or not codes:
        return ()
    today = date.today()
    held = []
    rows = License.objects.filter(tenant=tenant, license_type__in=codes, is_active=True)
    for row in rows:
        if row.expires_on is not None and row.expires_on < today:
            continue  # expired licenses unlock nothing (rule 4: new events only)
        held.append(row.license_type)
    return tuple(code for code in codes if code in held)


def capability_gate(
    tenant: Tenant | None,
    operation: str,
    *,
    crop_key: str = "",
    audit: bool = True,
    organization: Organization | None = None,
) -> GateDecision:
    """Evaluate one (tenant, operation, crop) — the real domain function.

    Returns the decision (allowed + why + which licenses unlocked it). With
    ``audit=True`` a REFUSAL is recorded in the audit trail with the RUC scope —
    allowed passes are audited by the event that follows, not here.
    """
    scope = _scope_for(crop_key)
    if not operation:
        return GateDecision(operation=operation, crop_key=crop_key, allowed=True)
    if scope != CANNABIS_SCOPE:
        return GateDecision(operation=operation, crop_key=crop_key, allowed=True)
    codes = _required_codes(operation, scope)
    if not codes:
        # Fail-closed (rule 1): a cannabis operation outside the known matrix is
        # never silently allowed.
        reason = (
            f"operation '{operation}' has no license-requirement configuration "
            "(fail-closed: refused under the cannabis scope)"
        )
        if audit:
            _audit_refusal(tenant, operation, crop_key, reason, (), organization)
        return GateDecision(operation=operation, crop_key=crop_key, allowed=False, reason=reason)
    unlocked = _active_held_codes(tenant, codes)
    labels = tuple(license_label(code) for code in codes)
    if unlocked:
        refs = tuple(
            f"{row.license_type}:{row.number}"
            for row in License.objects.filter(
                tenant=tenant, license_type__in=unlocked, is_active=True
            )
        )
        return GateDecision(
            operation=operation,
            crop_key=crop_key,
            allowed=True,
            required=codes,
            unlocked_by=unlocked,
            license_refs=refs,
        )
    reason = (
        f"license required ({', '.join(labels)}) for operation '{operation}' "
        f"on crop '{crop_key}' (AM 003-2025)"
    )
    if audit:
        _audit_refusal(tenant, operation, crop_key, reason, labels, organization)
    return GateDecision(
        operation=operation, crop_key=crop_key, allowed=False, reason=reason, required=codes
    )


def _audit_refusal(
    tenant: Tenant | None,
    operation: str,
    crop_key: str,
    reason: str,
    labels: tuple[str, ...],
    organization: Organization | None,
) -> None:
    if tenant is None:
        return
    AuditLog.objects.create(
        tenant=tenant,
        actor="",
        action="capability_gate.refused",
        target=f"operation:{operation}",
        payload={
            "operation": operation,
            "crop_key": crop_key,
            "required": list(labels),
            "reason": reason,
            "ruc": _tenant_ruc(tenant, organization),
        },
    )


def require_capability(
    tenant: Tenant | None,
    operation: str,
    *,
    crop_key: str = "",
    organization: Organization | None = None,
    actor: str = "",
) -> GateDecision:
    """Command-layer enforcement point: allow, or raise LicenseRequiredError
    with the explicit "license required (Lic. N)" reason (audited refusal)."""
    decision = capability_gate(
        tenant, operation, crop_key=crop_key, audit=True, organization=organization
    )
    if not decision.allowed:
        raise LicenseRequiredError(decision.reason)
    return decision
