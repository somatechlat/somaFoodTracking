# SPDX-License-Identifier: Apache-2.0
"""Odoo outbound inventory writes: harvest lots + their IN receipt.

Contract SOMA-INT-ODOO-001 §6.1 — 100% of the harvest is received at harvest
time.  :func:`register_harvest_lot` upserts one ``stock.lot`` by name (a retry
returns the same lot, ``created=False`` — never a duplicate) and, on first
creation only, posts a done incoming ``stock.picking`` for the harvested
quantity against the lot.

Crop codes are the frozen shared catalog (``banana``/``plantain``/``cacao``/
``coffee`` …) matched exactly against ``l10n_ec.agro.crop.code`` — never a
wildcard search over caller input, never auto-created.  The product must be
lot-tracked and the harvest date cannot be in the future.  Every write carries
the ``company_id`` resolved from the organization RUC.
"""
from __future__ import annotations

import datetime
from typing import Any

from apps.odoo_bridge.client import OdooClient, OdooRejected, require_company

# Known Odoo validation wizards raised by stock.picking.button_validate when
# the receipt is not immediately transferable.  Anything else is an honest
# refusal — a wizard is never dismissed blindly.
_WIZARD_PROCESS = ("stock.immediate.transfer", "stock.backorder.confirm")


def _harvest_date(value: str | None) -> str | None:
    """Normalized YYYY-MM-DD harvest date (None absent) — ValueError if invalid
    or in the future."""
    if not value:
        return None
    try:
        parsed = datetime.date.fromisoformat(str(value)[:10])
    except ValueError as exc:
        raise ValueError(f"invalid harvest_date: {value!r} (use YYYY-MM-DD)") from exc
    if parsed > datetime.date.today():
        raise ValueError(f"harvest_date cannot be in the future: {parsed.isoformat()}")
    return parsed.isoformat()


def _crop_id(client: OdooClient, company: int, crop_code: str) -> tuple[int, str]:
    """Resolve the frozen crop code against l10n_ec.agro.crop (exact wins).

    Matching happens in Python over the catalog values — never ``ilike`` with
    caller input (a ``%`` or ``_`` must not silently pick the wrong crop) and
    never auto-creates rows.  Exact match first (the frozen lowercase code is
    authoritative over legacy rows), then case-insensitive; 0 or several is an
    honest ValueError.
    """
    rows = client.search_read("l10n_ec.agro.crop", [], ["id", "code", "name"])
    exact = [r for r in rows if isinstance(r.get("code"), str) and r["code"] == crop_code]
    if len(exact) == 1:
        return int(exact[0]["id"]), str(exact[0].get("name") or exact[0]["code"])
    ci = exact or [
        r for r in rows if isinstance(r.get("code"), str) and r["code"].lower() == crop_code.lower()
    ]
    if not ci:
        raise ValueError(f"crop {crop_code!r} does not exist in the l10n_ec.agro.crop catalog")
    if len(ci) > 1:
        codes = ", ".join(sorted(str(r.get("code")) for r in ci))
        raise ValueError(f"ambiguous crop code {crop_code!r}: matches {codes}")
    return int(ci[0]["id"]), str(ci[0].get("name") or ci[0]["code"])


def _lot_row(client: OdooClient, lot_id: int) -> dict[str, Any] | None:
    rows = client.read(
        "stock.lot",
        [lot_id],
        [
            "id",
            "name",
            "product_id",
            "l10n_ec_crop_type",
            "l10n_ec_variety",
            "l10n_ec_harvest_date",
            "l10n_ec_lab_state",
            "company_id",
        ],
    )
    return rows[0] if rows else None


def _lot_out(lot: dict[str, Any], created: bool, receipt: dict[str, Any] | None) -> dict[str, Any]:
    crop = lot.get("l10n_ec_crop_type")
    company = lot.get("company_id")
    out: dict[str, Any] = {
        "status": "ok",
        "created": created,
        "lot_id": lot["id"],
        "lot_name": lot.get("name"),
        "crop": crop[1] if isinstance(crop, (list, tuple)) and crop else None,
        "variety": lot.get("l10n_ec_variety"),
        "harvest_date": lot.get("l10n_ec_harvest_date"),
        "lab_state": lot.get("l10n_ec_lab_state"),
        "company_id": company[0] if isinstance(company, (list, tuple)) and company else None,
        "receipt_id": receipt["id"] if receipt else None,
        "receipt_state": receipt.get("state") if receipt else None,
    }
    if not created:
        out["note"] = "lot already exists (idempotent)"
    return out


