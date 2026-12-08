# SPDX-License-Identifier: Apache-2.0
"""Odoo outbound finance writes (contract SOMA-INT-ODOO-001 / ADR-SFT-003).

Mirrors the frozen semantics of the Odoo MCP tools of this project
(``odoo_saas_ecuador/mcp_server/tools.py``: ``create_invoice`` /
``post_invoice`` / ``record_payment`` / ``create_credit_note``) and the legal
rules of ``mcp_server/rules.py``: the 49-digit SRI clave de acceso (mod-11),
the Consumidor Final $50 cap, the 3 credit-note causes of RCV Art. 15 and the
day-7 annulment window (Res. NAC-DGERCGC25-00000017).  Argument names and
return shapes match the tools so the two sides of the bridge stay one contract.

Every write is scoped ``db`` + ``company_id``: the company is resolved from the
organization RUC and a move of another company is refused
(:class:`OdooScopeError`) before anything is posted.  The SRI access key lives
in Odoo's ``l10n_ec_sri_access_key`` field and surfaces as ``clave_acceso``.
"""
from __future__ import annotations

import datetime
import unicodedata
from typing import Any

from apps.odoo_bridge.client import OdooClient, OdooRejected, OdooScopeError, require_company

# --- frozen legal constants (mcp_server/rules.py, Res. NAC-DGERCGC25-00000017)

CF_RUC_DEFAULT = "9999999999999"  # SRI Consumidor Final registry RUC
CF_LIMIT_DEFAULT = 50.0  # USD cap per CF invoice
ANNULMENT_DAY_DEFAULT = 7  # annulment window: day 7 of the next month

#: The 3 legal credit-note causes (RCV Art. 15). Frozen labels — contract data.
NC_LEGAL_REASONS = {
    "annulment": "Anulación de operación",
    "return": "Aceptación de devolución",
    "discount": "Descuento o bonificación",
}

#: SRI document codes (frozen contract data).
DOC_TYPES = {
    "01": "Factura",
    "03": "Liquidación de Compra",
    "04": "Nota de Crédito",
    "05": "Nota de Débito",
    "06": "Guía de Remisión",
    "07": "Comprobante de Retención",
}


# --- access key (49 digits) — frozen mod-11 algorithm -----------------------


def _compute_check_digit_48(key_48: str) -> str | None:
    """Mod-11 check digit (weights 2..7) for the 48-digit access-key base."""
    if len(key_48) != 48 or not key_48.isdigit():
        return None
    weights = [2, 3, 4, 5, 6, 7]
    total = 0
    for i, ch in enumerate(reversed(key_48)):
        total += int(ch) * weights[i % 6]
    remainder = total % 11
    check = 11 - remainder
    if check == 11:
        check = 0
    elif check == 10:
        check = 1
    return str(check)


def validate_access_key(key: str | None) -> dict[str, Any]:
    """Validate a 49-digit SRI clave de acceso (structure + mod-11 + date).

    Same output shape as ``mcp_server/rules.validate_access_key``: the frozen
    mod-11 of the first 48 digits must equal the 49th — a tampered key is
    reported invalid, never repaired.
    """
    if not key or not str(key).isdigit() or len(str(key)) != 49:
        return {"valid": False, "errors": ["the access key must be 49 digits"]}
    key = str(key)
    errors: list[str] = []
    dd, mm, yyyy = key[0:2], key[2:4], key[4:8]
    try:
        datetime.date(int(yyyy), int(mm), int(dd))
    except ValueError:
        errors.append("invalid emission date inside the access key")
    doc = key[8:10]
    if doc not in DOC_TYPES:
        errors.append(f"invalid document code: {doc}")
    if key[23] not in ("1", "2"):
        errors.append("invalid environment (must be 1=test, 2=production)")
    check = _compute_check_digit_48(key[:48])
    if check is None or check != key[48]:
        errors.append("invalid mod-11 check digit")
    return {
        "valid": not errors,
        "errors": errors,
        "doc_type": doc,
        "doc_name": DOC_TYPES.get(doc),
        "emission_date": f"{yyyy}-{mm}-{dd}",
        "ruc_emisor": key[10:23],
        "ambiente": key[23],
    }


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


