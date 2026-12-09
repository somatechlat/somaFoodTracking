# SPDX-License-Identifier: Apache-2.0
"""Shared local legal checks (RCV Art. 15, Res. NAC-DGERCGC25-00000017).

Structural split of the former single ``apps.odoo_bridge.finance`` module
(REQ-QUAL-04): behavior unchanged — local legal validation runs BEFORE the
wire, exactly as in the frozen MCP tool contract.
"""
from __future__ import annotations

import datetime
import unicodedata
from typing import Any

from apps.odoo_bridge.finance.constants import (
    ANNULMENT_DAY_DEFAULT,
    CF_RUC_DEFAULT,
    NC_LEGAL_REASONS,
)

# --- shared legal checks ----------------------------------------------------


def _is_consumidor_final(vat: str | None) -> bool:
    return (vat or "").strip() == CF_RUC_DEFAULT


def _estimate_lines_total(lines: list[dict[str, Any]]) -> float:
    total = 0.0
    for line in lines:
        total += float(line.get("quantity", 1) or 1) * float(line.get("unit_price", 0) or 0)
    return total


def _annulment_ok(issued_date: datetime.date | None) -> tuple[bool, str | None, str | None]:
    """Day-7-of-next-month annulment window (Res. ...25-00000017).

    Returns (allowed, deadline_iso, reason).  The window applies ONLY to the
    ``annulment`` cause; returns and discounts have no time limit (the old
    12-month rule was eliminated in Aug 2025).
    """
    if issued_date is None:
        return False, None, "voucher without date"
    year, month = issued_date.year, issued_date.month
    if month == 12:
        year, month = year + 1, 1
    else:
        month += 1
    deadline = datetime.date(year, month, ANNULMENT_DAY_DEFAULT)
    if datetime.date.today() > deadline:
        return (
            False,
            deadline.isoformat(),
            (
                f"outside the annulment window: day 7 of the next month was"
                f" {deadline.isoformat()}, today is {datetime.date.today().isoformat()}"
            ),
        )
    return True, deadline.isoformat(), None


def _nc_reason_key(value: str | None) -> str | None:
    """Normalize an NC cause to a key of :data:`NC_LEGAL_REASONS` (RCV Art. 15).

    Accepts the legal key or its frozen Spanish label.  Anything else returns
    ``None`` — there are no other legal causes (no 'exchange', no 'other').
    """
    text = (value or "").strip().lower()
    if text in NC_LEGAL_REASONS:
        return text

    def _plain(t: str) -> str:
        return "".join(
            c
            for c in unicodedata.normalize("NFD", t.strip().lower())
            if unicodedata.category(c) != "Mn"
        )

    plain = _plain(text)
    for key, label in NC_LEGAL_REASONS.items():
        if plain == _plain(label):
            return key
    return None


def _credit_note_refusal(
    nc_reason: str,
    partner_vat: str | None,
    is_negotiated: bool,
    sustains_tax_refund: bool,
) -> str | None:
    """The single credit-note rule (rules.credit_note_ok): None when allowed."""
    if nc_reason not in NC_LEGAL_REASONS:
        return (
            f"'{nc_reason}' is not a valid credit-note cause. Only 3 exist"
            " (RCV Art. 15): annulment, return or discount."
        )
    if _is_consumidor_final(partner_vat):
        return (
            "invoices to Consumidor Final admit no credit note"
            " (Res. NAC-DGERCGC25-00000017, effective 2026-01-01)."
        )
    if is_negotiated:
        return "negotiated trade acceptances admit no credit note (RCV Art. 15)."
    if sustains_tax_refund:
        return (
            "vouchers sustaining a tax refund admit no credit note"
            " (Res. NAC-DGERCGC25-00000014)."
        )
    return None
