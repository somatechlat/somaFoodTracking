# SPDX-License-Identifier: Apache-2.0
"""Credit notes (mirrors the ``create_credit_note`` tool, RCV Art. 15).

Structural split of the former single ``apps.odoo_bridge.finance`` module
(REQ-QUAL-04): behavior unchanged — the 3 legal causes and the day-7
annulment window are checked BEFORE anything is created.
"""
from __future__ import annotations

import datetime
from typing import Any

from apps.odoo_bridge.client import OdooClient, OdooRejected, OdooScopeError, require_company
from apps.odoo_bridge.finance.checks import _annulment_ok, _credit_note_refusal, _nc_reason_key
from apps.odoo_bridge.finance.constants import NC_LEGAL_REASONS
from apps.odoo_bridge.finance.wire import _document_type_id, _move_company, _move_partner

# --- credit notes -----------------------------------------------------------


def create_credit_note(
    client: OdooClient,
    *,
    ruc: str,
    invoice_id: int,
    reason: str,
    nc_reason: str,
    credit_note_date: str | None = None,
    post: bool = True,
    is_negotiated: bool = False,
    sustains_tax_refund: bool = False,
) -> dict[str, Any]:
    """Create (and by default post) the ``out_refund`` of an invoice.

    The 3 legal causes (RCV Art. 15) and the day-7 annulment window are checked
    BEFORE anything is created; the refund copies the product lines of the
    original move and its narration embeds the frozen legal-cause label.
    """
    text_reason = (reason or "").strip()
    if not text_reason:
        raise ValueError("a credit note requires a reason (mandatory for the voucher/ATS)")
    key = _nc_reason_key(nc_reason)
    if key is None:
        raise ValueError(
            f"{nc_reason!r} is not a valid credit-note cause. Only 3 exist"
            " (RCV Art. 15): 'annulment', 'return' or 'discount'"
        )

    resolved = require_company(client, ruc)
    inv_rows = client.search_read(
        "account.move",
        [("id", "=", int(invoice_id))],
        [
            "id",
            "name",
            "state",
            "move_type",
            "partner_id",
            "invoice_date",
            "l10n_ec_sri_status",
            "company_id",
        ],
        limit=1,
    )
    if not inv_rows:
        raise OdooRejected(f"invoice {invoice_id} does not exist")
    inv = inv_rows[0]
    if inv.get("move_type") != "out_invoice":
        raise ValueError(f"invoice {invoice_id} is not a sale (move_type={inv.get('move_type')})")
    if _move_company(inv) != resolved:
        raise OdooScopeError(
            f"invoice {invoice_id} does not belong to the company of RUC {ruc}"
            " — refusing to credit across the RUC boundary"
        )
    partner_id, _ = _move_partner(inv)
    if partner_id is None:
        raise ValueError(
            f"invoice {invoice_id} has no partner — a credit note must name"
            " the customer it reverses"
        )
    partner_vat = None
    prow = client.search_read("res.partner", [("id", "=", partner_id)], ["vat"], limit=1)
    partner_vat = (prow[0].get("vat") if prow else None) or None

    refusal = _credit_note_refusal(key, partner_vat, is_negotiated, sustains_tax_refund)
    if refusal:
        raise ValueError(refusal)
    annulment_deadline = None
    if key == "annulment":
        issued = None
        raw_date = str(inv.get("invoice_date") or "")[:10]
        if raw_date:
            issued = datetime.date.fromisoformat(raw_date)
        allowed, annulment_deadline, why = _annulment_ok(issued)
        if not allowed:
            raise ValueError(why or "annulment not allowed")

    src_lines = client.search_read(
        "account.move.line",
        [("move_id", "=", int(invoice_id)), ("display_type", "=", "product")],
        ["name", "quantity", "price_unit", "product_id", "tax_ids"],
        limit=500,
    )
    line_cmds: list[tuple[int, int, dict[str, Any]]] = []
    for line in src_lines:
        line_vals: dict[str, Any] = {
            "name": line.get("name") or "Credit note",
            "quantity": line.get("quantity") or 1,
            "price_unit": line.get("price_unit") or 0,
        }
        if line.get("product_id"):
            line_vals["product_id"] = int(line["product_id"][0])
        if line.get("tax_ids"):
            line_vals["tax_ids"] = [(6, 0, [int(t) for t in line["tax_ids"]])]
        line_cmds.append((0, 0, line_vals))

    legal_label = NC_LEGAL_REASONS[key]
    vals: dict[str, Any] = {
        "move_type": "out_refund",
        "partner_id": partner_id,
        "invoice_date": str(credit_note_date or datetime.date.today().isoformat()),
        "narration": (
            f"Credit note for {inv.get('name')}. Cause (RCV Art. 15):"
            f" {legal_label}. Reason: {text_reason}"
        ),
        "invoice_line_ids": line_cmds,
        "company_id": resolved,
    }
    dtype = _document_type_id(client, "04")
    if dtype:
        vals["l10n_latam_document_type_id"] = int(dtype["id"])

    refund_id = client.create("account.move", vals)
    out: dict[str, Any] = {
        "status": "ok",
        "credit_note_id": refund_id,
        "original_invoice_id": invoice_id,
        "reason": text_reason,
        "nc_reason": key,
        "nc_legal_reason": legal_label,
        "cod_doc": "04",
        "warnings": [],
    }
    if annulment_deadline:
        out["annulment_deadline"] = annulment_deadline
    if post:
        client.call_kw("account.move", "action_post", [[refund_id]])
        out["posted"] = True
    rows = client.search_read(
        "account.move",
        [("id", "=", refund_id)],
        ["name", "amount_total", "l10n_ec_sri_access_key", "l10n_ec_sri_status"],
        limit=1,
    )
    if rows:
        out["name"] = rows[0].get("name")
        out["amount_total"] = rows[0].get("amount_total")
        out["clave_acceso"] = rows[0].get("l10n_ec_sri_access_key")
        out["sri_status"] = rows[0].get("l10n_ec_sri_status")
    return out