# --- create + post invoice --------------------------------------------------


def create_invoice(
    client: OdooClient,
    *,
    ruc: str,
    partner_id: int,
    lines: list[dict[str, Any]],
    company_id: int | None = None,
    description: str | None = None,
    invoice_date: str | None = None,
    journal_id: int | None = None,
    document_type: str = "01",
) -> dict[str, Any]:
    """Create one ``out_invoice`` draft (mirrors the ``create_invoice`` tool).

    ``lines`` carry ``description`` / ``quantity`` / ``unit_price`` and
    optionally ``product_id`` / ``tax_rate``.  The Consumidor Final $50 cap is
    enforced before the write.  The move is created in ``draft`` — see
    :func:`post_invoice` to sign and transmit it.
    """
    company = require_company(client, ruc, company_id)
    if not lines:
        raise ValueError("invoice lines are required")
    if document_type not in ("01", "03"):
        raise ValueError(f"unsupported sales document type: {document_type}")

    partner_rows = client.search_read(
        "res.partner", [("id", "=", int(partner_id))], ["id", "name", "vat"], limit=1
    )
    if not partner_rows:
        raise OdooRejected(f"partner_id {partner_id} does not exist")
    partner = partner_rows[0]
    partner_vat = (partner.get("vat") or "").strip()
    cf = _is_consumidor_final(partner_vat)

    for line in lines:
        if float(line.get("unit_price", 0) or 0) < 0:
            raise ValueError(
                f"negative unit price on {line.get('description')!r}"
                " — use create_credit_note for returns"
            )
    estimated = _estimate_lines_total(lines)
    if cf and estimated > CF_LIMIT_DEFAULT + 1e-9:
        raise ValueError(
            f"Consumidor Final invoice cannot exceed ${CF_LIMIT_DEFAULT:.2f}"
            f" (estimated ${estimated:.2f})"
        )

    vals: dict[str, Any] = {
        "move_type": "out_invoice",
        "partner_id": int(partner_id),
        "invoice_date": str(invoice_date or datetime.date.today().isoformat()),
        "company_id": company,
    }
    if description:
        vals["narration"] = description
    dtype = _document_type_id(client, document_type)
    if dtype:
        vals["l10n_latam_document_type_id"] = int(dtype["id"])
    if journal_id:
        vals["journal_id"] = int(journal_id)

    line_cmds: list[tuple[int, int, dict[str, Any]]] = []
    for line in lines:
        line_vals: dict[str, Any] = {
            "name": line.get("description") or "Product/Service",
            "quantity": float(line.get("quantity", 1) or 1),
            "price_unit": float(line.get("unit_price", 0) or 0),
        }
        if line.get("product_id"):
            line_vals["product_id"] = int(line["product_id"])
        if line.get("tax_ids"):
            line_vals["tax_ids"] = [(6, 0, [int(t) for t in line["tax_ids"]])]
        elif line.get("tax_rate") is not None:
            tax_ids = _tax_ids_for_rate(client, float(line["tax_rate"]), company)
            line_vals["tax_ids"] = [(6, 0, tax_ids)]
        line_cmds.append((0, 0, line_vals))
    vals["invoice_line_ids"] = line_cmds

    move_id = client.create("account.move", vals)
    move_rows = client.search_read(
        "account.move",
        [("id", "=", move_id)],
        [
            "id",
            "name",
            "amount_total",
            "amount_untaxed",
            "l10n_latam_document_number",
            "l10n_latam_document_type_id",
            "l10n_ec_sri_access_key",
            "l10n_ec_sri_status",
            "state",
        ],
        limit=1,
    )
    move = move_rows[0] if move_rows else {"id": move_id, "state": "draft"}
    return {
        "status": "ok",
        "invoice_id": move["id"],
        "name": move.get("name"),
        "state": move.get("state"),
        "document_type": dtype or {"code": document_type, "name": DOC_TYPES.get(document_type)},
        "amount_total": move.get("amount_total"),
        "amount_untaxed": move.get("amount_untaxed"),
        "partner": {
            "id": partner["id"],
            "name": partner.get("name"),
            "vat": partner.get("vat"),
        },
        "consumidor_final": cf,
        "warnings": [],
        "next": f"post_invoice with invoice_id={move['id']} to sign and send to the SRI",
    }


