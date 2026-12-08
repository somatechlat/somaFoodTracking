# SPDX-License-Identifier: Apache-2.0
"""FDA electronic sortable spreadsheet exporter (REQ-4, 21 CFR 1.1455).

Builds an .xlsx workbook whose tabs and column headers are the official FDA
template's (see fda_template.py — extracted verbatim from the FDA workbook),
filled from the live CTE/KDE event chain. Only the seven FTR CTE tabs are
produced; FDA accepts partial workbooks ("the relevant tab(s) should be
completed based on the CTE(s) you perform").

Mapping policy (honesty rule): every column is either (a) filled from a real
KDE / linked record, or (b) left blank because SFT does not capture that datum.
Nothing is fabricated.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from io import BytesIO

import openpyxl

from apps.compliance.fda_template import FDA_CTE_COLUMNS, SFT_TO_FDA_TAB
from apps.core.models import Tenant
from apps.directory.models import Facility, Organization
from apps.traceability.models import Event, EventLot, Lot

# --- row context -----------------------------------------------------------


@dataclass
class RowContext:
    """Everything the mapper may read for one event row."""

    event: Event
    lot: Lot | None
    kdes: dict = field(default_factory=dict)
    base_url: str = ""

    @property
    def lot_ref(self) -> str:
        if self.lot is not None and self.lot.lot_ref:
            return self.lot.lot_ref
        return str(self.kdes.get("batch_id") or self.kdes.get("lot_ref") or "")

    @property
    def organization(self) -> Organization | None:
        if self.event.organization is not None:
            return self.event.organization
        return self.lot.organization if self.lot is not None else None

    @property
    def facility(self) -> Facility | None:
        """Field block referenced by the event's field_id / harvest_location KDEs."""
        org = self.organization
        if org is None:
            return None
        hint = str(self.kdes.get("field_id") or self.kdes.get("harvest_location") or "")
        if not hint:
            return None
        return (
            Facility.objects.filter(organization=org, code=hint).first()
            or Facility.objects.filter(organization=org, name=hint).first()
        )

    def crop(self):
        """farm.Crop for the lot, if a crop season exists (crop_type/variety/unit)."""
        if self.lot is None:
            return None
        from apps.farm.models import Crop

        return Crop.objects.filter(lot=self.lot).select_related("facility").first()

    def commodity(self) -> str:
        crop = self.crop()
        return str(
            self.kdes.get("crop_type")
            or self.kdes.get("commodity")
            or (crop.crop_type if crop else "")
        )

    def variety(self) -> str:
        crop = self.crop()
        return str(
            self.kdes.get("crop_variety")
            or self.kdes.get("variety")
            or (crop.variety if crop else "")
        )

    def unit(self) -> str:
        crop = self.crop()
        if self.lot is not None and self.lot.unit:
            return str(self.lot.unit)
        return str(crop.unit if crop else "")

    def product_name(self) -> str:
        crop = self.crop()
        name = str(self.kdes.get("product_name") or "")
        return name or self.commodity() or (crop.crop_type if crop else "")

    def business_name(self, subject: str) -> str:
        """Company operating the location a Location Description column refers to."""
        s = subject.lower()
        if "immediate subsequent recipient" in s:
            return str(self.kdes.get("destination") or self.kdes.get("receiver_org") or "")
        if "immediate previous source" in s:
            return str(self.kdes.get("supplier_name") or self.kdes.get("transferring_org") or "")
        if "farm where the food was harvested" in s or "harvester" in s:
            return str(
                self.kdes.get("farm_location")
                or (self.organization.name if self.organization else "")
            )
        # locations we operate (cooling, packing, receiving, shipping origin,
        # transformation, TLC source, first land-based receiver)
        return self.organization.name if self.organization else ""

    def geo(self) -> str:
        fac = self.facility
        if fac is not None and fac.latitude is not None and fac.longitude is not None:
            return f"{fac.latitude}, {fac.longitude}"
        return ""

    def tlc_source_ref(self) -> str:
        ref = str(self.kdes.get("tlc_source_reference") or "")
        if ref:
            return ref
        lot_ref = self.lot_ref
        return f"{self.base_url}/t/{lot_ref}" if self.base_url and lot_ref else ""

    def k(self, *keys: str) -> str:
        for key in keys:
            value = self.kdes.get(key)
            if value not in (None, ""):
                return str(value)
        return ""


