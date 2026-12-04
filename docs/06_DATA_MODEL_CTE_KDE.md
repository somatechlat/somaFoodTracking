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
