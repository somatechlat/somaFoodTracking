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

## 8. Odoo Localization Audit — CONFIRMED findings (2026-12-06, closes OI-05)

Source: full survey of `../odoo_saas_ecuador` (Odoo 18 EC localization, 22 `l10n_ec_*` addons +
`mcp_server/` bridge). Assumptions A1–A6 from the earlier draft are now **confirmed**:

| # | Assumption | Finding | Where it matters |
|---|---|---|---|
| A1 | Bridge readiness + API surface | **Confirmed.** Three surfaces: (A) HTTP/JSON bridge `bridge_http.py`/`bridge.py` — **read-only** (KPIs, list, detail, `/api/trace/lote/<id>` genealogy+recall, wizard); (B) MCP gateway `server.py`/`tools.py` — 18 write tools (`create_invoice`, `post_invoice`→49-digit clave+SRI status, `create_credit_note`, `record_payment`, `create_partner`, `get_stock_level`…); (C) Odoo JSON-RPC/XML-RPC (`odoo_client.py`). RBAC deny-by-default from Odoo groups; token carries tenant `db`. | §4 |
| A2 | `stock.lot` + agro attribute schema | **Confirmed.** `l10n_ec_agro/models/stock_lot.py`: `l10n_ec_crop_type`, `l10n_ec_variety`, `l10n_ec_cycle_id`, `l10n_ec_harvest_date`, `l10n_ec_lab_state`, `l10n_ec_sanitary_reg`, `l10n_ec_analysis_ids`. Lab-fail gate blocks outbound moves. | SFT-06 §5 |
| A3 | Quality module event hooks | **Confirmed.** `l10n_ec_quality` = manual QC points/checks (pass/fail). No write MCP tool yet. | F5 |
| A4 | Multi-company / branch model | **Confirmed.** **1 Odoo DB = 1 tenant = 1 RUC**; per-company `res.company.vat` (RUC) + `l10n_ec_certificate`. **Farms (`l10n_ec.agro.plot`) belong to a company — NOT a separate tenant.** "Per-farm" scoping is app-level (SomaFood org), mapped to a company/RUC. | §3, FR-SFT-67 |
| A5 | Compliance gaps affecting traceability | **Confirmed gaps:** RIDE PDF absent (deferred), ECUAPASS stub (`NotImplementedError`), two retention models, guía (06) XSD validation unproven. Factura (01) is **live-certified** (AUTORIZADO 2026-12-04). | SFT-08 |
| A6 | Secrets management | **Confirmed.** Per-tenant secrets policy; open hardening P0-3 (p12/backup encryption). | SFT-09 §6 |

**Integration gap for C8 commerce (FR-SFT-67/68):** the bridge is **read-only for trace** and has
**no write tools** for agro traceability (no `create_lot` / `record_lab_analysis` /
`register_trace_event` — planned P4 in SRS-BRIDGE §7). To register production lots + trace events,
either (a) Odoo exposes those write tools, or (b) SomaFood writes via Odoo JSON-RPC to `stock.lot` /
`l10n_ec.agro.analysis` / `l10n_ec.agro.trace_event` (the last is append-only — matches our
audit + Hyperledger requirement). This is the open contract question with the Odoo agent
(A2A `docs/plans/a2a/`, handoff `odoo-saas-ecuador-somafood-integration-coordination.md`).

## 8.1 Commerce flows (C8, FR-SFT-67/68) — per user · per farm · per RUC

| # | Flow | Direction | Mechanism | Scoping |
|---|---|---|---|---|
| F10 | Sell + emit SRI factura (01) / guía de remisión (06) | Soma (TypeScript client `soma-ts/`) → Odoo | MCP `create_invoice` + `post_invoice` (→ clave de acceso + SRI status) | per user · per farm · per RUC (company) |
| F11 | Register production lot | Soma → Odoo | `stock.lot` + agro attrs (via write tool or JSON-RPC — see gap above) | per farm |
| F12 | Transport (guía de remisión) | Soma → Odoo | `l10n_ec_stock` `stock.picking` (driver/vehicle/reason) | per RUC |
| F13 | On-chain review (later) | Odoo ↔ Hyperledger | Verify event hashes anchored by FR-SFT-66 via the ledger port `verify()` | per tenant |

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
