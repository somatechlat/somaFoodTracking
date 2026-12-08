# SFT-06 — Data Model: CTE/KDE, Lots, Genealogy & Reference Data

**Document ID:** SFT-06 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Draft · **Owner:** Requirements Owner · **Next review:** 2027-06-04
**Normative:** ISO 22005:2007 (traceability), GS1 General Specifications, ISO/IEC/IEEE 29148
**Model source:** FoodTraze CTE/KDE catalog (foodtraze.com) — canonical for non-cannabis categories;
OpenTHC seed-to-sale semantics — cannabis overlay only.

---

## 1. Traceability Principle (ISO 22005)

One-up/one-down linkage plus full internal history: for every lot the system can answer *what came
in, what happened, what went out, to whom* — and the inverse. The atomic unit is the **lot**
(`stock.lot` in Odoo + agro/trace attributes in Soma).

## 2. Event Envelope (canonical JSON — schema in `schemas/` at P1)

```json
{
  "event_id": "evt_01J...",            // ULID, globally unique
  "tenant": "tenant_cannachain",
  "cte_type": "harvest",               // §3 catalog
  "occurred_at": "2026-12-04T10:15:00-05:00",
  "recorded_at": "2026-12-04T10:17:22Z",
  "actor": {"user_ref": "u_123", "org_ref": "org_farm_norte"},
  "location": {"facility_ref": "fac_lote_3", "geo": {"lat": -2.17, "lon": -79.92}},
  "inputs":  [{"lot_ref": "lot_2026_0001", "qty": 120.0, "uom": "kg"}],
  "outputs": [{"lot_ref": "lot_2026_0117", "qty": 95.0,  "uom": "kg"}],
  "kdes": {"harvest_date": "2026-12-04", "field_id": "L3", "method": "manual"},
  "evidence": [{"hash": "sha256:...", "uri": "s3://...", "type": "lab_report"}],
  "source": {"system": "odoo", "model": "stock.picking", "id": "WH/IN/00421", "write_date": "..."},
  "prev_hash": "sha256:...", "hash": "sha256:..."
}
```

- `hash` chain over events per tenant = tamper evidence (NFR-SFT-15, ADR-SFT-001).
- `source` is present for every event derived from Odoo (FR-SFT-38); `source.system = "manual"` or
  `"api"` for native capture. Events are **append-only**; corrections are new compensating events.

## 3. CTE Catalog (FoodTraze model — canonical)

| Stage | CTE | Required KDEs (summary per foodtraze.com) |
|---|---|---|
| Producer | **Planting** | Farm location, crop type, crop variety, field identifier, planting date |
| Producer | **Irrigation** | Irrigation method, water source, irrigation date, water quantity |
| Producer | **Input Application** | Input type, product name, application date, quantity applied |
| Producer | **Harvest** | Harvest date, harvest quantity, batch ID, harvest location |
| Processor | **Product Receiving** | Source batch, supplier name, receiving date, quantity received |
| Processor | **Quality Inspection** | Inspection date, quality status, test results, inspector name |
| Processor | **Processing** | Processing method, processing date, input batch, output batch |
| Processor | **Packaging** | Packaging date, packaging type, product lot number, quantity packed |
| Logistics | **Shipment Dispatch** | Shipment ID, dispatch datetime, dispatch location, batch/lot, qty+unit, carrier, destination |
| Logistics | **Transportation & Transit** | Shipment ID, vehicle ID, origin/destination, route, departure, status, temp/humidity (if monitored) |
| Logistics | **Transfer of Custody** | Shipment ID, transferring org, receiving org, handover datetime, location, batch, qty, custody confirmation |
| Logistics | **Warehouse Receiving** | Shipment ID, warehouse/location, receiving datetime, supplier/dispatch ref, batch, qty, inspection status, discrepancies |
| Logistics | **Delivery Confirmation** | Shipment ID, delivery datetime/location, receiver org, batch, qty delivered, PoD ref, status |
| Export/Import | **Export Consignment Prep** | Consignment ID, product name + GTIN, source batch, export qty, country of origin, exporter ID |
| Export/Import | **Customs Clearance** | Customs declaration ref, clearance date, country, HS code, status, document refs |
| Export/Import | **Import Receiving** | Import consignment ID, receiving date/facility, source shipment, batch, qty + inspection status |
| Consumer | **QR Scan / Verification / Info Access** | Scan events (opt-in, FR-SFT-15) — portal-side, not chain events |

