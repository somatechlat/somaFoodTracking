# SPDX-License-Identifier: Apache-2.0
"""THC thresholds per cannabis segment (docs/32 SCR-SFT-15 · CAN-F5 family).

Frozen LAB contract: a result conforms **iff ``value < limit``** — a strict
comparison (equal to the limit does NOT conform), exactly as the Odoo lab
contract enforces it (`apps/odoo_bridge/lab.py::value_conforms`, read-only
seam). Thresholds are CONFIGURABLE parameters per segment, never hard-coded
into decision logic (docs/31 §10.2 rule 2).

Defaults follow the researched Ecuador rule (regulation & lab research
2026-12-08): hemp < 0.3 % THC (ARCSA processed-food ceiling used as the hemp
product default), adult-use/medicinal configurable up to the legal dry-weight
boundary **< 1 %** — values above 1.0 are refused (the platform never
authorizes psychoactive material).
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from apps.agri.crop_packs import CANNABIS_SEGMENTS
from apps.agri.models import SegmentThcLimit

#: Ecuador dry-weight legal boundary: non-psychoactive means THC < 1 %.
THC_ECUADOR_MAX = Decimal("1.0")

#: Segment defaults (overridable per tenant, validated against THC_ECUADOR_MAX).
DEFAULT_THC_LIMITS: dict[str, Decimal] = {
    "hemp": Decimal("0.3"),
    "medicinal": Decimal("1.0"),
    "adult_use": Decimal("1.0"),
}


def _decimal(value: Decimal | float | str) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"not a number: {value!r}") from exc


def thc_conforms(value: Decimal | float | str, limit: Decimal | float | str) -> bool:
    """Strict LAB contract: conforms iff ``value < limit`` (never <=)."""
    return _decimal(value) < _decimal(limit)


def thc_limit_for(tenant, segment: str) -> Decimal:
    """The tenant's configured limit for a segment (row override, else default)."""
    if segment not in DEFAULT_THC_LIMITS:
        raise ValueError(f"unknown cannabis segment: {segment!r}")
    row = SegmentThcLimit.objects.filter(tenant=tenant, segment=segment).first()
    return row.limit if row is not None else DEFAULT_THC_LIMITS[segment]


def configure_thc_limit(
    tenant, segment: str, limit: Decimal | float | str, *, actor: str = ""
) -> SegmentThcLimit:
    """Set a segment's THC limit for one tenant (audited, validated).

    Raises ValueError for an unknown segment or a limit outside (0, 1.0] —
    the Ecuador rule caps every segment at the dry-weight boundary."""
    if segment not in CANNABIS_SEGMENTS:
        raise ValueError(f"unknown cannabis segment: {segment!r}")
    value = _decimal(limit)
    if not (Decimal(0) < value <= THC_ECUADOR_MAX):
        raise ValueError(
            f"THC limit {value} out of range: must be > 0 and <= {THC_ECUADOR_MAX} "
            "(Ecuador rule: non-psychoactive material is THC < 1% dry weight)"
        )
    row, _created = SegmentThcLimit.objects.update_or_create(
        tenant=tenant, segment=segment, defaults={"limit": value, "updated_by": actor}
    )
    from apps.core.models import AuditLog

    AuditLog.objects.create(
        tenant=tenant,
        actor=actor,
        action="thc_limit.configure",
        target=f"segment:{segment}",
        payload={"segment": segment, "limit": str(value), "actor": actor},
    )
    return row
