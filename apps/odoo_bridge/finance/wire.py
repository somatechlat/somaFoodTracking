# SPDX-License-Identifier: Apache-2.0
"""Shared Odoo wire helpers (read-side lookups on the XML-RPC client).

Structural split of the former single ``apps.odoo_bridge.finance`` module
(REQ-QUAL-04): behavior unchanged.
"""
from __future__ import annotations

from typing import Any

from apps.odoo_bridge.client import OdooClient

# --- shared wire helpers ----------------------------------------------------


def _document_type_id(client: OdooClient, code: str) -> dict[str, Any] | None:
    """Find the l10n_latam.document.type row for an SRI document code."""
    rows = client.search_read(
        "l10n_latam.document.type",
        [("code", "=", code), ("country_id.code", "=", "EC")],
        ["id", "code", "name"],
        limit=1,
    )
    if not rows:
        rows = client.search_read(
            "l10n_latam.document.type", [("code", "=", code)], ["id", "code", "name"], limit=1
        )
    return rows[0] if rows else None


def _tax_ids_for_rate(client: OdooClient, rate: float, company_id: int) -> list[int]:
    rows = client.search_read(
        "account.tax",
        [
            ("amount", "=", float(rate)),
            ("type_tax_use", "=", "sale"),
            ("company_id", "=", company_id),
            ("active", "=", True),
        ],
        ["id", "name", "amount"],
        limit=1,
    )
    return [int(row["id"]) for row in rows]


def _move_partner(move: dict[str, Any]) -> tuple[int | None, str | None]:
    partner = move.get("partner_id")
    if isinstance(partner, (list, tuple)) and partner:
        return int(partner[0]), (str(partner[1]) if len(partner) > 1 else None)
    return None, None


def _move_company(move: dict[str, Any]) -> int | None:
    company = move.get("company_id")
    if isinstance(company, (list, tuple)) and company:
        return int(company[0])
    return None