SFT extends the FoodTraze baseline with six further catalog types: `cooling` +
`agronomic_activity` (REQ-13: cold-chain and GLOBALG.A.P./GACP practice records), `repack`,
`lot_creation`, `reconciliation` and `retail_sale`. The normative list is `CTE_TYPES` in
`apps/traceability/domain/catalog.py`; their CBV 2.0 bindings are documented in
`docs/21_GS1_LAYER.md` (mapping table rows 1–22).

KDE sets are **configurable per tenant/product** (FR-SFT-02): the table above is the baseline
profile; packs (SFT-08) tighten or extend it.

## 4. Lot Model & Genealogy

| Entity | Key fields | Notes |
|---|---|---|
| `Lot` | lot_ref (ULID), erp_ref (`stock.lot` id), product_ref, qty, uom, status, created_by_cte | One Odoo lot ↔ one Soma lot |
| `LotLink` | parent_lot, child_lot, link_type (split/merge/transform/repack), event_id | Genealogy edges |
| `Shipment` | shipment_ref, legs[], status | Aggregates logistics CTEs |
| `Transformation` | input_lots[], output_lots[], method, event_id | FR-SFT-05 quantities |

**Genealogy queries (FR-SFT-04):**
- *Upstream*: inputs of this lot → their inputs → origin CTEs (planting/harvest).
- *Downstream*: derived lots → shipments → receiving orgs → Odoo invoice references.
- Implementation: CQRS-lite read model (closure table or recursive CTE), refreshed via outbox
  (SFT-03 §3.2).

## 5. Odoo Anchor Fields (mapping source: `l10n_ec_agro` SRS) `[VERIFY]` at audit

| Soma | Odoo | Note |
|---|---|---|
| Lot.erp_ref | `stock.lot.id` / `name` | Stable external ID |
| Product.product_ref | `product.product.id` (+ `default_code`) | Master anchor |
| Organization | `res.company` | §3 tenant mapping |
| Partner | `res.partner` | Supplier/customer anchors (SomaDirectory enriches, never writes back) |
| Invoice reference | `account.move` (name + access key) | Redacted in public portal |
| Cycle/cultivo | agro cycle/lot attributes | Crop as **data** (FR-SFT-07) |
| Analysis/analyte | `l10n_ec.agro.analysis` | Lab results → Quality Inspection KDEs |

## 6. Cannabis Crop-Type Overlay (OpenTHC semantics — ONLY for cannabis tenants)

For tenants whose crop type is cannabis (e.g. CANNACHAIN reference tenant), stage semantics and
reference data extend the base model **as configuration, never schema**:

| Overlay element | Content | OpenTHC source |
|---|---|---|
| Seed-to-sale stages | planting → propagation → vegetative → flowering → harvest → drying/curing → testing → processing/packaging → transfer → sale | /app |
| Strain/variety catalog | SomaVDB cannabis strain records (lineage, chemotype) | VDB |
| License directory | License number, type, expiry, region — tracked per org | Directory (`/dir`) |
| Transfer/manifest semantics | Regulatory-style transfer documents between licensed orgs | BONG normalization targets |
| Test panel analytes | THC/CBD potency, pesticides, mycotoxins, heavy metals (analyte rows, generic mechanism) | SRS-VERT-AGRO §2 |

Non-cannabis categories: **no overlay** — FoodTraze model exactly.

## 7. Reference Data Services

| Service | Content | ID strategy | License |
|---|---|---|---|
| SomaVDB | Cultivar/variety catalog (crop-agnostic; cannabis strains for overlay tenants) | Stable internal IDs + external refs | Open license `[VERIFY]` |
| SomaPDB | Product interchange profiles: identity (GTIN), attributes, category, pack sizes | GTIN where applicable | Open license `[VERIFY]` |
| SomaDirectory | Orgs, facilities, licenses, contacts | Org ULIDs anchored to Odoo partners | Tenant data |

## 8. GS1 Alignment (FR-SFT-09, FR-SFT-14)

- Product: GTIN (SomaPDB); Lot: traceability lot code; Item: SGTIN where serialized.
- QR: **GS1 Digital Link URI** (`https://id.gs1.org/01/{gtin}/10/{lot}`-class syntax) resolved by
  our redirect service (FR-SFT-14) → SomaStory page.
