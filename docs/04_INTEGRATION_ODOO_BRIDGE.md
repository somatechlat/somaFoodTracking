# SFT-04 — Integration Specification: Odoo ERP via SOMATECH-ODOO-BRIDGE

**Document ID:** SFT-04 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Draft · **Owner:** Integration Owner · **Next review:** 2027-06-04
**Related:** ADR-SFT-003 · SRS-BRIDGE-2026-001 (`../odoo_saas_ecuador/docs/srs/SRS_SOMATECH_ODOO_BRIDGE.md`)
· SRS-VERT-AGRO-2026-001 · SFT-02 §5.7 · SFT-03 §3.3
**Pending input:** Odoo localization audit (MiMo Code agent) — findings land in §8 (OI-05)

---

## 1. Purpose

Everything SomaFoodTracking needs in order to **connect to the existing Odoo ERP** — and nothing
more. The ERP stays untouched; Soma reads business truth, contributes traceability truth, and
returns recall actions through approved workflows.

## 2. Integration Principle (ADR-SFT-003)

```
SomaCore feature code  ──X──▶  Odoo            FORBIDDEN
SomaCore feature code  ──▶ adapters/odoo ──▶ SOMATECH-ODOO-BRIDGE ──▶ Odoo 18 + l10n_ec*
```

- One channel, one audit point, one contract (SRS-BRIDGE D-08/D-09).
- The bridge authenticates **through Odoo** (`authenticate` → uid + groups): RBAC is inherited,
  there is **no second user store** (FAME/YACHAQ lesson).
- Credentials are **per-tenant secrets** (vault), never literals (SFT-09 §6).
- All payloads in transit are captured by **SomaInspect** (PIPE feature) with correlation IDs.

## 3. Tenancy Mapping

| Soma concept | Odoo concept | Rule |
|---|---|---|
| Tenant | Odoo database (1 DB = 1 tenant) | ISO-EC-09 TEN-01 pattern |
| Organization | `res.company` (+ branch structure) | `[VERIFY]` branch model at audit |
| User/RBAC | Odoo groups via bridge auth | Role mapping table (§7) |
| Reference tenant | CANNACHAIN-style tenant (cannabis crop overlay) | SRS-VERT-AGRO §3 |

## 4. Integration Flows

| # | Flow | Direction | Trigger | Sync mode |
|---|---|---|---|---|
| F1 | Master data: products/templates, UoM, companies, partners | Odoo → Soma | On change (watermark poll `write_date`) | Near-real-time, idempotent upsert |
| F2 | Lot data: `stock.lot` + agro attributes | Odoo → Soma | On change | Near-real-time |
| F3 | Stock moves (receipts, internal, delivery) | Odoo → Soma | On state change | Event → CTE mapping (§5) |
| F4 | Manufacturing/processing (MO, BOM consumption/production) | Odoo → Soma | On state change | Transformation CTEs |
| F5 | Quality checks (`l10n_ec_quality`) | Odoo → Soma | On validation | Quality Inspection CTE + evidence |
| F6 | Invoice validated (sale/purchase docs) | Odoo → Soma | On validation | Downstream genealogy links (references only) |
| F7 | Field/process events not present in Odoo | Soma (own capture) | Operator/API | Stored in Soma; optionally mirrored to Odoo agro models `[VERIFY]` need |
| F8 | Recall impact → credit-note proposal | Soma → Odoo | Recall activation | **Propose only**; fiscal documents are issued in Odoo |
| F9 | Partner profile enrichment (traceability attributes) | Soma (own) | — | Never written back to Odoo masters |

**Sync semantics:** every F1..F6 item carries `(tenant, source_model, source_id, write_date)` as
the idempotency key. Reprocessing the same Odoo record must not create duplicate events.
Watermark polling is the baseline (Odoo lacks a first-class outbound event bus); the bridge's
poll surface is used per SRS-BRIDGE (exact mechanism `[VERIFY]` — FR-BR contract pending audit).

## 5. Odoo Document → CTE Mapping

| Odoo document/flow | FoodTraze CTE | Key KDEs sourced from Odoo |
|---|---|---|
| Receipt (incoming shipment) | CTE-02 Product Receiving | Source batch, supplier, receiving date, qty, location |
| Delivery (outgoing shipment) | CTE-05 Shipping & Distribution (Dispatch) | Shipment ref, destination, qty, carrier (partner) |
| Internal transfer / custody change | Transfer of Custody | From/to org, location, batch, qty |
| Manufacturing Order | CTE-03 Processing | Input batch(es), output batch(es), method, date, qty |
| Work order + quality | CTE Quality Inspection | Status, results, inspector |
| Inventory adjustment | Reconciliation event (custom CTE type) | Delta, reason |
| Purchase order receipt lot creation | Lot creation event | Lot name, product, supplier lot ref |
| Sale invoice (validated) | Downstream link (not a CTE) | Invoice ref (RIDE/access key for display **redacted publicly**) |
| POS order | Retail sale event (optional P5+) | Store, qty, timestamp |

Cannabis crop-type tenants additionally map to OpenTHC-style seed-to-sale stages (SFT-06 §6) —
the Odoo mapping table is unchanged; stage semantics differ per crop overlay.

## 6. Quantity & Lot Reconciliation (FR-SFT-05)

- Every transformation links `input_lots[] → output_lot` with quantities + UoM normalized to a
  canonical unit per product category.
- Tolerance: configurable % per tenant; breaches raise `DiscrepancyDetected` domain events and
  appear on the integration dashboard (FR-SFT-41).
- The ERP quantity is **commercial truth**; Soma's event quantities are **traceability truth**.
  Differences are surfaced, never silently overwritten.

## 7. Role Mapping (bridge auth → Soma roles)

| Odoo group (example) `[VERIFY]` names | Soma role |
|---|---|
| Inventory / Warehouse | Logistics operator |
| Manufacturing | Process operator |
| Quality | Quality inspector |
| Sales / Invoicing | Read-only + recall participant |
| Settings / Admin | Tenant admin |
| (no Odoo group) Field user | Field operator (Soma-side identity, OIDC) |

## 8. Audit Inputs (pending — MiMo Code localization audit)

| # | Assumption to confirm | Where it matters |
|---|---|---|
| A1 | Bridge readiness (FR-BR-01..12) and its exact API surface | §4 sync mechanism |
| A2 | `stock.lot` + agro attribute schema (`l10n_ec_agro`) field mapping | SFT-06 §5 |
| A3 | Quality module event hooks (`l10n_ec_quality`) | F5 |
| A4 | Multi-company / branch model (`res.company`, `l10n_ec_vertical`) | §3 |
| A5 | Any compliance gaps in the localization that affect traceability evidence | SFT-08 |
| A6 | Secrets management practice in the deployment (`secrets/` folder precedent) | SFT-09 §6 |

## 9. Failure Handling

| Failure | Behavior |
|---|---|
| Bridge unreachable | Reads: cached master data serves portal (degradation rule, SRS-BRIDGE lesson). Writes: outbox retry with backoff; alert at SLA breach (NFR-SFT-02 ×10) |
| Schema/contract drift | SomaInspect diff flags mismatch; affected flows pause; never write garbage |
| Duplicate delivery | Idempotency keys absorb (§4) |
| Partial transformation (MO draft → done) | CTEs commit only at the Odoo state that represents the physical event (`done`) |

## 10. Contract Tests (feeds SFT-11)

- Golden-record fixtures per Odoo model in §5 mapping; bridge stub + real Odoo staging.
- Every mapping row in §5 must have ≥1 contract test before P2 exit.
- SomaInspect replay corpus doubles as regression input.