def _fmt_date(value: str) -> str:
    """KDE dates are ISO (YYYY-MM-DD); the FDA template asks mm/dd/yyyy."""
    value = str(value or "")
    if not value:
        return ""
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00")[:10])
        return dt.strftime("%m/%d/%Y")
    except ValueError:
        return value


def _date_rule(*keys: str):
    return lambda c: _fmt_date(c.k(*keys))


# --- column helpers (defined before RULES references them) -----------------

_LOCATION_PARTS = {
    "business name": lambda c, subject: c.business_name(subject),
    "phone number": lambda c, subject: c.k("phone", "location_phone"),
    "street address or geographic coordinates": lambda c, subject: c.geo(),
    "city": lambda c, subject: c.k("city"),
    "state or region": lambda c, subject: c.k("state"),
    "state/region": lambda c, subject: c.k("state"),
    "zip or postal code": lambda c, subject: c.k("zip", "postal_code"),
    "zip/postal code": lambda c, subject: c.k("zip", "postal_code"),
    "country": lambda c, subject: c.k("country"),
}


def _location_column(c: RowContext, header: str) -> str:
    header_l = header.lower()
    part = header_l.rsplit(" - ", 1)[-1].split("(")[0].strip()
    for part_key, extractor in _LOCATION_PARTS.items():
        if part.startswith(part_key):
            subject = header_l.split(" - ", 1)[0]
            return extractor(c, subject)
    return ""


def _product_description_column(c: RowContext, header: str) -> str:
    header_l = header.lower()
    if "product name" in header_l:
        return c.product_name()
    if "brand name" in header_l:
        return c.k("brand_name")
    if "commodity" in header_l:
        return c.commodity()
    if "variety" in header_l:
        return c.variety()
    if "packaging size" in header_l:
        return c.k("packaging_size")
    if "packaging style" in header_l:
        return c.k("packaging_type")
    return ""


# --- column rules ----------------------------------------------------------
# (substring of the normalized column header -> extractor). First match wins;
# ORDER MATTERS: specific rules before generic ones. Unmatched columns stay "".

