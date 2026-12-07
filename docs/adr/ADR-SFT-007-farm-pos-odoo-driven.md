# ADR-SFT-007 — Farm POS: SomaFood front-end drives the Odoo POS

**ADR ID:** ADR-SFT-007 · **Status:** Accepted · **Date:** 2026-12-07
**Deciders:** Platform Owner (Somatech.dev) · **Supersedes requirement:** `FR-SFT-52` (SFT-02)
**Related:** SFT-24 (POS Spec & RFP), SFT-04 (Integration/Odoo Bridge), `integration/ODOO_FINANCE_POS_CONTRACT.md`
**Normative:** ISO/IEC/IEEE 42010:2011 (architecture decision), ISO 9001:2015 §7.5 (change control)

## Context
SomaFoodTracking owns master data + the full farm-to-fork traceability process; Odoo (`odoo_saas_ecuador`)
owns finance + POS + Ecuadorian SRI compliance. `FR-SFT-52` originally deferred any SomaFood POS
("no separate POS is built in v1"). The owner has since required a **Farm POS** that is "the best of all
kind in the world" — farm-specific (lot FIFO, trace QR, variable weight, margin) yet connected completely
to the existing SRI-certified Odoo POS (`l10n_ec_pos`). This is a breaking requirement change (SFT-00 §6.2).

## Decision
The SomaFood **Farm POS is a front-end that drives the existing Odoo POS** for the legal transaction.

1. **One financial source of truth: Odoo.** The SomaFood POS never keeps its own fiscal books; when a sale
   completes it drives the Odoo bridge (`create_invoice`/`post_invoice`, `pos.order`) to emit factura 01 /
   guía 06 / retención 07 and obtain the SRI **clave de acceso**.
2. **SomaFood owns the farm-first UX + traceability seam:** lot-based FIFO stock, variable quantity/weight,
   smart pricing/margin, trace QR on the receipt, hybrid offline operation, roles/permissions (segregation
   of duties), daily close, and bank-transfer reconciliation (Pichincha/Guayaquil).
3. **Two integration surfaces** (per `integration/ODOO_FINANCE_POS_CONTRACT.md`):
   - **A (SomaFood→Odoo):** MCP write tools (`register_production_lot`, `record_lab_analysis`,
     `register_trace_event`) + `create_invoice`/`post_invoice`, scoped `db` + `company_id` (RUC) + tenant.
   - **B (Odoo→SomaFood):** `pos.order`/`account.move`/`stock.picking` → CTE via
     `apps/interop/bridge/mapping.py` (idempotent `source_model:source_id:write_date`) so the sale feeds the trace.
4. **The seam that joins them:** the **production lot** (`stock.lot.name` == SomaFood lot ref) and the SRI
   **clave de acceso** (`register_trace_event.comprobante`).
5. **Mapping:** `Facility` (parcel) = `l10n_ec.agro.plot` (Option A, decided 2026-12-07); `Crop` =
   `agro.cycle`; production lot = `stock.lot`; `ProductProfile` = `product.product` (via `erp_ref`).

## Consequences
- **+** Farm-specific POS no generic vendor offers, on a legally-certified fiscal engine — no double bookkeeping.
- **+** The sale lands back in the trace chain automatically (Surface B).
- **−** Checkout-online is required to emit the SRI doc; offline sales are recorded locally and emitted when
  online (R-SFT-POS-01) — a clear "pending invoice" state is mandatory.
- **−** Depends on MiMoCode's 3 MCP write tools + `create_invoice`/`post_invoice` (frozen contract in
  `docs/plans/a2a/`). Until they land, the POS degrades gracefully to "record sale, emit later."

## Division of capacity (owner-confirmed refinement, 2026-12-07)
The split is **stage- and capacity-based**: Odoo is the company + money + inventory; SomaFood is the
best-in-class crop management, our approach, manageable via SFT and connected to Odoo.

**Odoo — 100% of its capacity (the farm's company + finance + inventory + post-harvest):**
- Company setup per farm: `res.company` + RUC, chart of accounts, fiscal regime, SRI config.
- **Inventory of record:** `stock.lot` / `stock.quant` / `stock.move`, valuation, warehouse, costing.
- **Finance:** accounting, invoicing, COGS, taxes, AR/AP, payments + **SRI** electronic invoicing.
- **Post-harvest / production** (once the crop is finished): drying, processing, packaging, production
  orders, costing (`mrp`).

**SomaFood (SFT) — our best crop management, our approach:**
- Crop lifecycle (land/parcels, planting, agronomy/JADAM, irrigation, growth stages), sensors (Voyant),
  lab analysis, traceability (CTE chain/genealogy, farm→fork), master data (ProductProfile/Variety/Facility),
  the farm-first POS (cart, FIFO lot picking, trace QR, roles, hybrid offline till) that **drives** Odoo,
  and the SOMA AI agent.

**Seam:** the production lot (`stock.lot.name` == SomaFood `lot_ref`) + SRI **clave de acceso**.
**Flow:** crop grown in SFT → harvested → enters **Odoo inventory** → sold via the SFT POS (FIFO lot
picked for the trace) → **Odoo** decrements inventory + books finance + emits the SRI voucher → sale
returns to the trace (Surface B). SomaFood's `PosLotAllocation` FIFO ledger is the **trace-lot selection /
offline stock mirror**, **not** the inventory of record (that is Odoo's `stock.quant`).

## Alternatives considered
- **Customize Odoo's POS UI** — rejected: farm UX (lot pickers, trace QR) would live in MiMoCode's repo and
  be generic; work split across repos.
- **Standalone POS that syncs to Odoo** — rejected: two sources of truth for money (revenue, taxes), which
  violates the locked boundary and would break SRI reconciliation.

## Compliance note
`FR-SFT-52` is **superseded** by this ADR and by SFT-24. `02_SRS.md` marks the change (append-only IDs; the
requirement row is annotated, never deleted — SFT-00 §6.4).
