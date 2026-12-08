# SPDX-License-Identifier: Apache-2.0
"""EPCIS 2.0 + CBV 2.0 JSON-LD export of SFT traceability events (REQ-7).

Sources of truth (verified against the ratified GS1 documents, not memory):

* EPCIS Standard 2.0 (Ratified, Jun 2022) — event model, JSON/JSON-LD binding
  (§10), normative JSON Schema ``https://ref.gs1.org/standards/epcis/2.0.0/epcis-json-schema.json``.
  Document shape: ``@context`` + ``type: "EPCISDocument"`` + ``schemaVersion`` +
  ``creationDate`` + ``epcisBody.eventList``.  ``action`` is limited to
  ADD / OBSERVE / DELETE (§7.3.2) and **TransformationEvent has no action field**
  in EPCIS 2.0 (§7.4.5 field table).  An ObjectEvent carries ``ilmd`` only with
  action ADD (§7.4.2).
* CBV Standard 2.0 (Ratified, Jun 2022) §7.1.3 business step values and §7.2.3
  disposition values — the JSON binding uses the CBV bare words (the normative
  EPCIS JSON Schema enumerates them; full ``urn:epcglobal:cbv:...`` URIs are
  rejected by that schema), which the standard JSON-LD context maps to
  ``https://ref.gs1.org/cbv/BizStep-*`` / ``https://ref.gs1.org/cbv/Disp-*``
  (owl:sameAs the ``urn:epcglobal:cbv:*`` forms).
* EPC Tag Data Standard 2.3 — LGTIN for GTIN + Batch/Lot (see
  :mod:`apps.gs1.identifiers`).  SGTINs are never fabricated: SFT lots carry
  batch/lot numbers, and the correct EPC Class URI is LGTIN.

Honesty rules:

* A CTE type without a mapping is SKIPPED and reported in the document's
  ``.../skippedEvents`` field — never given a guessed bizStep.
* Every value written into ``bizStep``/``disposition`` is a member of the CBV
  2.0 vocabularies as enumerated by the normative EPCIS 2.0 JSON Schema
  (``CBV_BIZSTEPS`` / ``CBV_DISPOSITIONS`` below, transcribed verbatim).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from apps.gs1.identifiers import (
    SFT_ID_BASE,
    lgtin_uri,
    pgln_uri,
    sgln_uri,
    user_event_uri,
    user_facility_uri,
    user_object_uri,
    user_organization_uri,
)
from apps.traceability.domain.catalog import CTE_TYPES, TRANSFER_CTE_TYPES

EPCIS_CONTEXT = "https://ref.gs1.org/standards/epcis/2.0.0/epcis-context.jsonld"

# CBV 2.0 §7.1.3 business step values (bare words of the EPCIS 2.0 JSON Schema).
CBV_BIZSTEPS = frozenset(
    {
        "accepting",
        "arriving",
        "assembling",
        "collecting",
        "commissioning",
        "consigning",
        "creating_class_instance",
        "cycle_counting",
        "decommissioning",
        "departing",
        "destroying",
        "disassembling",
        "dispensing",
        "encoding",
        "entering_exiting",
        "holding",
        "inspecting",
        "installing",
        "killing",
        "loading",
        "other",
        "packing",
        "picking",
        "receiving",
        "removing",
        "repackaging",
        "repairing",
        "replacing",
        "reserving",
        "retail_selling",
        "sampling",
        "sensor_reporting",
        "shipping",
        "staging_outbound",
        "stock_taking",
        "stocking",
        "storing",
        "transporting",
        "unloading",
        "unpacking",
        "void_shipping",
    }
)

# CBV 2.0 §7.2.3 disposition values (bare words of the EPCIS 2.0 JSON Schema).
CBV_DISPOSITIONS = frozenset(
    {
        "active",
        "available",
        "completeness_inferred",
        "completeness_verified",
        "conformant",
        "container_closed",
        "container_open",
        "damaged",
        "destroyed",
        "dispensed",
        "disposed",
        "encoded",
        "expired",
        "in_progress",
        "in_transit",
        "inactive",
        "mismatch_class",
        "mismatch_instance",
        "mismatch_quantity",
        "needs_replacement",
        "no_pedigree_match",
        "non_conformant",
        "non_sellable_other",
        "partially_dispensed",
        "recalled",
        "reserved",
        "retail_sold",
        "returned",
        "sellable_accessible",
        "sellable_not_accessible",
        "stolen",
        "unavailable",
        "unknown",
    }
)

# UN/ECE Recommendation 20 unit codes for the QuantityElement `uom` field
# (EPCIS JSON Schema pattern ^[A-Z0-9]{2,3}$).  Only units whose Rec 20 code is
# certain are mapped; unknown units are omitted and reported, never guessed.
_UOM_CODES = {
    "count": "C62",
    "each": "C62",
    "ea": "C62",
    "pcs": "C62",
    "pc": "C62",
    "unit": "C62",
    "one": "C62",
    "dozen": "DOZ",
    "doz": "DOZ",
    "g": "GRM",
    "gram": "GRM",
    "grams": "GRM",
    "kg": "KGM",
    "kgs": "KGM",
    "kilogram": "KGM",
    "kilograms": "KGM",
    "t": "TNE",
    "ton": "TNE",
    "tons": "TNE",
    "tonne": "TNE",
    "tonnes": "TNE",
    "lb": "LBR",
    "lbs": "LBR",
    "pound": "LBR",
    "pounds": "LBR",
    "l": "LTR",
    "ltr": "LTR",
    "liter": "LTR",
    "litre": "LTR",
    "ml": "MLT",
    "milliliter": "MLT",
    "millilitre": "MLT",
}

# Document-level report fields (JSON Schema `propertyNames` admits full URI keys).
SKIPPED_EVENTS_KEY = f"{SFT_ID_BASE}/epcis/skippedEvents"
WARNINGS_KEY = f"{SFT_ID_BASE}/epcis/warnings"


@dataclass(frozen=True)
class CteMapping:
    """One SFT CTE type mapped onto CBV 2.0 vocabulary values (documented in docs/21)."""

    event_type: str  # "ObjectEvent" | "TransformationEvent"
    action: (
        str | None
    )  # OBSERVE/ADD/DELETE; None — TransformationEvent has no action (EPCIS §7.4.5)
    biz_step: str  # CBV 2.0 §7.1.3 bare word
    disposition: str | None  # CBV 2.0 §7.2.3 bare word, or None (omitted => condition unchanged)
    disposition_rule: str = "fixed"  # "fixed" | "quality_status"
    epc_rule: str = ""  # EPC construction rule (documented in docs/21)
    rationale: str = ""


CTE_EPCIS_MAPPING: dict[str, CteMapping] = {
    "planting": CteMapping(
        "ObjectEvent",
        "ADD",
        "commissioning",
        "active",
        epc_rule="output lots (LGTIN if a registered GTIN links to the lot product, else CBV §8.1.4 HTTPS URI)",
        rationale="CBV §7.1.3 commissioning = first use of a class-level identifier; planting establishes "
        "the crop batch. action ADD = the class quantity is created (EPCIS §7.4.2).",
    ),
    "irrigation": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "other",
        None,
        epc_rule="lots involved in the event (outputs preferred, else inputs)",
        rationale="CBV 2.0 defines no agronomy business step; `other` is defined as 'a business step not "
        "identified by any of the values listed in the CBV'. Disposition omitted (unchanged).",
    ),
    "input_application": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "other",
        None,
        epc_rule="crop lots involved (the applied input product is a KDE, not an EPC-identified object)",
        rationale="No CBV agronomy business step exists — `other`, honestly. Disposition omitted (unchanged).",
    ),
    "harvest": CteMapping(
        "ObjectEvent",
        "ADD",
        "commissioning",
        "active",
        epc_rule="output lots (LGTIN for GTIN-backed products, else HTTPS user URI)",
        rationale="CBV §7.1.3 commissioning explicitly encompasses 'harvesting (of fruit/vegetable)' and "
        "'picking'; action ADD = harvested batch quantity created.",
    ),
    "product_receiving": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "receiving",
        "in_progress",
        epc_rule="received lots (EventLot outputs preferred, else inputs)",
        rationale="CBV receiving = an object is being received at a location (count verified against the "
        "order) — matches receipt of a supplier batch at the processor.",
    ),
    "quality_inspection": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "inspecting",
        None,
        disposition_rule="quality_status",
        epc_rule="inspected lots",
        rationale="CBV inspecting = reviewing objects for physical or documentation defects. Disposition "
        "from the quality_status KDE: conformant / non_conformant (CBV §7.2.3), omitted when "
        "the status is not recognisable.",
    ),
    "processing": CteMapping(
        "TransformationEvent",
        None,
        "creating_class_instance",
        "active",
        epc_rule="inputQuantityList = input lots, outputQuantityList = output lots (LGTIN or HTTPS user URI)",
        rationale="CBV creating_class_instance = 'an instance or increased quantity of a class-level "
        "identifier is produced' (its worked example is a batch of soda produced on a line). "
        "EPCIS 2.0 TransformationEvent has no action field (§7.4.5).",
    ),
    "packaging": CteMapping(
        "ObjectEvent",
        "ADD",
        "packing",
        "active",
        epc_rule="output lot product_lot_number (LGTIN or HTTPS user URI)",
        rationale="CBV packing = putting objects into a larger container. action ADD = the packed class "
        "quantity is created.",
    ),
    "repack": CteMapping(
        "TransformationEvent",
        None,
        "repackaging",
        "active",
        epc_rule="inputQuantityList = input lots, outputQuantityList = output lots",
        rationale="CBV repackaging = the object's packaging configuration is changed — the repack CTE "
        "conserves quantity between input and output lots (TransformationEvent).",
    ),
    "shipment_dispatch": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "shipping",
        "in_transit",
        epc_rule="dispatched lots + sourceList from the dispatching organization (PGLN or HTTPS user URI)",
        rationale="CBV shipping = the overall process of staging_outbound, loading and departing; the "
        "goods leave in transit. (CBV consigning additionally implies a change of ownership.)",
    ),
    "transportation": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "transporting",
        "in_transit",
        epc_rule="lots in transit",
        rationale="CBV transporting = moving an object from one location to another using a vehicle.",
    ),
    "transfer_of_custody": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "accepting",
        "in_transit",
        epc_rule="lots handed over + sourceList (possessing_party) from the transferring organization",
        rationale="CBV accepting = 'an object changes possession and/or ownership' — the handover itself. "
        "Goods remain in transit between the trading partners.",
    ),
    "warehouse_receiving": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "receiving",
        "in_progress",
        epc_rule="received lots",
        rationale="CBV receiving = an object is being received at a location (warehouse inbound).",
    ),
    "delivery_confirmation": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "accepting",
        "in_progress",
        epc_rule="delivered lots + sourceList from the delivering organization",
        rationale="CBV accepting's worked example is literally 'verifies the quantity and acknowledges "
        "receipt' — the proof-of-delivery moment.",
    ),
    "export_prep": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "staging_outbound",
        "in_progress",
        epc_rule="consignment lots (LGTIN only when a registered GTIN links to the lot product — the "
        "gtin KDE alone is never turned into an EPC)",
        rationale="CBV staging_outbound = an object moves to an area where it awaits pickup/export.",
    ),
    "customs_clearance": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "holding",
        "in_progress",
        epc_rule="consignment lots",
        rationale="CBV holding = an object is segregated for further review; its worked example is "
        "literally a container held 'until Customs can inspect and clear' it.",
    ),
    "import_receiving": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "receiving",
        "in_progress",
        epc_rule="received lots",
        rationale="CBV receiving = an object is being received at a location (import inbound).",
    ),
    "cooling": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "storing",
        None,
        epc_rule="cooled lots (outputs preferred, else inputs)",
        rationale="CBV 2.0 defines no cooling business step; `storing` covers controlled holding of "
        "objects at a location — the cold-chain hold after harvest (REQ-13). Disposition omitted: "
        "the business condition of the objects is unchanged.",
    ),
    "agronomic_activity": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "other",
        None,
        epc_rule="lots of the event (outputs preferred, else inputs)",
        rationale="CBV 2.0 defines no agronomy business step; `other` honestly covers farm practice "
        "records (GLOBALG.A.P./GACP activity records). Disposition omitted (unchanged).",
    ),
    "reconciliation": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "cycle_counting",
        None,
        epc_rule="lots counted",
        rationale="CBV cycle_counting = counting objects within a location to obtain an accurate "
        "inventory. Disposition omitted: the business condition of the objects is unchanged "
        "(EPCIS §7.3.6.2).",
    ),
    "lot_creation": CteMapping(
        "ObjectEvent",
        "ADD",
        "creating_class_instance",
        "active",
        epc_rule="created lot (LGTIN or HTTPS user URI)",
        rationale="CBV creating_class_instance = an instance or increased quantity of a class-level "
        "identifier is produced — a new lot record with its initial quantity.",
    ),
    "retail_sale": CteMapping(
        "ObjectEvent",
        "OBSERVE",
        "retail_selling",
        "retail_sold",
        epc_rule="sold lots",
        rationale="CBV retail_selling = point-of-sale transfer of ownership to a consumer; disposition "
        "retail_sold = product purchased by a customer.",
    ),
}

assert set(CTE_EPCIS_MAPPING) <= set(CTE_TYPES), "mapping references an unknown CTE type"


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def _tz_offset(dt: datetime) -> str:
    """EPCIS eventTimeZoneOffset (pattern ^([+]|[-])(HH:MM|14:00)$)."""
    offset = dt.utcoffset() or timedelta(0)
    total = int(offset.total_seconds() // 60)
    sign = "+" if total >= 0 else "-"
    total = abs(total)
    return f"{sign}{total // 60:02d}:{total % 60:02d}"


def _quantity_element(
    epc: str, quantity: Decimal | float | None, unit: str, warnings: list, event_id: str
) -> dict:
    element: dict = {"epcClass": epc}
    if quantity is None:
        return element
    element["quantity"] = float(quantity)
    if unit:
        code = _UOM_CODES.get(unit.strip().lower())
        if code:
            element["uom"] = code
        else:
            warnings.append(
                {
                    "event_id": event_id,
                    "reason": "uom-not-in-uncefact-rec20",
                    "detail": f"unit '{unit}' has no certain UN/ECE Rec 20 code; quantity exported without uom",
                }
            )
    return element


class _ExportContext:
    """Per-export caches (Gtin/Gln lookups) so the build stays at O(lots + events)."""

    def __init__(self, tenant):
        from apps.gs1.models import Gln, Gtin

        self.tenant = tenant
        self._gtin_by_product: dict[str, Gtin] = {}
        for gtin in Gtin.objects.filter(tenant=tenant).exclude(product=None).order_by("id"):
            self._gtin_by_product.setdefault(str(gtin.product_id), gtin)
        self._gln_by_facility: dict[str, Gln] = {}
        self._gln_by_org: dict[str, Gln] = {}
        for gln in Gln.objects.filter(tenant=tenant).order_by("id"):
            if gln.facility_id and str(gln.facility_id) not in self._gln_by_facility:
                self._gln_by_facility[str(gln.facility_id)] = gln
            if gln.organization_id and str(gln.organization_id) not in self._gln_by_org:
                self._gln_by_org[str(gln.organization_id)] = gln

    def lot_epc(self, lot) -> str:
        """LGTIN when the lot's product has a registered GTIN (validated + company
        prefix known), otherwise a CBV 2.0 §8.1.4 HTTPS user-vocabulary URI.

        Never fabricates a SGTIN/LGTIN: unvalidated strings such as the
        catalog's free-text `ProductProfile.gtin` or a `gtin` KDE are ignored.
        """
        if lot.product_id:
            gtin = self._gtin_by_product.get(str(lot.product_id))
            if gtin is not None:
                return lgtin_uri(gtin.gtin, gtin.company_prefix, lot.lot_ref)
        return user_object_uri(lot.lot_ref)

    def location_ids(self, event) -> tuple[str | None, str | None]:
        """(readPoint.id, bizLocation.id) — SGLN/PGLN when a GLN is registered
        for the facility/organization, else the CBV §8.1.4 HTTPS URL form."""
        if event.facility_id:
            gln = self._gln_by_facility.get(str(event.facility_id))
            uri = (
                sgln_uri(gln.gln, gln.company_prefix, gln.extension)
                if gln
                else user_facility_uri(str(event.facility_id))
            )
            return uri, uri
        if event.organization_id:
            gln = self._gln_by_org.get(str(event.organization_id))
            uri = (
                pgln_uri(gln.gln, gln.company_prefix)
                if gln
                else user_organization_uri(str(event.organization_id))
            )
            return None, uri
        return None, None

    def party_uri(self, organization_id) -> str:
        gln = self._gln_by_org.get(str(organization_id))
        return (
            pgln_uri(gln.gln, gln.company_prefix)
            if gln
            else user_organization_uri(str(organization_id))
        )


def _disposition_for(mapping: CteMapping, event) -> str | None:
    if mapping.disposition_rule == "quality_status":
        status = str((event.kdes or {}).get("quality_status", "")).strip().lower()
        if not status:
            return None
        if "non" in status or "fail" in status or "reject" in status:
            return "non_conformant"
        if "pass" in status or "conform" in status or status in {"ok", "good"}:
            return "conformant"
        return None
    return mapping.disposition


def _event_json(event, mapping: CteMapping, ctx: _ExportContext, warnings: list) -> dict:
    # Quantities travel on the EventLot link (per-event quantity); the Lot row is
    # the fallback when the link carries no quantity.
    links = list(event.event_lots.all())
    outputs = [lk for lk in links if lk.side == "output"]
    inputs = [lk for lk in links if lk.side == "input"]
    read_point, biz_location = ctx.location_ids(event)

    def _elements(side_links):
        return [
            _quantity_element(
                ctx.lot_epc(lk.lot),
                lk.quantity if lk.quantity is not None else lk.lot.quantity,
                lk.unit or lk.lot.unit,
                warnings,
                event.id,
            )
            for lk in side_links
        ]

    doc: dict = {
        "type": mapping.event_type,
        "eventTime": _iso(event.occurred_at),
        "recordTime": _iso(event.recorded_at),
        "eventTimeZoneOffset": _tz_offset(event.occurred_at),
        "eventID": user_event_uri(event.id),
        "bizStep": mapping.biz_step,
    }
    disposition = _disposition_for(mapping, event)
    if disposition is not None:
        doc["disposition"] = disposition

    if mapping.event_type == "TransformationEvent":
        # EPCIS 2.0 §7.4.5: TransformationEvent has NO action field.  With a
        # transformationID present at least one input or output is required.
        doc["transformationID"] = user_event_uri(event.id)
        if inputs:
            doc["inputQuantityList"] = _elements(inputs)
        if outputs:
            doc["outputQuantityList"] = _elements(outputs)
        if not inputs and not outputs:
            warnings.append(
                {
                    "event_id": event.id,
                    "reason": "transformation-without-inputs-or-outputs",
                    "detail": "TransformationEvent exported with neither input nor output quantity list",
                }
            )
    else:
        doc["action"] = mapping.action
        what = outputs or inputs
        if what:
            doc["quantityList"] = _elements(what)
        else:
            doc["epcList"] = []
            warnings.append(
                {
                    "event_id": event.id,
                    "reason": "event-without-lots",
                    "detail": "ObjectEvent exported with an empty object list (no EventLot rows)",
                }
            )
        if event.id and event.cte_type in TRANSFER_CTE_TYPES and event.organization_id:
            doc["sourceList"] = [
                {
                    "type": "possessing_party",
                    "source": ctx.party_uri(event.organization_id),
                }
            ]

    if read_point:
        doc["readPoint"] = {"id": read_point}
    if biz_location:
        doc["bizLocation"] = {"id": biz_location}
    return doc


def build_epcis_document(tenant, events) -> dict:
    """Build the EPCIS 2.0 JSON-LD document for one lot.

    `events` are the traceability Events touching the lot, in occurrence order.
    Unmapped CTE types are skipped and reported under `SKIPPED_EVENTS_KEY`;
    degradations are reported under `WARNINGS_KEY`.
    """
    from django.db.models import prefetch_related_objects

    events = list(events)
    prefetch_related_objects(events, "event_lots__lot")
    ctx = _ExportContext(tenant)
    event_list: list[dict] = []
    skipped: list[dict] = []
    warnings: list[dict] = []
    for event in events:
        mapping = CTE_EPCIS_MAPPING.get(event.cte_type)
        if mapping is None:
            skipped.append(
                {
                    "event_id": event.id,
                    "cte_type": event.cte_type,
                    "reason": "cte-type-not-mapped-to-cbv",
                    "detail": "No CBV 2.0 mapping exists for this CTE type; the event was NOT exported "
                    "rather than given an invented bizStep.",
                }
            )
            continue
        event_list.append(_event_json(event, mapping, ctx, warnings))

    document = {
        "@context": [EPCIS_CONTEXT],
        "type": "EPCISDocument",
        "schemaVersion": "2.0.0",
        "creationDate": datetime.now(UTC).isoformat(),
        "epcisBody": {"eventList": event_list},
    }
    if skipped:
        document[SKIPPED_EVENTS_KEY] = skipped
    if warnings:
        document[WARNINGS_KEY] = warnings
    return document
