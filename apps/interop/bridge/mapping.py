# SPDX-License-Identifier: Apache-2.0
"""Odoo document → CTE envelope mapping (SFT-04 §5).

The bridge delivers **normalized** Odoo payloads (source_model, source_id,
write_date + model fields). This module is pure Python: one mapping row per §5
table entry, each covered by a contract test (SFT-04 §10).

Every mapped item carries `(tenant, source_model, source_id, write_date)`; the
idempotency key derived here makes at-least-once delivery safe (SFT-04 §4).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from apps.traceability.domain.events import EventEnvelope

# --- mapping table (SFT-04 §5) ----------------------------------------------
# stock.picking/picking_type -> CTE
PICKING_CTE = {
    "incoming": "product_receiving",
    "outgoing": "shipment_dispatch",
    "internal": "transfer_of_custody",
}

# model -> handler name
MODEL_HANDLERS = {
    "stock.picking": "_map_picking",
    "mrp.production": "_map_production",
    "quality.check": "_map_quality",
    "inventory.adjustment": "_map_adjustment",
    "stock.lot": "_map_lot_creation",
    "account.move": "_map_invoice_reference",
    "pos.order": "_map_pos_order",
}


@dataclass
class BridgeMapping:
    """Result of mapping one Odoo document: zero or more CTE envelopes + refs."""

    envelopes: list[EventEnvelope] = field(default_factory=list)
    references: list[dict[str, Any]] = field(default_factory=list)
    idempotency_key: str = ""


def idempotency_key_for(doc: dict[str, Any]) -> str:
    raw = f"{doc.get('source_model', '?')}:{doc.get('source_id', '?')}:{doc.get('write_date', '')}"
    return re.sub(r"[^A-Za-z0-9:._-]", "-", raw)[:128]


def map_document(doc: dict[str, Any], *, tenant_slug: str) -> BridgeMapping:
    """Map one normalized Odoo document to CTE envelopes (SFT-04 §5)."""
    model = doc.get("source_model", "")
    handler_name = MODEL_HANDLERS.get(model)
    if handler_name is None:
        return BridgeMapping(idempotency_key=idempotency_key_for(doc))
    handler = globals()[handler_name]
    result = handler(doc, tenant_slug)
    result.idempotency_key = idempotency_key_for(doc)
    return result


def _lots(side_rows: list[dict[str, Any]]) -> tuple[dict[str, Any], ...]:
    return tuple(
        {"lot_ref": str(row.get("lot", "")), "qty": row.get("qty"), "uom": row.get("uom", "unit")}
        for row in side_rows
    )


def _first_lot(rows: list[dict[str, Any]]) -> str:
    return str(rows[0].get("lot", "")) if rows else ""


def _total(rows: list[dict[str, Any]]) -> float:
    return sum(float(r.get("qty") or 0) for r in rows)


def _envelope(
    tenant_slug: str, doc: dict, cte_type: str, kdes: dict, inputs=(), outputs=()
) -> EventEnvelope:
    return EventEnvelope(
        tenant_slug=tenant_slug,
        cte_type=cte_type,
        occurred_at=str(doc.get("occurred_at") or doc.get("write_date") or ""),
        kdes=kdes,
        inputs=inputs,
        outputs=outputs,
        source={
            "system": "odoo-bridge",
            "model": doc.get("source_model", ""),
            "source_id": doc.get("source_id"),
        },
        external_ref=f"{doc.get('source_model')}:{doc.get('source_id')}",
    )


def _map_picking(doc: dict, tenant_slug: str) -> BridgeMapping:
    """Receipt → product_receiving · Delivery → shipment_dispatch · Internal → transfer_of_custody."""
    cte_type = PICKING_CTE.get(str(doc.get("picking_type", "")))
    if cte_type is None or doc.get("state") != "done":
        return BridgeMapping()  # CTEs commit only at the physical 'done' state (SFT-04 §11)

    moves = list(doc.get("move_lines") or [])
    if cte_type == "product_receiving":
        kdes = {
            "source_batch": _first_lot(moves),
            "supplier_name": str(doc.get("partner", "")),
            "receiving_date": str(doc.get("scheduled_date", "")),
            "quantity_received": str(_total(moves)),
        }
        return BridgeMapping([_envelope(tenant_slug, doc, cte_type, kdes, outputs=_lots(moves))])

    if cte_type == "shipment_dispatch":
        kdes = {
            "shipment_id": str(doc.get("origin") or doc.get("source_id", "")),
            "dispatch_datetime": str(doc.get("occurred_at") or doc.get("write_date", "")),
            "dispatch_location": str(doc.get("location", "")),
            "batch": _first_lot(moves),
            "quantity": str(_total(moves)),
            "unit": str(moves[0].get("uom", "unit")) if moves else "",
            "carrier": str(doc.get("partner", "")),
            "destination": str(doc.get("location_dest", "")),
        }
        return BridgeMapping([_envelope(tenant_slug, doc, cte_type, kdes, inputs=_lots(moves))])

    # transfer_of_custody
    kdes = {
        "shipment_id": str(doc.get("origin") or doc.get("source_id", "")),
        "transferring_org": str(doc.get("company", "")),
        "receiving_org": str(doc.get("partner") or doc.get("company", "")),
        "handover_datetime": str(doc.get("occurred_at") or doc.get("write_date", "")),
        "handover_location": str(doc.get("location_dest", "")),
        "batch": _first_lot(moves),
        "quantity": str(_total(moves)),
        "custody_confirmation": str(doc.get("state", "")),
    }
    return BridgeMapping([_envelope(tenant_slug, doc, cte_type, kdes, inputs=_lots(moves))])


def _map_production(doc: dict, tenant_slug: str) -> BridgeMapping:
    """Manufacturing Order → processing (transformation, quantity-conserving)."""
    if doc.get("state") != "done":
        return BridgeMapping()
    raw_moves = list(doc.get("move_raw_ids") or [])
    finished_moves = list(doc.get("move_finished_ids") or [])
    kdes = {
        "processing_method": str(doc.get("method") or doc.get("bom_code", "")),
        "processing_date": str(doc.get("date_done") or doc.get("write_date", "")),
        "input_batch": _first_lot(raw_moves),
        "output_batch": _first_lot(finished_moves),
    }
    return BridgeMapping(
        [
            _envelope(
                tenant_slug,
                doc,
                "processing",
                kdes,
                inputs=_lots(raw_moves),
                outputs=_lots(finished_moves),
            )
        ]
    )


def _map_quality(doc: dict, tenant_slug: str) -> BridgeMapping:
    """Quality check (l10n_ec_quality) → quality_inspection + evidence ref."""
    kdes = {
        "inspection_date": str(doc.get("date_done") or doc.get("write_date", "")),
        "quality_status": str(doc.get("success") and "pass" or "fail"),
        "test_results": str(doc.get("result", "")),
        "inspector_name": str(doc.get("user", "")),
    }
    env = _envelope(
        tenant_slug,
        doc,
        "quality_inspection",
        kdes,
        inputs=_lots(list(doc.get("move_lines") or [])),
    )
    mapping = BridgeMapping([env])
    if doc.get("evidence_hash"):
        mapping.references.append({"type": "evidence", "hash": doc["evidence_hash"]})
    return mapping


def _map_adjustment(doc: dict, tenant_slug: str) -> BridgeMapping:
    """Inventory adjustment → reconciliation (custom CTE, SFT-04 §5)."""
    delta = float(doc.get("delta") or 0)
    kdes = {
        "delta": str(delta),
        "reason": str(doc.get("reason", "")),
        "location": str(doc.get("location", "")),
    }
    side_rows = [{"lot": doc.get("lot", ""), "qty": abs(delta), "uom": doc.get("uom", "unit")}]
    inputs = _lots(side_rows) if delta < 0 else ()
    outputs = _lots(side_rows) if delta > 0 else ()
    return BridgeMapping(
        [_envelope(tenant_slug, doc, "reconciliation", kdes, inputs=inputs, outputs=outputs)]
    )


def _map_lot_creation(doc: dict, tenant_slug: str) -> BridgeMapping:
    """Purchase receipt lot creation → lot_creation."""
    kdes = {
        "lot_name": str(doc.get("name", "")),
        "product_name": str(doc.get("product", "")),
        "supplier_lot_ref": str(doc.get("ref", "")),
    }
    return BridgeMapping([_envelope(tenant_slug, doc, "lot_creation", kdes)])


def _map_invoice_reference(doc: dict, tenant_slug: str) -> BridgeMapping:
    """Validated sale invoice → downstream genealogy *reference* (not a CTE)."""
    return BridgeMapping(
        references=[
            {
                "type": "invoice_link",
                "source_ref": f"{doc.get('source_model')}:{doc.get('source_id')}",
                "rider_ref": str(doc.get("access_key", "")),  # redacted publicly (FR-SFT-16)
            }
        ]
    )


def _map_pos_order(doc: dict, tenant_slug: str) -> BridgeMapping:
    """POS order → retail_sale (optional P5+; mapped from day one)."""
    kdes = {
        "store": str(doc.get("store", "")),
        "quantity": str(_total(list(doc.get("move_lines") or []))),
        "sale_datetime": str(doc.get("date_order", "")),
    }
    return BridgeMapping(
        [
            _envelope(
                tenant_slug,
                doc,
                "retail_sale",
                kdes,
                inputs=_lots(list(doc.get("move_lines") or [])),
            )
        ]
    )