RULES: list[tuple[str, Callable[..., str]]] = [
    # --- TLC columns (specific before generic) ---
    ("new traceability lot code", lambda c: c.k("output_batch", "new_lot_ref")),
    ("traceability lot code for the ftl food used", lambda c: c.k("input_batch", "source_batch")),
    (
        "traceability lot code (which you must assign",
        lambda c: c.k("product_lot_number") or c.lot_ref,
    ),
    (
        "traceability lot code (the traceability lot code you assigned to this packed food)",
        lambda c: c.k("product_lot_number") or c.lot_ref,
    ),
    ("traceability lot code source reference", lambda c: c.tlc_source_ref()),
    ("traceability lot code", lambda c: c.lot_ref),
    # --- location description blocks ---
    ("location description", _location_column),
    # --- product description ---
    ("product description", _product_description_column),
    # --- commodity / variety / quantities / units ---
    ("commodity", lambda c: c.commodity()),
    ("species", lambda c: c.k("species", "species_name")),
    ("variety", lambda c: c.variety()),
    ("unit of measure of the food received", lambda c: c.unit()),
    ("unit of measure of packed food", lambda c: c.unit()),
    ("unit of measure for the food from this traceability lot", lambda c: c.unit()),
    ("unit of measure for the food produced", lambda c: c.unit()),
    ("unit of measure", lambda c: c.unit()),
    ("quantity of the food received", lambda c: c.k("quantity_received", "quantity")),
    ("quantity of packed food", lambda c: c.k("quantity_packed", "quantity")),
    ("quantity of the food from this traceability lot", lambda c: c.k("quantity_used")),
    ("quantity of the food produced", lambda c: c.k("quantity_produced", "quantity")),
    (
        "quantity",
        lambda c: c.k(
            "harvest_quantity",
            "quantity",
            "quantity_received",
            "quantity_packed",
            "export_quantity",
        ),
    ),
    # --- dates ---
    ("harvest date start", _date_rule("harvest_date_start")),
    ("harvest date end", _date_rule("harvest_date_end")),
    ("harvest date", _date_rule("harvest_date")),
    ("harvesting date", _date_rule("harvest_date")),
    ("cooling date", _date_rule("cooling_date")),
    ("receive date", _date_rule("receiving_date")),
    ("date you received the food", _date_rule("receiving_date")),
    ("initial packing date", _date_rule("packaging_date")),
    ("shipping date", _date_rule("dispatch_datetime", "shipping_date")),
    ("landing date", _date_rule("landing_date")),
    ("transformation completion date", _date_rule("processing_date")),
    ("date of purchase", _date_rule("purchase_date")),
    # --- field / harvest location ---
    (
        "name of the field or other growing area",
        lambda c: c.k("field_id", "harvest_location") or (c.facility.name if c.facility else ""),
    ),
    ("name of the container", lambda c: c.k("container_name")),
    ("harvest locations for the trip", lambda c: c.k("harvest_locations")),
    ("harvester business name", lambda c: c.business_name("harvester")),
    ("harvester phone number", lambda c: c.k("harvester_phone")),
    # --- packaging ---
    ("packaging size", lambda c: c.k("packaging_size")),
    ("packaging style", lambda c: c.k("packaging_type")),
    # --- reference documents ---
    ("reference document type2", lambda c: c.k("reference_document_type2")),
    ("reference document number2", lambda c: c.k("reference_document_number2")),
    (
        "reference document type",
        lambda c: c.k("reference_document_type")
        or ("Shipment ID" if c.k("shipment_id") else "Source Batch" if c.k("source_batch") else ""),
    ),
    (
        "reference document number",
        lambda c: c.k("reference_document_number") or c.k("shipment_id", "source_batch"),
    ),
    # --- brand ---
    ("brand name", lambda c: c.k("brand_name")),
]


def map_column(header: str, c: RowContext) -> str:
    header_l = header.lower()
    for substring, extractor in RULES:
        if substring in header_l:
            if extractor in (_location_column, _product_description_column):
                result = extractor(c, header)
            else:
                result = extractor(c)
            return str(result or "")
    return ""


# --- workbook builder ------------------------------------------------------


def build_fda_workbook(
    *,
    tenant: Tenant,
    organization: Organization | None = None,
    lot_refs: list[str] | None = None,
    base_url: str = "",
) -> bytes:
    """Assemble the FDA sortable spreadsheet for a tenant (optionally scoped)."""
    events = Event.objects.filter(tenant=tenant).order_by("occurred_at")
    if lot_refs:
        events = events.filter(event_lots__lot__lot_ref__in=lot_refs)
    elif organization is not None:
        events = events.filter(models_q_org(organization))
    events = events.distinct()

    rows_by_tab: dict[str, list[RowContext]] = {tab: [] for tab in FDA_CTE_COLUMNS}
    for event in events.select_related("organization", "tenant"):
        tab = SFT_TO_FDA_TAB.get(event.cte_type)
        if tab is None:
            continue
        link = (
            EventLot.objects.filter(event=event)
            .select_related("lot", "lot__organization")
            .order_by("side")
            .first()
        )
        ctx = RowContext(
            event=event, lot=link.lot if link else None, kdes=event.kdes or {}, base_url=base_url
        )
        rows_by_tab[tab].append(ctx)

    wb = openpyxl.Workbook()
    default_sheet = wb.active
    if default_sheet is not None:
        wb.remove(default_sheet)
    for tab, columns in FDA_CTE_COLUMNS.items():
        ws = wb.create_sheet(title=tab)
        ws.append(list(columns))
        for ctx in rows_by_tab[tab]:
            ws.append([map_column(header, ctx) for header in columns])

    stream = BytesIO()
    wb.save(stream)
    return stream.getvalue()


def models_q_org(organization: Organization):
    """Event scope for one organization: its own events or its lots' events."""
    from django.db.models import Q

    return Q(organization=organization) | Q(event_lots__lot__organization=organization)