- DPP export (FR-SFT-36) references the same identifiers.

## 9. Immutability & Evidence (ADR-SFT-001)

- Event store rows are append-only; `prev_hash/hash` chain per tenant; periodic batch anchor to
  the FoodTraze Fabric network when blockchain track is enabled (event batch Merkle root).
- Evidence objects: content-addressed (SHA-256), stored in S3-compatible storage; events reference
  hashes — evidence substitution is detectable.

## 10. Validation Rules (Specification pattern)

Baseline rules enforced at commit (FR-SFT-02):
1. All required KDEs for the CTE type present and schema-valid.
2. Input/output lots exist (or are created by this event) and belong to the tenant.
3. Quantity conservation within tolerance (FR-SFT-05) for transformations.
4. `occurred_at` within allowed skew of `recorded_at` (late events flagged, not rejected).
5. Duplicate `source(system, model, id, write_date)` rejected idempotently.

## 11. FSMA 204 Mapping (REQ-1)

**Purpose (REQ-1):** the explicit 1:1 mapping between the 7 Critical Tracking Events (CTEs) of the
FDA Food Traceability Rule [FDA-FTR] (21 CFR 1 Subpart S; records provisions 1.1325-1.1350) and the
SFT CTE catalog defined in `apps/traceability/domain/catalog.py` (22 types; summary in section 3).
Catalog keys are the ingest identifiers validated at commit (`unknown_cte_type` is rejected,
`missing_kde` enforces each type's `required_kdes`); they are the normative names for API payloads
and compliance exports (REQ-4, REQ-7, REQ-9).

**Coverage legend:**
- **Complete** - every required FTR KDE for the CTE is captured by an SFT required KDE.
- **Partial** - core KDEs are captured as required KDEs; remaining KDEs are satisfied only via lot
  genealogy (input/output lot links), Directory org/facility anchors, or envelope metadata
  (`Event.facility`, `Event.external_ref`, `Event.source`) and are not required KDEs in the
  baseline profile.
- **GAP** - no catalog type covers the FTR CTE.

| FTR CTE | Record provision | SFT CTE type(s) (catalog key) | Coverage | FTR required KDEs -> SFT capture |
|---|---|---|---|---|
| Harvesting | 1.1325(a) | `harvest` | Partial | Commodity + variety -> `Lot.product` / `Lot.variety` (FKs, not KDEs); quantity + UOM -> `harvest_quantity` (+ `EventLot.unit`); farm location + field/growing-area (or aquaculture container) name -> `harvest_location` + envelope `location.facility_ref` / `geo`; harvest date -> `harvest_date`; TLC -> lot link (`batch_id` = lot_ref); immediate subsequent recipient + reference document -> logistics CTEs / `Event.external_ref` |
| Cooling (before initial packing) | 1.1325(b) | `cooling` (REQ-13, delivered 2026-12-08) | Partial | Cooling date -> `cooling_date`; cooling location -> `cooling_location` + envelope `location.facility_ref`; cold-chain measurements -> `temperature_c` + `duration_hours` (beyond FTR: measured air temperature and cooling duration); TLC -> lot links (`batch_id` = lot_ref); quantity -> `EventLot` rows; immediate subsequent recipient + reference document -> logistics CTEs / `Event.external_ref` |
| Initial packing | 1.1330 | `packaging` (+ `lot_creation`) | Partial | New TLC -> `product_lot_number` / `lot_creation.lot_name` (section 12); packing date -> `packaging_date`; packed quantity -> `quantity_packed` (+ `EventLot.unit`); product description -> `lot_creation.product_name` / `Lot.product`; packing location (TLC source) -> envelope `location.facility_ref`; upstream farm/harvester/cooling info -> genealogy via input `lot_ref` rather than repeated KDEs; harvester phone/contact + reference document -> Directory anchor / `Event.external_ref` |
| First land-based receiving (food obtained from a fishing vessel) | 1.1335 | **GAP** - no dedicated type (generic receiving only: `product_receiving`, `warehouse_receiving`, `import_receiving`) | **GAP** | Generic receiving types capture receiving date/location/quantity, but none captures species/market name, harvest date range, or NMFS Ocean Geographic Code / FAO fishing-area locations, nor vessel-food TLC assignment semantics. Closing tracks: REQ-10 (GDST seafood KDEs) and a dedicated type; treat as GAP for FTL seafood products |
| Shipping | 1.1340 | `shipment_dispatch` (+ `transportation`, `transfer_of_custody`, `delivery_confirmation`) | Partial | TLC + quantity/UOM -> `batch` / `quantity` / `unit` + lot links; ship date -> `dispatch_datetime`; ship-from location -> `dispatch_location`; immediate subsequent recipient -> `destination` (+ `transfer_of_custody.receiving_org`); product description -> `Lot.product`; TLC source location/ref + reference document -> envelope `location` / `Event.external_ref` |
| Receiving | 1.1345 | `product_receiving` (processor intake) / `warehouse_receiving` (logistics) | Partial | TLC -> `source_batch` / `batch` + lot links; quantity -> `quantity_received` / `quantity` (+ `EventLot.unit`); receiving date -> `receiving_date` / `receiving_datetime`; receive location -> `warehouse_location` + envelope `location`; immediate previous source -> `supplier_name` / `dispatch_reference` (org anchor in Directory); product description, TLC source ref, reference document -> `Lot.product`, `Event.external_ref` |
| Transformation | 1.1350 | `processing` (+ `repack`; `packaging` / `lot_creation` for the output code) | Partial | Input TLCs + quantity used per lot -> `input_batch` + `EventLot` input rows; new output TLC -> `output_batch` / `lot_creation` + `EventLot` output rows (quantity conservation enforced: `CONSERVATION_CTE_TYPES`, FR-SFT-05); transformation date -> `processing_date`; transformation description -> `processing_method`; transformation location (TLC source) -> envelope `location.facility_ref`; reference document -> `Event.external_ref` |

**GAPs (explicit):**
1. **Cooling CTE - CLOSED (REQ-13, delivered 2026-12-08).** The catalog now defines `cooling`
   with cold-chain required KDEs `cooling_date`, `cooling_location`, `temperature_c` and
   `duration_hours` (quantity-conserving; bound to crop-pack record code `C`). Any remaining
   partiality is envelope-level (recipient/document), the same pattern as the other CTE rows.
2. **First land-based receiving** - no dedicated catalog type; only generic receiving types apply.
   Tracked alongside REQ-10 (GDST seafood extension) in `docs/14_RFP_ISO_BENCHMARK.md`. Until a
   dedicated type exists, FTL seafood flows do not meet 1.1335.

All other FTR CTEs are covered with partial-to-substantial fidelity; the residual partials are
required-KDE/profile tightening (FR-SFT-02 compliance packs), not missing events.

**FoodTraze extensions beyond the FTR 7** (REQ-1: these extend the FTR set; they never replace it):

| Extension group | Catalog keys | Rationale |
|---|---|---|
| Producer crop cycle | `planting`, `irrigation`, `input_application` | Farm-console lifecycle (REQ-12); GlobalG.A.P./EUDR evidence (CM-SFT-04/06) |
| Processor detail | `quality_inspection`, `repack`, `lot_creation` | QA records; repack is within FTR "transformation" scope but modeled separately (conservation-aware); explicit lot minting |
| Logistics detail | `shipment_dispatch`, `transportation`, `transfer_of_custody`, `warehouse_receiving`, `delivery_confirmation` | Finer granularity than FTR shipping/receiving: legs, custody handovers, proof of delivery |
| Trade | `export_prep`, `customs_clearance`, `import_receiving` | Export/import chain (outside FTR scope) |
| Odoo bridge / consumer | `reconciliation`, `retail_sale` | Inventory reconciliation (SFT-04 section 5); consumer sale (outside FTR CTE scope) |

FTR special sub-cases (sprouts seed records 1.1330(b); receipt from rule-exempt persons
1.1330(c)/1.1345(b)) are not separate catalog types; they are captured as per-product KDE profiles
(FR-SFT-02 compliance packs). Applicability per tenant remains `[VERIFY]` (SFT-08 policy).

## 12. Traceability Lot Code (TLC) Assignment Rules (REQ-2)

**Identity.** The SFT Traceability Lot Code is `Lot.lot_ref` (`apps/traceability/models.py`): the
external lot identifier carried in every event lot reference (`lot_ref` on `inputs`/`outputs`) and
in KDE fields such as `packaging.product_lot_number` and `lot_creation.lot_name`. The internal key
`Lot.id` (prefixed ULID) is system-internal and MUST NOT be used as the TLC. GS1 alignment:
`lot_ref` is the batch/lot component of the GS1 Digital Link (section 8).

**N1 - Assignment points.** A TLC MUST be assigned exactly when [FDA-FTR] 21 CFR 1.1320(a) requires
it, i.e. at the three chain stages below. The SFT event types marking these stages are:

| FDA stage (1.1320(a)) | SFT minting event (catalog key) | TLC carrier |
|---|---|---|
| Initial packing of a raw agricultural commodity (other than food from a fishing vessel) | `packaging` (with `lot_creation` when explicitly minting) | `product_lot_number` / `lot_name` -> new `Lot.lot_ref` |
| Transformation of a food | `processing`, `repack` (output side) | `output_batch` -> new `Lot.lot_ref`; input lots keep their codes |
| First land-based receiving of food obtained from a fishing vessel | generic receiving types (`product_receiving`, `warehouse_receiving`, `import_receiving`) - dedicated type is a GAP (section 11) | `source_batch` / `batch` -> `Lot.lot_ref` assigned at receipt |

**N2 - No new TLC on other activities.** Per 1.1320(b) a new TLC MUST NOT be established when
conducting other activities (e.g. shipping). `shipment_dispatch`, `transportation`,
`transfer_of_custody`, `delivery_confirmation` and `retail_sale` therefore MUST reference existing
lot_refs only. (Policy; not a code-level restriction today - see status table.)

**N3 - Uniqueness scope.** A TLC is unique **per tenant**: database constraint `uniq_lot_ref` on
(`tenant`, `lot_ref`) (`apps/traceability/models.py`). The same lot_ref may exist in different
tenants; lot resolution is performed strictly within the event's tenant
(`record_event._resolve_lot`), so cross-tenant references cannot be linked.

**N4 - Immutability.** Once a `lot_ref` is referenced by a recorded event it MUST NOT change
meaning: no renaming and no reuse for a different product identity. Tamper evidence: the envelope
payload hashed into the per-tenant chain includes `inputs`/`outputs` with their lot_refs
(`record_event`), and `raw_envelope` preserves the submitted document; retroactive changes to
event-lot links are therefore detectable. Field-level enforcement (making `lot_ref` non-editable)
is not yet in place - immutability is currently policy plus hash-chain detectability.

**N5 - Linkage.** Every lot entry of an event MUST carry `lot_ref` (validation error
`missing_lot_reference`, `apps/traceability/domain/events.py`); every referenced lot is resolved or
created within the tenant (`record_event._resolve_lot`, get-or-create on `tenant`+`lot_ref`) and
linked to the event by `EventLot` rows (side = input/output, quantity, unit). Genealogy (section 4)
is derived exclusively from these links.

**Implementation status (code vs policy):**

| Rule | Status | Evidence / location |
|---|---|---|
| N3 - uniqueness per tenant | Enforced in code | `UniqueConstraint("tenant", "lot_ref")` (`uniq_lot_ref`) in `apps/traceability/models.py` |
| N5 - `lot_ref` required on every lot entry; event-lot linkage | Enforced in code | `validate_envelope` (`missing_lot_reference`); `EventLot` rows written by `record_event` |
| N5 - every event references at least one lot | Policy (documentation) | The envelope currently permits zero lot entries; per-product FTL profiles (FR-SFT-02 packs) may tighten |
| TLC resolution/creation within tenant | Enforced in code | `record_event._resolve_lot` (get-or-create by `tenant` + `lot_ref`) |
| N1 - TLC assigned only at packing / transformation / first land-based receiving | Partially enforced | `packaging`, `lot_creation`, `processing`, `repack` carry the minting semantics, but `_resolve_lot` creates a `Lot` row on first reference by ANY event type (e.g. shipping); stage-restricted minting is documentation policy today |
| N2 - no new TLC on shipping etc. | Policy (documentation) | See row above |
| N4 - immutability of `lot_ref` | Policy + tamper evidence | Hash chain over the event payload (includes lot_refs), append-only event store (ADR-SFT-001); no field-level lock |
| TLC source location + reference document KDEs (1.1330-1.1350) | Partial | `Event.facility`, `Event.external_ref`, `Event.source` fields exist; not required KDEs in the baseline profile |
