# SPDX-License-Identifier: Apache-2.0
"""Odoo outbound traceability events (``l10n_ec.agro.trace_event``).

Contract SOMA-INT-ODOO-001 / FR-AG-*: an append-only chain of events per lot.
Stages are the frozen set of the shared contract; an unknown stage is refused
BEFORE anything goes on the wire.  ``comprobante`` is the CTE seam — the SRI
clave de acceso of the sales/transport voucher the event is anchored to — and
is stored verbatim (the bridge never invents or renumbers it).

The event must belong to a lot inside the RUC's company: the lot is looked up
and its ``company_id`` verified against the resolved company before the write.
"""
from __future__ import annotations

import datetime
from typing import Any

from apps.odoo_bridge.client import OdooClient, OdooRejected, OdooScopeError, require_company

#: Frozen trace stages of the shared contract (mirrors the MCP tool).
TRACE_STAGES = frozenset(
    {
        "inputs",
        "cultivation",
        "harvest",
        "processing",
        "analysis",
        "storage",
        "sale",
        "delivery",
        "recall",
    }
)


def _event_moment(value: str) -> tuple[str, datetime.date]:
    """Normalize a date-or-datetime event moment — ValueError when invalid.

    Accepts ``YYYY-MM-DD`` or an ISO datetime; the wire value keeps the time
    when given (``YYYY-MM-DD HH:MM:SS``).  A future moment is refused.
    """
    raw = str(value or "").strip()
    if not raw:
        raise ValueError("event_date is required (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)")
    try:
        if "T" in raw or " " in raw:
            moment = datetime.datetime.fromisoformat(raw)
            return moment.strftime("%Y-%m-%d %H:%M:%S"), moment.date()
        day = datetime.date.fromisoformat(raw[:10])
        return day.isoformat(), day
    except ValueError as exc:
        raise ValueError(f"invalid event_date: {value!r}") from exc


def register_trace_event(
    client: OdooClient,
    *,
    ruc: str,
    lot_id: int,
    stage: str,
    event_date: str,
    company_id: int | None = None,
    qty: float | None = None,
    partner_id: int | None = None,
    comprobante: str | None = None,
) -> dict[str, Any]:
    """Append one traceability event to a lot (immutable — never updated).

    ``comprobante`` carries the SRI clave de acceso (CTE seam) of the voucher
    this event is anchored to.  The lot must exist inside the RUC's company.
    """
    if stage not in TRACE_STAGES:
        known = ", ".join(sorted(TRACE_STAGES))
        raise ValueError(f"invalid stage: {stage!r} (valid stages: {known})")
    moment, day = _event_moment(event_date)
    if day > datetime.date.today():
        raise ValueError(f"event_date cannot be in the future: {day.isoformat()}")

    company = require_company(client, ruc, company_id)
    lots = client.search_read(
        "stock.lot", [("id", "=", int(lot_id))], ["id", "name", "company_id"], limit=1
    )
    if not lots:
        raise ValueError(f"lot {lot_id} does not exist")
    lot = lots[0]
    lot_company = lot.get("company_id")
    lot_company_id = (
        int(lot_company[0]) if isinstance(lot_company, (list, tuple)) and lot_company else None
    )
    if lot_company_id is not None and lot_company_id != company:
        raise OdooScopeError(
            f"lot {lot_id} belongs to company {lot_company_id}, not to the company"
            f" of RUC {ruc} (id {company}) — refusing to write across the RUC boundary"
        )

    vals: dict[str, Any] = {
        "lot_id": int(lot_id),
        "stage": stage,
        "event_date": moment,
    }
    if qty is not None:
        vals["qty"] = float(qty)
    if partner_id is not None:
        vals["partner_id"] = int(partner_id)
    if comprobante:
        vals["comprobante"] = comprobante

    event_id = client.create("l10n_ec.agro.trace_event", vals)
    reads = client.read(
        "l10n_ec.agro.trace_event",
        [event_id],
        ["id", "stage", "event_date", "qty", "partner_id", "comprobante", "lot_id"],
    )
    if not reads:
        raise OdooRejected(f"trace event {event_id} could not be read back")
    event = reads[0]
    return {
        "status": "ok",
        "event_id": event["id"],
        "lot_id": int(lot_id),
        "lot_name": lot.get("name"),
        "stage": event.get("stage"),
        "event_date": event.get("event_date"),
        "qty": event.get("qty"),
        "partner_id": event.get("partner_id"),
        "comprobante": event.get("comprobante"),
    }
