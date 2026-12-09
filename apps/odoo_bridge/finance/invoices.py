# SPDX-License-Identifier: Apache-2.0
"""Invoice creation + SRI posting (mirrors the ``create_invoice`` / ``post_invoice`` tools).

Structural split of the former single ``apps.odoo_bridge.finance`` module
(REQ-QUAL-04): behavior unchanged — argument names and return shapes still
match the frozen Odoo MCP tools one contract-for-one.
"""
from __future__ import annotations

import datetime
from typing import Any

from apps.odoo_bridge.client import OdooClient, OdooRejected, OdooScopeError, require_company
from apps.odoo_bridge.finance.access_key import validate_access_key
from apps.odoo_bridge.finance.checks import _estimate_lines_total, _is_consumidor_final
from apps.odoo_bridge.finance.constants import CF_LIMIT_DEFAULT, DOC_TYPES
from apps.odoo_bridge.finance.wire import _document_type_id, _move_company, _tax_ids_for_rate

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
