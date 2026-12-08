# SPDX-License-Identifier: Apache-2.0
"""Event envelope + validation rules (SFT-06 §2/§5, FR-SFT-01..06).

The envelope is the canonical capture document (schema: schemas/event-envelope.json).
Validation returns structured errors/warnings; the application layer raises
`EventValidationError` mapping to RFC 9457 problem+json (SFT-07 §5).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from .catalog import CONSERVATION_CTE_TYPES, CTE_TYPES

# --- event lifecycle states (SFT-06 §2) -------------------------------------
STATUS_ACCEPTED = "accepted"
STATUS_VALIDATED = "validated"
STATUS_RECORDED = "recorded"  # hash-chained in the Postgres baseline
STATUS_ANCHORED = "anchored"  # Fabric anchor transaction submitted
STATUS_CONFIRMED = "confirmed"  # anchor confirmed / min confirmations
STATUS_REJECTED = "rejected"
STATUS_QUARANTINED = "quarantined"  # arrived late beyond skew (FR-SFT-04)
EVENT_STATUSES = (
    STATUS_ACCEPTED,
    STATUS_VALIDATED,
    STATUS_RECORDED,
    STATUS_ANCHORED,
    STATUS_CONFIRMED,
    STATUS_REJECTED,
    STATUS_QUARANTINED,
)

# --- validation outcomes ----------------------------------------------------
CODE_UNKNOWN_CTE = "unknown_cte_type"
CODE_MISSING_KDE = "missing_kde"
CODE_INVALID_TIMESTAMP = "invalid_timestamp"
CODE_FUTURE_TIMESTAMP = "future_timestamp"
CODE_LATE_EVENT = "late_event"
CODE_QTY_IMBALANCE = "quantity_imbalance"
CODE_QTY_NEGATIVE = "negative_quantity"
CODE_MISSING_REF = "missing_lot_reference"


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    message: str
    field: str = ""


@dataclass(frozen=True)
class ValidationResult:
    errors: tuple[ValidationIssue, ...] = ()
    warnings: tuple[ValidationIssue, ...] = ()

    @property
    def ok(self) -> bool:
        return not self.errors

    def merged(self, other: ValidationResult) -> ValidationResult:
        return ValidationResult(
            errors=self.errors + other.errors,
            warnings=self.warnings + other.warnings,
        )


@dataclass(frozen=True)
class EventEnvelope:
    """One Critical Tracking Event with its Key Data Elements."""

    tenant_slug: str
    cte_type: str
    occurred_at: str  # ISO-8601 UTC
    kdes: dict[str, Any] = field(default_factory=dict)
    inputs: tuple[dict[str, Any], ...] = ()
    outputs: tuple[dict[str, Any], ...] = ()
    source: dict[str, Any] = field(default_factory=dict)
    external_ref: str = ""
    correlation_id: str = ""

    def parse_occurred_at(self) -> datetime | None:
        try:
            value = datetime.fromisoformat(self.occurred_at)
        except (ValueError, AttributeError):
            return None
        return value if value.tzinfo else value.replace(tzinfo=UTC)


def validate_envelope(
    envelope: EventEnvelope,
    *,
    now: datetime | None = None,
    late_skew_hours: float = 72.0,
    tolerance_pct: float = 0.5,
) -> ValidationResult:
    """Baseline domain validation — packs/tenants may add stricter rules (FR-SFT-02)."""
    errors: list[ValidationIssue] = []
    warnings: list[ValidationIssue] = []

    cte = CTE_TYPES.get(envelope.cte_type)
    if cte is None:
        errors.append(
            ValidationIssue(
                CODE_UNKNOWN_CTE, f"Unknown CTE type '{envelope.cte_type}'.", "cte_type"
            )
        )
    else:
        for kde in cte.required_kdes:
            value = envelope.kdes.get(kde)
            if value is None or (isinstance(value, str) and not value.strip()):
                errors.append(
                    ValidationIssue(
                        CODE_MISSING_KDE,
                        f"KDE '{kde}' is required for CTE '{cte.name}'.",
                        f"kdes.{kde}",
                    )
                )

    occurred = envelope.parse_occurred_at()
    if occurred is None:
        errors.append(
            ValidationIssue(CODE_INVALID_TIMESTAMP, "occurred_at must be ISO-8601.", "occurred_at")
        )
    else:
        now = now or datetime.now(UTC)
        if occurred > now:
            errors.append(
                ValidationIssue(
                    CODE_FUTURE_TIMESTAMP, "occurred_at cannot be in the future.", "occurred_at"
                )
            )
        elif (now - occurred).total_seconds() > late_skew_hours * 3600:
            warnings.append(
                ValidationIssue(
                    CODE_LATE_EVENT,
                    f"Event older than {late_skew_hours:.0f}h skew — flagged for review (FR-SFT-04).",
                    "occurred_at",
                )
            )

    for side in ("inputs", "outputs"):
        for idx, lot in enumerate(getattr(envelope, side)):
            if not str(lot.get("lot_ref", "")).strip():
                errors.append(
                    ValidationIssue(
                        CODE_MISSING_REF,
                        "lot_ref is required on every lot.",
                        f"{side}.{idx}.lot_ref",
                    )
                )
            qty = lot.get("qty")
            if isinstance(qty, (int, float)) and qty < 0:
                errors.append(
                    ValidationIssue(
                        CODE_QTY_NEGATIVE, "Quantity cannot be negative.", f"{side}.{idx}.qty"
                    )
                )

    if (
        cte is not None
        and cte.name in CONSERVATION_CTE_TYPES
        and envelope.inputs
        and envelope.outputs
    ):
        in_total = _total_qty(envelope.inputs)
        out_total = _total_qty(envelope.outputs)
        if in_total > 0:
            drift_pct = abs(in_total - out_total) / in_total * 100
            if drift_pct > tolerance_pct:
                errors.append(
                    ValidationIssue(
                        CODE_QTY_IMBALANCE,
                        f"Transformation quantities out of tolerance: in={in_total} "
                        f"out={out_total} (drift {drift_pct:.2f}% > {tolerance_pct}%).",
                        "outputs",
                    )
                )

    return ValidationResult(errors=tuple(errors), warnings=tuple(warnings))


def _total_qty(lots: tuple[dict[str, Any], ...] | list[dict[str, Any]]) -> float:
    return sum(float(l.get("qty") or 0) for l in lots)