def post_invoice(
    client: OdooClient,
    *,
    ruc: str,
    invoice_id: int,
    send_to_sri: bool = True,
) -> dict[str, Any]:
    """Post an invoice and surface the SRI payload (mirrors ``post_invoice``).

    ``clave_acceso`` is read back from ``l10n_ec_sri_access_key`` and validated
    with the frozen mod-11; ``sri_sent`` is only true when the company holds an
    active P12 certificate and the transmission call succeeded.  A move of
    another company is refused before posting.
    """
    resolved = require_company(client, ruc)
    move_rows = client.search_read(
        "account.move",
        [("id", "=", int(invoice_id))],
        [
            "id",
            "name",
            "state",
            "move_type",
            "partner_id",
            "l10n_ec_sri_access_key",
            "l10n_ec_sri_status",
            "l10n_ec_sri_response",
            "company_id",
            "invoice_date",
        ],
        limit=1,
    )
    if not move_rows:
        raise OdooRejected(f"invoice {invoice_id} does not exist")
    move = move_rows[0]
    move_company = _move_company(move)
    if move_company != resolved:
        raise OdooScopeError(
            f"invoice {invoice_id} belongs to company {move_company}, not to the"
            f" company of RUC {ruc} (id {resolved}) — refusing to post across"
            " the RUC boundary"
        )
    issue = str(move.get("invoice_date") or "")[:10]
    if issue and issue < datetime.date.today().isoformat():
        raise ValueError(
            f"invoice {invoice_id} was issued on {issue}: the transmission"
            " resolution (Res. NAC-DGERCGC25-00000017) requires transmission at"
            " the moment of generation — post it on its own issue date or issue"
            " the corresponding credit note"
        )

    out: dict[str, Any] = {"invoice_id": move["id"], "name": move.get("name")}
    if move.get("state") != "posted":
        client.call_kw("account.move", "action_post", [[int(move["id"])]])
        out["posted"] = True
    else:
        out["posted"] = False
        out["note"] = "the invoice was already posted"
    if send_to_sri:
        cert_rows = client.read("res.company", [resolved], ["l10n_ec_certificate_id"])
        certificate = (cert_rows[0].get("l10n_ec_certificate_id") if cert_rows else None) or None
        if not certificate:
            out["sri_sent"] = False
            out["warning"] = (
                "no active P12 certificate: the invoice is posted but NOT"
                " signed/transmitted to the SRI"
            )
        else:
            try:
                client.call_kw("account.move", "action_send_sri", [[int(move["id"])]])
                out["sri_sent"] = True
            except OdooRejected as exc:
                out["sri_sent"] = False
                out["sri_error"] = str(exc)
    after_rows = client.search_read(
        "account.move",
        [("id", "=", int(move["id"]))],
        ["l10n_ec_sri_access_key", "l10n_ec_sri_status", "l10n_ec_sri_response", "state"],
        limit=1,
    )
    after = after_rows[0] if after_rows else {}
    clave = after.get("l10n_ec_sri_access_key")
    out.update(
        {
            "state": after.get("state"),
            "clave_acceso": clave,
            "clave_valida": validate_access_key(clave) if clave else None,
            "sri_status": after.get("l10n_ec_sri_status"),
            "sri_response": after.get("l10n_ec_sri_response"),
            "status": "ok",
        }
    )
    return out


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
