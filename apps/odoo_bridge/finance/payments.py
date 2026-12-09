# SPDX-License-Identifier: Apache-2.0
"""Customer payments (mirrors the ``record_payment`` tool).

Structural split of the former single ``apps.odoo_bridge.finance`` module
(REQ-QUAL-04): behavior unchanged — the payment is posted and the resulting
residual / payment state are read back honestly.
"""
from __future__ import annotations

import datetime
from typing import Any

from apps.odoo_bridge.client import OdooClient, OdooRejected, OdooScopeError, require_company
from apps.odoo_bridge.finance.wire import _move_company, _move_partner

# --- payments ---------------------------------------------------------------


def record_payment(
    client: OdooClient,
    *,
    ruc: str,
    invoice_id: int,
    amount: float | None = None,
    journal_id: int | None = None,
    date: str | None = None,
) -> dict[str, Any]:
    """Register and post a customer payment (mirrors ``record_payment``).

    The amount defaults to the invoice residual; the journal is auto-picked
    (first active bank/cash journal) when not given.  The payment is posted and
    the resulting ``amount_residual`` / ``payment_state`` are read back.
    """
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
            "amount_residual",
            "currency_id",
            "company_id",
        ],
        limit=1,
    )
    if not inv_rows:
        raise OdooRejected(f"invoice {invoice_id} does not exist")
    inv = inv_rows[0]
    if _move_company(inv) != resolved:
        raise OdooScopeError(
            f"invoice {invoice_id} does not belong to the company of RUC {ruc}"
            " — refusing to record a payment across the RUC boundary"
        )
    if inv.get("state") != "posted":
        raise ValueError(
            f"invoice {invoice_id} is in {inv.get('state')}; post it before" " recording a payment"
        )
    pay_amount = float(amount if amount is not None else inv.get("amount_residual") or 0)
    if pay_amount <= 0:
        raise ValueError(f"invalid payment amount: {pay_amount}")

    if journal_id is None:
        journals = client.search_read(
            "account.journal",
            [("type", "in", ["bank", "cash"]), ("active", "=", True)],
            ["id", "name", "type"],
            limit=1,
        )
        if not journals:
            raise ValueError("no bank/cash journals are configured in Odoo")
        journal_id = int(journals[0]["id"])

    partner_id, _ = _move_partner(inv)
    if partner_id is None:
        raise ValueError(
            f"invoice {invoice_id} has no partner — record the customer on the"
            " move before recording a payment"
        )
    inbound = inv.get("move_type") in ("out_invoice", "out_refund")
    vals: dict[str, Any] = {
        "payment_type": "inbound" if inbound else "outbound",
        "partner_type": "customer" if inbound else "supplier",
        "partner_id": partner_id,
        "amount": pay_amount,
        "date": str(date or datetime.date.today().isoformat()),
        "journal_id": int(journal_id),
        "invoice_ids": [(6, 0, [int(invoice_id)])],
    }
    # payment_method_line is required on most Odoo 18 configurations — looked
    # up best-effort, skipped honestly when the journal exposes no method lines.
    try:
        jrows = client.search_read(
            "account.journal",
            [("id", "=", int(journal_id))],
            ["inbound_payment_method_line_ids", "outbound_payment_method_line_ids"],
            limit=1,
        )
        method_lines = (
            jrows[0].get(
                "inbound_payment_method_line_ids" if inbound else "outbound_payment_method_line_ids"
            )
            if jrows
            else None
        ) or []
        if method_lines:
            vals["payment_method_line_id"] = int(method_lines[0])
    except OdooRejected:
        pass

    payment_id = client.create("account.payment", vals)
    client.call_kw("account.payment", "action_post", [[payment_id]])
    row = client.search_read(
        "account.payment", [("id", "=", payment_id)], ["name", "state", "amount", "date"], limit=1
    )
    after_rows = client.search_read(
        "account.move",
        [("id", "=", int(invoice_id))],
        ["amount_residual", "payment_state"],
        limit=1,
    )
    after = after_rows[0] if after_rows else {}
    row0 = row[0] if row else {}
    return {
        "status": "ok",
        "payment_id": payment_id,
        "name": row0.get("name"),
        "state": row0.get("state"),
        "amount": row0.get("amount"),
        "date": row0.get("date"),
        "invoice_id": invoice_id,
        "invoice_residual": after.get("amount_residual"),
        "invoice_payment_state": after.get("payment_state"),
    }