def _receive_harvest(
    client: OdooClient,
    company: int,
    lot_id: int,
    lot_name: str,
    product_id: int,
    uom_id: int | None,
    qty: float,
) -> dict[str, Any]:
    """Create + confirm + validate the incoming receipt of the harvest (§6.1)."""
    types = client.search_read(
        "stock.picking.type",
        [("code", "=", "incoming"), ("warehouse_id.company_id", "=", company)],
        ["id", "default_location_src_id", "default_location_dest_id"],
        limit=1,
    )
    if not types:
        raise ValueError("no incoming picking type is configured in Odoo")
    picking_type = types[0]
    src = picking_type.get("default_location_src_id")
    dest = picking_type.get("default_location_dest_id")
    src_id = int(src[0]) if isinstance(src, (list, tuple)) and src else None
    dest_id = int(dest[0]) if isinstance(dest, (list, tuple)) and dest else None

    move_vals: dict[str, Any] = {
        "name": lot_name,
        "product_id": product_id,
        "product_uom_qty": qty,
        "company_id": company,
    }
    if uom_id is not None:
        move_vals["product_uom"] = uom_id
    if src_id is not None:
        move_vals["location_id"] = src_id
    if dest_id is not None:
        move_vals["location_dest_id"] = dest_id
    picking_vals: dict[str, Any] = {
        "picking_type_id": int(picking_type["id"]),
        "company_id": company,
        "move_ids": [(0, 0, move_vals)],
    }
    if src_id is not None:
        picking_vals["location_id"] = src_id
    if dest_id is not None:
        picking_vals["location_dest_id"] = dest_id
    picking_id = client.create("stock.picking", picking_vals)
    client.call_kw("stock.picking", "action_confirm", [[picking_id]])

    line_vals: dict[str, Any] = {
        "picking_id": picking_id,
        "product_id": product_id,
        "lot_id": lot_id,
        "quantity": qty,
    }
    if uom_id is not None:
        line_vals["product_uom_id"] = uom_id
    if src_id is not None:
        line_vals["location_id"] = src_id
    if dest_id is not None:
        line_vals["location_dest_id"] = dest_id
    client.create("stock.move.line", line_vals)

    result = client.call_kw("stock.picking", "button_validate", [[picking_id]])
    if isinstance(result, dict) and result.get("res_model"):
        wizard_model = str(result["res_model"])
        if wizard_model not in _WIZARD_PROCESS:
            raise OdooRejected(
                f"unexpected validation wizard {wizard_model!r} on picking {picking_id}"
            )
        wizard_id = client.create(wizard_model, {"pick_ids": [(6, 0, [picking_id])]})
        client.call_kw(wizard_model, "process", [[wizard_id]])

    states = client.search_read(
        "stock.picking", [("id", "=", picking_id)], ["id", "state"], limit=1
    )
    return states[0] if states else {"id": picking_id, "state": "done"}


def register_harvest_lot(
    client: OdooClient,
    *,
    ruc: str,
    lot_name: str,
    product_id: int,
    crop_code: str,
    company_id: int | None = None,
    variety: str | None = None,
    harvest_date: str | None = None,
    qty: float | None = None,
    cycle_id: int | None = None,
) -> dict[str, Any]:
    """Upsert one production lot and receive the harvest (contract §6.1).

    Idempotent by ``lot_name``: when the lot already exists it is returned with
    ``created=False`` and NO second receipt is ever created.  On first creation
    the harvested ``qty`` is received on a done IN picking bound to the lot.
    """
    name = (lot_name or "").strip()
    if not name:
        raise ValueError("lot_name is required")
    if not product_id:
        raise ValueError("product_id is required")
    code = (crop_code or "").strip()
    if not code:
        raise ValueError("crop_code is required")
    harvest = _harvest_date(harvest_date)
    if qty is not None and float(qty) <= 0:
        raise ValueError(f"harvest qty must be positive: {qty}")

    company = require_company(client, ruc, company_id)

    existing = client.search_read("stock.lot", [("name", "=", name)], ["id", "name"], limit=1)
    if existing:
        lot = _lot_row(client, int(existing[0]["id"]))
        if lot is None:
            raise OdooRejected(f"lot {existing[0]['id']} disappeared during lookup")
        lot_company = lot.get("company_id")
        lot_company_id = (
            int(lot_company[0]) if isinstance(lot_company, (list, tuple)) and lot_company else None
        )
        if lot_company_id is not None and lot_company_id != company:
            raise OdooRejected(
                f"lot {name} belongs to company {lot_company_id}, not to the"
                f" company of RUC {ruc} (id {company})"
            )
        return _lot_out(lot, created=False, receipt=None)

    products = client.read(
        "product.product", [int(product_id)], ["id", "name", "tracking", "uom_id"]
    )
    if not products:
        raise ValueError(f"product {product_id} does not exist")
    product = products[0]
    if product.get("tracking") in (None, "none"):
        raise ValueError(
            f"product {product.get('name')!r} has no lot tracking (tracking=none)"
            " — enable lot tracking before registering production lots"
        )
    uom = product.get("uom_id")
    uom_id = int(uom[0]) if isinstance(uom, (list, tuple)) and uom else None

    crop_id, _crop_name = _crop_id(client, company, code)

    vals: dict[str, Any] = {
        "name": name,
        "product_id": int(product_id),
        "l10n_ec_crop_type": crop_id,
        "company_id": company,
    }
    if variety:
        vals["l10n_ec_variety"] = variety
    if cycle_id:
        vals["l10n_ec_cycle_id"] = int(cycle_id)
    if harvest:
        vals["l10n_ec_harvest_date"] = harvest
    if qty is not None:
        vals["product_qty"] = float(qty)
    lot_id = client.create("stock.lot", vals)
    lot = _lot_row(client, lot_id)
    if lot is None:
        raise OdooRejected(f"created lot {lot_id} could not be read back")

    receipt = None
    if qty is not None:
        receipt = _receive_harvest(
            client, company, lot_id, name, int(product_id), uom_id, float(qty)
        )
    return _lot_out(lot, created=True, receipt=receipt)
