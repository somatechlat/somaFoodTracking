# SPDX-License-Identifier: Apache-2.0
# 33 — SomaPos (Farm): Build-Ready Product Specification — Farm-Gate POS

**Document ID:** SFT-33 · **Version:** 1.1 · **Date:** 2026-12-08
**Author:** SomaFoodTracking project team · **Owner:** Platform Owner
**Status:** Approved-for-build · **Review cycle:** every 6 months (next review 2027-06-08), or on
any change to the sale lifecycle, the Odoo POS seam, or an SRI document rule
**Normative:** ISO 9001:2015 §7.5 · ISO/IEC/IEEE 29148:2018 · ISO 22005:2007 (lot traceability) ·
Ecuadorian SRI rules (factura 01 · nota de crédito 04 · RCV Art. 15) — **fiscal truth owned by
Odoo**, this document asserts system behavior only
**Related:** `docs/24_POS_SPEC_AND_RFP.md` (FR-SFT-70…110, NFR-SFT-16…22, A5 UI/UX, A6 SRI-data
rule, A7 add-client, benchmark, risks) · `docs/integration/ODOO_FINANCE_POS_CONTRACT.md`
(SOMA-INT-ODOO-001 — surfaces A/B, lot + clave de acceso seam) ·
`docs/32_SOMAFOODTRACKING_SPEC.md` (the agriculture module spec) ·
`docs/30_ARCHITECTURE_AND_RESILIENCE.md` · `docs/31_INDUSTRY_CAPABILITY_MATRIX.md` (§7 POS
matrix, §5 Soma Market) · **ADR-SFT-007** (farm POS drives the Odoo POS) · ADR-SFT-003 ·
ADR-SFT-006

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 1.0 | 2026-12-08 | SomaFoodTracking project team | Initial issue — positioning (farm-gate POS, offline-first, ADR-SFT-007 Odoo-driven fiscal truth); sale lifecycle + FIFO allocation + add-client diagrams (Mermaid + ASCII); screen-by-screen specification (Login/PIN · Dashboard · Register/checkout · Payment · Receipt/reprint · Customers · Products · Stock/lots · Shift close · Sync queue · Settings); entity/data model summary; SomaFoodTracking + SomaMarketplace interaction; open risks (R-SFT-POS-06 payment codes ⛔) |
| 1.1 | 2026-12-08 | SomaFoodTracking project team | Re-issued at full build-ready depth: every screen contract at field/action/state/**event**/audit/Odoo-touchpoint/AI-touchpoint level; domain-engine map (§2.4); §6 screen × state matrix; §12 Acceptance Criteria **PAC-1…PAC-18** added (the QA gate); R-SFT-POS-06 restated as a release gate with the exact mitigation behavior |

---

**Scope:** this controlled document is the **build-ready product specification** of **SomaPos
(farm)** — the farm-gate point-of-sale module of the Soma Network. It is the **POS feature**
(`feature.pos`) of SomaFoodTracking (SFT-32 §1.3) and is specified here separately because it
is a product in its own right (benchmarked in SFT-24 Part B: the best of Shopify POS · Odoo POS ·
Square · FoodChain ID · Trace Register · Flourish · Distru · Canix · Dutchie · Metrc — without
their dead ends and gaps). §12 is the acceptance checklist (PAC-1…PAC-18) that QA runs against
every build.

**Status legend:** ✅ done & tested · 🔨 building (active) · ⏳ planned (later, specified here) ·
📋 spec-only · ⛔ blocked (external dependency).
**Honesty rule:** anything not built, deployed or confirmed is **not** ✅. No aspirational markers.
**Fiscal rule (A6 of SFT-24, locked):** ALL SRI data (document types, payment codes, tax rates,
regimes, sequences) comes **live from Odoo**, the SRI-certified ERP. SomaPos **never** stores or
guesses a fiscal value. When Odoo is unreachable the sale becomes a **pending invoice** and nothing
fiscal is invented.

**Screen ID convention:** `SCR-POS-nn`. Requirement IDs `FR-SFT-70…110`, `NFR-SFT-16…22` point at
SFT-24 / SFT-02. Risk IDs `R-SFT-POS-…` point at SFT-24 C2 + §11 below. Acceptance criteria are
`PAC-n` (§12).

---

## 1. Positioning

### 1.1 What SomaPos (farm) is

SomaPos is a **farm-gate POS**: the till at the farm shop, the collection centre, the packhouse
door. It sells **produce from the farm's own harvests** (FIFO lots with full traceability), under
Ecuadorian fiscal law, and it does so **offline-first** (farm connectivity is a given, not an
assumption). Its five pillars:

| Pillar | Meaning | Where specified |
|---|---|---|
| **1. Farm-gate, not retail-generic** | Products are **lots from harvests** (variable weight, pack-down, quality grade), not abstract SKUs. Every sale line points at real lot quantities. | §4.1, §7 |
| **2. Offline-first** | Every flow works with Odoo down. Sales are recorded locally as **pending invoices** and sync later (webhook-driven, no manual re-entry) (FR-SFT-102, NFR-SFT-18). | §3, §4.3, §9.2 |
| **3. FIFO lots from harvests** | Stock allocation is strict FIFO by default (quality/harvest-date overrides available), recorded as a **non-destructive consumption ledger** (`PosLotAllocation`). | §4.1 |
| **4. Add-client RUC/SRI via Odoo** | New customers are validated against the live SRI register (cédula mod-10 / RUC mod-11) and created as `res.partner` in Odoo; `detect_taxpayer` verifies before invoicing. | §4.2 |
| **5. One financial source of truth: Odoo** | Every completed sale drives the Odoo POS for the legal document (factura 01 / nota 04) and returns the **clave de acceso** (§8). SomaPos never keeps fiscal books (ADR-SFT-007). | §3, §8 |

**Non-goals (v1):** no separate fiscal ledger · no invented tax numbers · no e-commerce
(SomaMarketplace is the online channel, §10) · no per-plant cannabis retail limits (📋 CAN-F8) ·
no card-terminal acquiring in-house (payment method codes only; gateways ⏳).

### 1.2 ADR-SFT-007 (normative summary)

**The SomaFood Farm POS is a front-end that drives the existing Odoo POS for the legal
transaction.** One financial source of truth: Odoo (`odoo_saas_ecuador`, `l10n_ec_pos`,
SRI-certified). The SomaPos front-end wins on UX + farm domain (FIFO lots, trace QR, variable
weight, margin view, offline queue); Odoo wins on the fiscal document. When a sale completes it
drives the bridge `create_invoice`/`post_invoice` and receives the `l10n_ec_sri_access_key`
(clave de acceso). Supersedes `FR-SFT-52` ("no separate POS in v1") as a breaking requirement
change. Full decision record: `docs/adr/ADR-SFT-007-farm-pos-odoo-driven.md`.

### 1.3 UI/UX contract (A5 of SFT-24, locked)

| Token / law | Value |
|---|---|
| Brand | `#FF4D00` (brand) · `#050505` (ink) — Soma brand |
| Type | Geist (display) · Inter (body) · JetBrains Mono (numbers, lot refs, codes) |
| UX laws | least surprise · no dead ends (every combo can create/edit and return — SFT-32 §7.1) · visible system status (sync state always on screen) · error prevention over error messages (FIFO allocation shown before payment) |
| Tender UI | payment buttons show **SRI codes** (01/16/19/17/20) **taken live from Odoo** — never hard-coded labels (A6) |
| Accessibility | every control labelled (SFT-32 §7.5 gate) · touch targets ≥ 44 px (till use) |

---

## 2. Architecture

### 2.1 Module placement + interfaces

```mermaid
flowchart LR
    subgraph TILL["SomaPos farm (this spec)"]
        UI["POS UI screens (SCR-POS-01…11)\nproduct grid · cart · payments · receipts"]
        ENG["POS domain engine (apps/pos)\nsales.py · fifo.py · payments.py · models.py"]
        Q["Offline queue (outbox)\npending invoices · sync worker"]
    end
    subgraph SFT["SomaFoodTracking (SFT-32)"]
        FARM["Farm domain: crops · harvests · lots · inputs"]
        TRC["Traceability kernel: CTE chain · genealogy"]
    end
    subgraph CORE["SomaNetworkCore kernel"]
        ID["Identity/RBAC + tenant/RUC scope"]
        MKT["Soma Market (marketplace, Phase 3.5)"]
    end
    ODOO["Odoo 18 l10n_ec_*\nfinance · inventory · SRI · l10n_ec_pos"]
    SRI[("SRI register\n(via Odoo)")]
    UI --> ENG
    ENG --> Q
    ENG -->|"Surface A: create/post_invoice · record_payment · create_credit_note"| ODOO
    ENG -->|"register_harvest_lot (IN receipt)"| ODOO
    ENG -->|"ensure_partner · detect_taxpayer · get_client_data"| ODOO
    ODOO --> SRI
    FARM -->|"harvest → Lot (lot_ref)"| ENG
    ENG -->|"sale / retail_sale CTE + comprobante = clave"| TRC
    ENG --> ID
    MKT -->|"market orders as sale source ⏳"| ENG
    Q -->|"webhook / poll: invoice posted → sri_access_key"| ENG
```

**ASCII fallback (same interfaces):**

```
 ┌──────────────────────────── SOMAPOS FARM ────────────────────────────┐
 │ POS UI (SCR-POS-01…11) ──▶ POS domain engine (apps/pos)             │
 │   product grid · cart      sales.py (all-or-nothing record_sale)     │
 │   payments · receipts      fifo.py  (non-destructive FIFO ledger)    │
 │   customers · stock        payments.py (comprobante fields)          │
 │   shift · sync · settings        │                                   │
 │              Offline queue (outbox: pending invoices) ◀──────────────┤
 └──────────────┬──────────────────────────────────────┬────────────────┘
                │ Surface A                            │ lots + CTE events
                ▼                                      ▼
 ┌──────────────────────────┐            ┌──────────────────────────────┐
 │ Odoo 18 l10n_ec_*        │            │ SomaFoodTracking (SFT-32)    │
 │  create/post_invoice     │            │  harvest → Lot (lot_ref)     │
 │  record_payment          │            │  genealogy · trace chain     │
 │  create_credit_note      │            │  retail_sale CTE + comprobante│
 │  register_harvest_lot    │            └──────────────────────────────┘
 │  ensure_partner / SRI    │◀── SRI register (via Odoo only)
 │  → clave de acceso       │
 └──────────────────────────┘
```

### 2.2 Ownership boundary (locked, SOMA-INT-ODOO-001)

| Concern | Owner |
|---|---|
| Fiscal books, SRI XML, tax math, sequences, clave de acceso | **Odoo** |
| Company/RUC identity (`res.partner`), customers, suppliers | **Odoo** (SomaPos calls `ensure_partner`) |
| Inventory of record (`stock.picking`/`stock.quant`/`stock.lot`) | **Odoo**; SomaPos's FIFO ledger mirrors POS-level consumption and is reconciled (§9.3) |
| POS UX, FIFO allocation at the till, cart/margin view, offline queue | **SomaPos** |
| Harvest lots, genealogy, traceability chain | **SomaFoodTracking** |
| Master data (products, prices, partners) | Odoo (Surface B syncs into SomaPos via connectors) |

### 2.3 Roles (B4 of SFT-24)

| Role | May do |
|---|---|
| `owner` / `manager` | everything: sell, discounts, returns, shifts, settings, product/price edits, customer creation |
| `cashier` (`can_log`) | sell, take payment, print/reprint receipt, open/close own shift; **no** discounts above limit, no returns, no settings |
| `viewer` | read-only: dashboard, stock/lot view, reports |

Session/PIN: SCR-POS-01 (§5.1). All POS actions are membership-gated like SFT-32 §2.3.

### 2.4 Domain-engine map (`apps/pos`, ✅ engine — the UI builds over exactly these)

| Engine unit | Contract | Used by screens |
|---|---|---|
| `models.PosSale` | id `pos_…`, tenant, organization, cashier, customer_ref, status **`recorded` → `pending` → `invoiced`**, `sri_access_key`, totals, `recorded_at` | SCR-POS-02/03/04/05/10 |
| `models.PosSaleLine` | product_ref, description, qty (decimal — variable weight), unit_price, line_total, discount, margin fields | SCR-POS-03 |
| `models.PosLotAllocation` | sale_line × **source lot_ref + qty** — non-destructive consumption ledger | SCR-POS-03/08 |
| `models.PosPayment` | `payment_method` (cash/card_debit/card_credit/transfer/wallet), amount, `payment_status`, comprobante fields (`document_type` 01/04, `reference`, `installments`, `card_brand`, `sri_code`, `sri_code_source`) | SCR-POS-04/05/09 |
| `sales.record_sale` | **all-or-nothing**: every line allocates or nothing is written; raises `InsufficientStockError` naming the deficit | SCR-POS-03 |
| `fifo.allocate_fifo` / `compute_fifo_allocations` | FIFO over active lots (oldest harvest first); allocation preview is non-destructive until the sale records | SCR-POS-03/08 |
| `payments.record_payment` | records tender + drives `payment_status` sync with Odoo | SCR-POS-04/09 |
| `OutboxEntry` (`apps/core`) | transactional outbox for bridge work (invoice/payment/credit-note proposal); idempotent relay | SCR-POS-04/10 |

---

## 3. Sale lifecycle (online + offline)

### 3.1 Flow diagram — cart → FIFO → payment → invoice → clave de acceso

```mermaid
stateDiagram-v2
    [*] --> Cart: open register (SCR-POS-02)
    Cart --> Allocating: checkout (SCR-POS-02)
    Allocating --> Cart: insufficient lot stock (shown per line)
    Allocating --> Payment: FIFO allocated & shown (SCR-POS-03)
    Payment --> PendingInvoice: Odoo unreachable / offline
    Payment --> Invoicing: tender recorded (SCR-POS-03)
    Invoicing --> Invoiced: Odoo posted factura 01 → clave de acceso
    Invoicing --> PendingInvoice: bridge error (queued, retried)
    PendingInvoice --> Invoicing: sync worker / webhook (SCR-POS-10)
    Invoiced --> Receipt: SCR-POS-05 print / QR
    Receipt --> [*]: shift continues
    Invoiced --> Credited: return → nota de crédito 04 (RCV Art. 15)
    Credited --> [*]
```

**ASCII fallback (same lifecycle):**

```
  open register
       │
       ▼
   [Cart] ── checkout ──▶ [FIFO allocation shown]
       ▲                        │
       │  insufficient stock    │ ok
       └────────────────────────┤
                                ▼
                        [Payment screen]
                          │           │
              Odoo OK     │           │  Odoo down / bridge error
                          ▼           ▼
                  [create/post invoice]  [Pending invoice (queued)]
                          │                   │  sync worker / webhook
                          ▼                   ▼
                  [Factura 01 + clave] ◀──────┘
                          │
                          ▼
                  [Receipt + QR] ── (return) ──▶ [Nota crédito 04 · RCV Art. 15]
```

### 3.2 States, all-or-nothing, idempotency

| Rule | Contract |
|---|---|
| **All-or-nothing** | `record_sale` allocates every line or nothing (`InsufficientStockError` → nothing written). A half-sold cart is impossible (NFR-SFT-20). |
| **Idempotent completion** | the bridge write key is `source_model:source_id:write_date`; retries never duplicate an invoice (SOMA-INT-ODOO-001). |
| **Pending invoice** | payment recorded locally + outbox row; `PosSale.status = pending`; **no** fiscal document claimed. When Odoo answers, `status → invoiced` + `sri_access_key` stored (the seam, §8). |
| **No invented fiscal data** | the POS never displays a clave, a tax total or a document number that Odoo has not returned (SFT-30 §3.3). |
| **Credit notes** | returns propose `create_credit_note` with a **RCV Art. 15 cause** (1-5) within the day-7 window where applicable; SomaPos proposes, Odoo issues (ADR-SFT-003). |
| **Receipt identity** | receipt = sale id + lot refs + (when invoiced) clave de acceso + QR (`/t/<lot>` journey per lot). |

---

## 4. Domain algorithms

### 4.1 FIFO lot allocation (`apps/pos/fifo.py`, ✅ engine)

Lots are production lots created from harvests (SFT-32 SCR-SFT-12) — `Lot.lot_ref`, quantity,
unit, harvest date, quality grade. Allocation for one sale line (product, qty):

1. Candidate lots = active lots of the product (channel `internal`), ordered **FIFO** = oldest
   harvest/earliest `created_at` first (quality/harvest-date override: manager may reorder ⏳).
2. Walk candidates, consuming `min(remaining, lot.qty)` per lot until the line is filled.
3. `PosLotAllocation` rows record **source lot + quantity per sale line** — a **non-destructive
   consumption ledger**: the sale is auditable and reversible (returns re-credit the exact lots).
4. If total available < line qty → `InsufficientStockError` naming the deficit; the cart shows the
   deficit per line **before** payment (error prevention, §1.3).

```mermaid
flowchart LR
    L1["Lot A · 40 kg · harvest 2026-11-20"] -->|40 kg| S["Sale line: 100 kg"]
    L2["Lot B · 50 kg · harvest 2026-11-27"] -->|50 kg| S
    L3["Lot C · 30 kg · harvest 2026-12-03"] -->|10 kg| S
    S --> AL["PosLotAllocation ×3 rows\n(audit trail · reversible)"]
```

**ASCII fallback:**

```
 FIFO order:  Lot A (40 kg, 2026-11-20) → Lot B (50 kg, 2026-11-27) → Lot C (30 kg, 2026-12-03)
 Sale line:   100 kg
 Allocation:  A:40 + B:50 + C:10  ──▶  PosLotAllocation rows (lot_ref, qty) per sale line
 Shortfall:   if available < 100 → InsufficientStockError (deficit shown in cart, nothing sold)
 Returns:     a return re-credits the EXACT source lots via the allocation rows (reversible)
```

### 4.2 Payment screen — SRI data live from Odoo (A6)

Tender methods come from Odoo's fiscal configuration mapped to real SRI payment codes. The
canonical mapping used by the platform (and the one the Odoo fix must adopt — see R-SFT-POS-06):

| SomaPos method | SRI forma-de-pago code | Label |
|---|---|---|
| `cash` | **01** | Efectivo (cash) |
| `card_debit` | **16** | Tarjeta de débito |
| `card_credit` | **19** | Tarjeta de crédito |
| `wallet` | **17** | Otros medios de pago electrónico (wallet) |
| `transfer` | **20/21** | Transferencia / débito bancario |

`PosPayment` carries the comprobante fields (`payment_method`, `document_type` 01/04,
`reference`, `installments`, `card_brand`, `sri_code`, `sri_code_source`). Offline: the method is
recorded locally; the SRI code is applied at invoice time from live Odoo data — **never guessed**.

### 4.3 Add-client round-trip (A7)

```mermaid
sequenceDiagram
    participant C as Cashier (SCR-POS-06)
    participant P as SomaPos
    participant O as Odoo bridge
    participant S as SRI (via Odoo)
    C->>P: enter cédula / RUC (or passport)
    P->>P: local check: mod-10 cédula · mod-11 RUC · 3rd digit natural/jurídica
    P->>O: detect_taxpayer / get_client_data
    O->>S: live lookup
    S-->>O: legal name · taxpayer type · status
    O-->>P: client data (or missing_from_sri)
    P->>O: ensure_partner (idempotent by VAT)
    O-->>P: res.partner id (erp_ref)
    P-->>C: customer created + selected in the cart
    Note over P: offline → local customer with "pending SRI validation" badge;<br/>validated at sync (invoice cannot post unvalidated)
```

**ASCII fallback:**

```
 Cashier enters cédula/RUC
   │  local: mod-10 / mod-11 / 3rd-digit check ── fail ──▶ inline error, nothing sent
   ▼
 detect_taxpayer / get_client_data (Odoo → SRI, live)
   │ ok: legal name · type · status            │ missing_from_sri: prompt for data
   ▼                                           ▼
 ensure_partner (idempotent) ──▶ res.partner id stored ──▶ customer selected in cart
   └─ offline: local "pending SRI validation" customer; must validate before invoice posts
```

---

## 5. Screen-by-screen specification

Each screen: **Purpose** · **Route/files** · **Roles** · **Layout** · **Fields (validation)** ·
**Actions** · **States** · **Data written** · **Events written** · **Audit** · **Odoo
touchpoints** · **AI**. Field/action tables are the acceptance checklist; §12 gives the
cross-screen POS acceptance criteria (PAC-1…PAC-18).

---

### SCR-POS-01 · Login / PIN

**Purpose:** fast, secure till access — full login for setup roles, PIN switch for cashiers mid-shift.
**Routes/files:** `/pos/login`, `/pos/pin` · `pos/login.html` · reuse `LoginForm` + PIN field.
**Status:** ⏳ UI (session machinery ✅ per SFT-32 SCR-SFT-01).

**Layout:** username + password card; PIN pad (numeric) when a shift is open and the terminal is
locked. **Fields:** Username (≤150) · Password · PIN (4–6 digits, hash-verified, rate-limited like
SFT-32 SCR-SFT-01). **Actions:** Sign in · Lock terminal (keep shift open) · Switch cashier (PIN
only, audit-linked to the open shift) · Sign out (blocked while a shift is open and a drawer
discrepancy is unreviewed — manager override required).
**States:** 429 rate-limit · invalid PIN · first-run (no shifts).
**Data written:** session. **Events written:** none (audit only). **Audit:** `pos_login`,
`pos_cashier_switch` 🔨.
**Odoo:** none. **AI:** none.

---

### SCR-POS-02 · Dashboard (today at the till)

**Purpose:** the shift's picture: today's sales, pending invoices, stock by lot.
**Routes/files:** `/pos/` · `pos/dashboard.html` · reads `PosSale`, `PosPayment`, `Lot`,
`PosLotAllocation`. **Status:** ⏳ UI (data layer ✅).

**Layout:**
1. Stat tiles: **Today's sales** (count + total) · **Cash in drawer** (expected) · **Pending
   invoices** (count, oldest age — the offline debt) · **Sales by method** (per SRI code).
2. **Stock by lot** card: sellable lots (lot_ref, product, qty left after allocations, harvest
   date, quality grade) with low-stock highlighting.
3. Recent sales list (time, total, method code, status: invoiced/pending) → receipt reprint.
4. Sync health strip (from SCR-POS-10): "Odoo connected" / "N pending · retrying".

**Fields:** none (read-only). **Actions:** navigate to Register · reprint receipt · open Sync queue.
**States:** empty (no sales today) · pending-invoice alert banner when count > 0 · Odoo-down strip.
**Data written:** none. **Events written:** none. **Audit:** none. **Odoo:** probe/status only.
**AI:** Ask (§9.4) answers "how much did we sell today…" grounded in these rows.

---

### SCR-POS-03 · Register / checkout (product grid · cart · FIFO)

**Purpose:** the selling screen — pick products, allocate real lots FIFO, apply discounts, go to payment.
**Routes/files:** `/pos/register` · `pos/register.html` · `apps/pos/sales.py::record_sale`,
`fifo.py::allocate_fifo`. **Status:** ⏳ UI (engine ✅).

**Layout:**
1. **Product grid** — saleable catalog (`ProductProfile` where `sale_channels` include
   `internal`; Odoo-sourced prices), with category chips, search, and a per-product
   **available-from-lots** badge.
2. **Cart** — lines: product, qty (variable weight supported), unit price, line total, margin
   view (manager), **FIFO allocation preview** per line (lot_ref chips + deficit warning).
3. Discount controls (per line / cart %) with limits by role.
4. Checkout bar: total, "Go to payment" (blocked while any line has a deficit).

**Fields:** Product search · Qty (decimal, > 0) · Unit price (editable only for `can_manage`,
audited) · Line discount % (0–100, role limit) · Cart discount % · Customer (optional at this
stage; required for invoice with RUC) · Note.

**Actions:**

| Action | Who | Behavior |
|---|---|---|
| Add to cart | cashier+ | grid tap / scan (EAN/GTIN from `ProductProfile.gtin` 🔨) |
| Change qty / remove line | cashier+ | allocation preview recomputed live |
| Apply discount | cashier within limit / manager | audited (`pos_discount`) |
| Checkout | cashier+ | `compute_fifo_allocations(cart)` → show allocation; deficits block payment |
| Hold / recall sale | cashier+ | parked carts (⏳) |
| Record sale | cashier+ | `record_sale(...)` all-or-nothing: `PosSale(recorder…)` + `PosSaleLine(s)` + `PosLotAllocation(s)` → then SCR-POS-04 payment |

**States:** empty cart · insufficient stock per line ("only 90 kg in lots — 10 kg short") ·
price-edit refused for cashier · product out of stock everywhere (grid badge) · offline banner
(sale still recordable — §3.2).
**Data written:** `PosSale` (`recorded`), `PosSaleLine`, `PosLotAllocation`.
**Events written:** `retail_sale` CTE is written at **completion** (SCR-POS-04), not here — a
recorded-but-never-paid cart leaves no chain trace (it is local intent only).
**Audit:** `pos_sale_recorded`, `pos_discount`, `pos_price_override` (payload: old/new price).
**Odoo:** none yet (invoice at payment). **AI:** assist-capture for activity notes 🔨.

---

### SCR-POS-04 · Payment

**Purpose:** take tender and produce the fiscal document (online) or queue it (offline).
**Routes/files:** `/pos/payment` · `pos/payment.html` · `apps/pos/payments.py::record_payment`,
`apps/odoo_bridge/finance.py::create_invoice/post_invoice`. **Status:** ⏳ UI (engine ✅).

**Layout:**
1. Amount due + change calculator (cash).
2. **Tender buttons with SRI codes live from Odoo** (§4.2) — e.g. "Efectivo (01)" · "Débito (16)" ·
   "Crédito (19)" · "Wallet (17)" · "Transferencia (20)".
3. Split-tender list (multiple `PosPayment` rows per sale).
4. Card fields (when applicable): authorization reference · installments · card brand (last 4).
5. Customer block: selected customer + RUC badge; "Add client" detour (SCR-POS-06, §4.3).
6. Completion summary: sale id, document state ("invoiced — clave …" / "pending invoice").

**Fields:** Tender method (select, SRI codes from Odoo) · Amount received (cash, ≥ total) ·
Reference (required for transfer) · Installments (1–…, credit) · Card brand + last 4 (card) ·
Document type requested: factura 01 (RUC customer) / nota de venta where applicable — **values
fetched from Odoo, not stored**.

**Actions:**

| Action | Behavior | Writes |
|---|---|---|
| Record payment | `record_payment(sale, amount, method, …)`; if sale is `recorded`, drive bridge `create_invoice` + `post_invoice` (idempotent) | `PosPayment` (`payment_status`) |
| Invoice posted | Odoo returns `l10n_ec_sri_access_key` → `PosSale.status=invoiced`, `sri_access_key` stored | `PosSale` |
| Odoo down | sale → `pending`; outbox row queued; UI: "Pending invoice — will sync automatically" | `OutboxEntry` |
| Propose credit note | return flow: `create_credit_note` with RCV Art. 15 cause (day-7 window) — **proposal only** | `OutboxEntry` |

**States:** tender > due (change) · split tender in progress · bridge error (pending + honest
message) · RUC customer required for factura (block + add-client detour) · offline (pending).
**Data written:** `PosPayment`, `PosSale` (status + `sri_access_key`), `OutboxEntry`.
**Events written:** `retail_sale` CTE with lot links and `comprobante` = **clave de acceso** when
invoiced (or `comprobante` empty + `pending` marker when queued — never a fabricated key).
**Audit:** `pos_payment_recorded`, `pos_invoice_queued`, `pos_invoice_invoiced` (payload: clave).
**Odoo:** `create_invoice` / `post_invoice` (Surface A) · `create_credit_note` (returns).
**AI:** none (fiscal actions are never AI-executed).

---

### SCR-POS-05 · Receipt / reprint

**Purpose:** print/QR the receipt; reprint any sale from the shift; show fiscal status honestly.
**Routes/files:** `/pos/receipt/<sale_id>` · `pos/receipt.html` · QR → `/t/<lot>` journey.
**Status:** ⏳ UI.

**Layout:** receipt preview (branding tokens §1.3): seller RUC · items (product, qty, lot_ref per
line, unit price, discount) · totals · tender lines with SRI codes · **document state** ("Factura
01 · clave de acceso 49…" when invoiced / "Pending invoice — not yet a fiscal document" when
pending) · QR code(s) per lot (traceability journey) · reprint button (thermal 80mm + A4 PDF ⏳).

**Fields:** none (fixed). **Actions:** print · download PDF ⏳ · QR open · email receipt ⏳.
**States:** pending invoice (no clave shown — never a fake one) · reprinted (mark + audit) ·
receipt for credited sale (shows nota de crédito 04 reference).
**Data written:** `PosSale.receipt_printed_at` 🔨 (or none). **Events written:** none (reads the
chain). **Audit:** `pos_receipt_reprint`.
**Odoo:** reads `sri_access_key` only. **AI:** none.

---

### SCR-POS-06 · Customers (add-client · RUC/SRI via Odoo)

**Purpose:** the customer master at the till — find, validate and create clients (§4.3 flow).
**Routes/files:** `/pos/customers` · `pos/customers.html` · `apps/directory/sri.py`,
`apps/odoo_bridge/partners.py::ensure_partner`, `detect_taxpayer`/`get_client_data`.
**Status:** ⏳ UI (SRI lookup + partner anchoring ✅ — reused from SFT-32 SCR-SFT-02).

**Layout:** search (name / cédula / RUC) · customer list (id, name, doc, SRI status badge, Odoo
`erp_ref` badge) · add-client panel (document type selector: cédula / RUC / passport / foreign) ·
SRI result card (legal name, taxpayer type, status, checked_at).

**Fields:** Document type (cédula · RUC · passport · foreigner ID) · Document number (mod-10
cédula / mod-11 RUC / 3rd digit natural vs jurídica) · Name (required; SRI name prefilled and
editable only with manager role) · Phone · Email · Address. **Validation:** local check-digit
rejection before any network call; SRI verification via `detect_taxpayer`; `missing_from_sri`
prompts for the missing data explicitly (A7).

**Actions:** search · select (returns to cart) · **Add client** (round-trip §4.3: verify →
`ensure_partner` idempotent → `erp_ref` stored) · edit (audited) · deactivate (soft delete +
reason).
**States:** invalid check digit · SRI unreachable ("verification pending — customer marked
'unvalidated'; invoice cannot post until validated") · already exists (ensure_partner returns the
existing `erp_ref`, no duplicate) · passport/foreigner (no SRI check; manual name required).
**Data written:** local customer record (mirror) + Odoo `res.partner` via bridge ✅ seam ·
anchor fields (`erp_ref`, `sri_status`, `sri_checked_at`).
**Events written:** none (master data; rides `sft.events.master` ⏳).
**Audit:** `pos_customer_create`, `pos_customer_update`, `pos_customer_deactivate` (+reason).
**Odoo:** `detect_taxpayer` · `get_client_data` · `ensure_partner` (Surface A, idempotent by VAT).
**AI:** none.

---

### SCR-POS-07 · Products / prices

**Purpose:** what the till sells — Odoo-sourced product catalog, farm channels, price overrides.
**Routes/files:** `/pos/products` · `pos/products.html` · reads `ProductProfile` (+ Surface B
connectors ⏳). **Status:** ⏳ UI (catalog model ✅).

**Layout:** product table (name, GTIN, category, price, channels, lots-in-stock badge) · price
edit panel (manager) · channel toggles (`internal` = till, `marketplace` = Soma Market §10) ·
"open in Odoo" deep link (`erp_ref`).

**Fields:** Sale price (override, manager only, audited; base price is Odoo's) · Channels ·
Category · GTIN. **Validation:** price ≥ 0; overrides are per-tenant and never write back to
Odoo silently (bidirectional price sync ⏳ decision).
**Actions:** edit price/override (audit `pos_price_override`) · toggle channel · link lot source.
**States:** product with no lots (grid shows "no stock") · price-override badge · read-only for
cashier.
**Data written:** `ProductProfile` (override fields) 🔨. **Events written:** none.
**Audit:** `pos_price_override`, `pos_product_update`. **Odoo:** product/price master is
**Odoo-owned** (Surface B) — read/sync. **AI:** none.

---

### SCR-POS-08 · Stock / lots

**Purpose:** see sellable stock the way the farm sees it — per lot, with FIFO order and provenance.
**Routes/files:** `/pos/stock` · `pos/stock.html` · `Lot`, `PosLotAllocation` (engine ✅).

**Layout:** lot table (lot_ref mono · product · qty total · qty allocated · qty available ·
harvest date · quality grade · farm/section · trace QR link) with FIFO order marker; allocation
ledger view per sale (reversible consumption rows, §4.1).

**Fields:** filters (product, lot_ref, date, quality grade). **Actions:** open lot journey
(`/t/<lot>`) · manager: quality-grade override for FIFO order (audit) · export ⏳.
**States:** empty (no harvests yet — links to SFT-32 SCR-SFT-12) · over-allocated (integrity
alert — should be impossible; surfaces reconciliation) · offline (local mirror).
**Data written:** none (ledger is written at sale). **Events written:** none.
**Audit:** grade/order overrides.
**Odoo:** reconciliation with `stock.quant` (periodic, §9.3) — variance report ⏳.
**AI:** lot story (SFT-32 §7.4) from the lot link.

---

### SCR-POS-09 · Shift / close (Z-report)

**Purpose:** open/count/close the drawer with an auditable Z-report (FR-SFT-103).
**Routes/files:** `/pos/shift` · `pos/shift.html` · `PosPayment` aggregation. **Status:** ⏳ UI.

**Layout:** open-shift panel (opening cash float, cashier) · live drawer (expected cash = float +
cash sales − cash payouts) · close panel: counted cash per denomination · variance display ·
Z-report preview (sales count/total per SRI payment code, returns, discounts, pending invoices,
variance, times, cashier, terminal).

**Fields:** Opening float (≥ 0) · Counted cash (denominations) · Variance reason (required when
|variance| > threshold) · Payouts (reason required). **Actions:** open shift · suspend · close
(cashier signs; manager approves variance) · export Z-report (PDF/CSV ⏳).
**States:** shift already open (another cashier) · variance over limit (manager gate) · pending
invoices warning listed on the Z-report ("N fiscal documents still pending sync").
**Data written:** `PosShift` (new model 🔨) + `AuditLog`. **Events written:** none (Z-report is a
derived report).
**Audit:** `pos_shift_open`, `pos_shift_close` (payload: totals, variance).
**Odoo:** none directly (cash reconciliation feeds Odoo accounting ⏳). **AI:** none.

---

### SCR-POS-10 · Sync / offline queue

**Purpose:** make the offline debt visible and controllable (NFR-SFT-18: no manual re-entry ever).
**Routes/files:** `/pos/sync` · `pos/sync.html` · outbox worker (SFT-32 §6.1). **Status:** ⏳ UI
(outbox + idempotent bridge ✅).

**Layout:** connection strip (Odoo reachable / last success / retry backoff) · **pending invoices
queue** (sale id, created_at, attempts, last error, payload preview) · completed log (sale id →
document number + clave) · conflict list (⏳: quantity variance vs Odoo `stock.quant`).

**Fields:** none (operations only). **Actions:** retry now (per row / all) · discard (manager,
reason required — creates an audit-grade void path, never silent) · export queue ⏳.
**States:** empty queue ("all invoices synced") · Odoo down (banner + backoff countdown) · row
error (exact bridge error verbatim — never paraphrased away).
**Data written:** bridge writes on retry (idempotent) · `OutboxEntry` state transitions.
**Events written:** completion of a retried invoice writes/updates the `retail_sale` CTE with the
real clave (seam §8).
**Audit:** `pos_sync_retry`, `pos_sync_discard` (+reason).
**Odoo:** `create_invoice`/`post_invoice` retries; webhook listener for posted → clave.
**AI:** none.

---

### SCR-POS-11 · Settings (POS)

**Purpose:** till configuration under the tenant's settings (SFT-32 SCR-SFT-16 POS section).
**Routes/files:** `/pos/settings` · `pos/settings.html`. **Status:** ⏳ UI.

**Layout:** fiscal mode (Odoo company/RUC binding — read-only, from the connector) · payment
methods shown at the till (subset of Odoo's SRI codes) · receipt branding + footer · discount
limits per role · offline policy (max pending age, auto-retry interval) · terminal identity.

**Fields:** receipt footer text · discount limit % (cashier) · auto-retry minutes · terminal name.
**Actions:** save (audited) · test connector (probe like SFT-32 SCR-SFT-02) · reset terminal.
**States:** read-only for non-managers · connector probe result honest.
**Data written:** POS settings row (new 🔨) + `AuditLog`. **Events written:** none.
**Odoo:** probe. **AI:** none.

---

## 6. Screen × state matrix

| Screen | empty | offline | Odoo error | permission denied | special |
|---|---|---|---|---|---|
| SCR-POS-01 Login/PIN | first-run | works (local auth) | n/a | 429 rate-limit | switch-cashier audit |
| SCR-POS-02 Dashboard | "no sales today" | pending strip | sync banner | read-only for viewer | pending-invoice alert |
| SCR-POS-03 Register | empty cart | sale recordable | n/a | price edit refused | deficit blocks checkout |
| SCR-POS-04 Payment | — | → pending invoice | → pending invoice | refunds manager-only | RUC required for factura |
| SCR-POS-05 Receipt | — | shows "pending" | shows "pending" | — | never a fake clave |
| SCR-POS-06 Customers | empty list | "pending SRI validation" | lookup pending | edit restricted | ensure_partner dedupe |
| SCR-POS-07 Products | no products | cached mirror | price sync stale | read-only for cashier | override badge |
| SCR-POS-08 Stock/lots | "no harvests yet" | local mirror | variance alert | — | over-allocated integrity alert |
| SCR-POS-09 Shift | no shift open | close allowed | pending warned | variance needs manager | Z-report lists pending |
| SCR-POS-10 Sync | "all synced" | banner + backoff | row errors verbatim | discard = manager | no manual re-entry |
| SCR-POS-11 Settings | defaults | probe offline | probe error | read-only | connector test |

---

## 7. Entity / data model summary

### 7.1 POS entities (as implemented in `apps/pos`)

| Entity | Key fields | Notes | Status |
|---|---|---|---|
| `PosSale` | id (`pos_…`), tenant, organization, cashier, customer_ref, status **`recorded` → `pending` → `invoiced`** (+`sri_access_key`), totals, recorded_at | one till sale; fiscal truth arrives later | ✅ |
| `PosSaleLine` | sale, product_ref, description, qty, unit_price, line_total, discount, margin fields | variable weight supported (qty decimal) | ✅ |
| `PosLotAllocation` | sale_line, **source lot_ref + qty** | **non-destructive consumption ledger** — reversible for returns | ✅ |
| `PosPayment` | sale, `payment_method` (cash/card_debit/card_credit/transfer/wallet), amount, `payment_status`, comprobante fields (`document_type` 01/04, `reference`, `installments`, `card_brand`, `sri_code`, `sri_code_source`) | SRI codes are **fetched**, `sri_code_source` records where from | ✅ |
| `PosShift` (new) | terminal, cashier, opened_at, float, counted, variance, z-report | SCR-POS-09 | 🔨 |
| POS settings row (new) | tenant, terminal, receipt footer, discount limits, retry policy | SCR-POS-11 | 🔨 |
| Outbox (`OutboxEntry`) | `bridge.*` events (invoice, payment, credit-note proposal, harvest lot) | transactional, idempotent | ✅ |

### 7.2 Linkage to SomaFoodTracking entities

| POS object | SFT object | Rule |
|---|---|---|
| sale line product | `ProductProfile` (sale_channels) | catalog from Odoo (Q2) |
| allocation lot | `Lot` (lot_ref, from harvest) | FIFO over real harvests (§4.1) |
| sale event | traceability `Event` (`retail_sale`/`sale`) | `comprobante` = **clave de acceso** (seam §8) |
| customer | `res.partner` (via `ensure_partner`) + local mirror | one identity, RUC-scoped |
| return | `LotRelation` re-credit + `create_credit_note` proposal | RCV Art. 15, day-7 window |

---

## 8. Odoo seam (Surface A) — write contract

| Call (apps/odoo_bridge) | When | Payload | Returns / seam |
|---|---|---|---|
| `ensure_partner` | add-client (SCR-POS-06) | name, VAT (RUC/cédula), tenant, `db`+`company_id` | idempotent `res.partner` id → `erp_ref` |
| `detect_taxpayer` / `get_client_data` | add-client | document number | SRI status/verified name; `missing_from_sri` prompt |
| `create_invoice` + `post_invoice` | sale completed (SCR-POS-04) / sync retry (SCR-POS-10) | partner, lines (products, qty, price, lot_ref), payments (SRI codes), idempotency key `source_model:source_id:write_date` | factura 01 / nota 04 → **`l10n_ec_sri_access_key`** (mod-11 validated) → `PosSale.sri_access_key` |
| `record_payment` | payment | amount, method code | payment state sync |
| `create_credit_note` | return | original invoice, RCV Art. 15 cause (1–5), day-7 window | nota de crédito 04 |
| `register_harvest_lot` | harvest → sellable stock (SFT-32) | lot_ref, product, qty, harvest date | `stock.lot` upsert + done **IN receipt** (POS stock source) |

**Seam rule (locked):** the **clave de acceso is the joining key** between the Soma chain and the
Odoo fiscal world: the sale/retail CTE event carries `comprobante = clave`. Traceability viewers
(SFT-32 SCR-SFT-13) display it verbatim; nothing derives or fabricates it.

---

## 9. Cross-cutting contracts

### 9.1 Traceability seam (SomaFoodTracking, SFT-32)

Every completed sale writes a traceability event (`retail_sale`/`sale`) into the tenant hash
chain with lot links and `comprobante` (clave when invoiced). The lot QR on the receipt opens the
public journey `/t/<lot>` — farm → fork continuity survives the till. Returns add re-credit
events; recalls (SFT-32 SCR-SFT-14) reach downstream POS sales through `PosLotAllocation`
genealogy (blast radius includes till sales).

### 9.2 Offline-first contract (NFR-SFT-18)

Local write always succeeds (record_sale + payments + allocations); fiscal work is queued
(`OutboxEntry`) and retried with idempotent keys; the webhook listener closes the loop when Odoo
posts. **No manual re-entry ever.** Pending age and attempts are visible (SCR-POS-10) and listed
on the Z-report (SCR-POS-09).

### 9.3 Inventory reconciliation ⏳

SomaPos's `PosLotAllocation` mirrors POS-level consumption; Odoo remains inventory of record.
A periodic reconciliation compares allocations vs `stock.quant` movements and reports variance
(SFT-24 gap: Odoo-side POS channel tagging must feed `stock.picking` — see §11).

### 9.4 AI touchpoints (Yachaq, ADR-SFT-006)

| Capability | Use at the till | Boundary |
|---|---|---|
| Ask / Ask-end | "what's pending?", "how much cash today?" | grounded in POS rows; says "no data" rather than inventing |
| Lot story | product provenance for the customer (receipt QR) | redacted public narrative |
| Assist capture | optional note capture on sales | caller's RBAC; audited (`AIInteraction`) |
| Fiscal actions | **never AI-executed** (invoicing, credit notes, payments) | hard rule |

---

## 10. SomaMarketplace interaction (Phase 3.5, ⏳)

| Direction | Contract |
|---|---|
| **SomaPos → Market** | lots unsold at the till can be listed (channel `marketplace`) — inventory visibility per lot, minimum price, pickup/delivery terms (MT-1…MT-4) |
| **Market → SomaPos** | a market order becomes a **sale source** on the register (pre-filled cart, its own FIFO allocation and invoice flow) (MT-5…MT-7) |
| **Shared** | same `Lot` identity and genealogy → cross-channel recall (SFT-32 SCR-SFT-14) and single stock truth (§9.3) |
| **Fees/settlement** | membership & billing kernel + dynamic economic engine (SFT-32 §2.1) — ⏳ DEC-16 |

---

## 11. Status summary & open risks

| ID | Risk / gap | Status | Mitigation / owner |
|---|---|---|---|
| **R-SFT-POS-06** | **Odoo POS payment codes wrong/missing**: `pos.config` tender labels use incorrect/non-SRI codes; tender methods may carry no real SRI payment code | ⛔ (external, owner side) | Canonical mapping §4.2 (01/16/19/17/20) must be adopted in `l10n_ec_pos`; until fixed SomaPos records `sri_code_source="manual-map"` and **does not** claim certified codes. **Verified fix is a release gate (PAC-8)** |
| R-SFT-POS-01…05 | SFT-24 C2 register (bridge reliability, RIDE delivery, rounding, multi-company, certification drift) | 🔨/⏳ | per SFT-24 C2 |
| Odoo POS channel tagging | Surface B must feed `stock.picking` from POS moves for inventory parity | ⛔/🔨 (owner side) | §9.3 reconciliation report surfaces variance meanwhile |
| `PosShift` + settings models | new migrations | 🔨 | SCR-POS-09/11 |
| Card terminal / payment gateway | acquiring integration | ⏳ | methods are codes only in v1 |
| Cannabis purchase limits | per-buyer limits at the till | 📋 (CAN-F8) | under `feature.cannabis` |
| Offline receipt printing | print spool while offline | ⏳ | receipt renders from local rows today |

---

## 12. Acceptance criteria (PAC-1 … PAC-18)

The QA gate for SomaPos. Every PAC is testable; each names its evidence. A build that fails any
PAC is not done. Markers show the state of the criterion **today**.

| PAC | Criterion (testable) | Evidence / test | State |
|---|---|---|---|
| **PAC-1** | `record_sale` is all-or-nothing: any line that cannot allocate aborts the whole sale with `InsufficientStockError` naming the deficit; no partial cart is ever persisted | `apps/pos` sales tests | ✅ engine |
| **PAC-2** | FIFO allocation consumes oldest-harvest lots first and writes one `PosLotAllocation` row per (sale line, lot); the ledger is non-destructive and a return re-credits the exact source lots | fifo tests | ✅ engine |
| **PAC-3** | The cart shows per-line deficits **before** payment and blocks checkout while any line is short (error prevention, not error recovery) | register UI tests | ⏳ UI |
| **PAC-4** | With Odoo unreachable, a sale still records locally (`recorded`→`pending`) with its payments and allocations; nothing fiscal is claimed | offline tests | ✅ engine / ⏳ UI |
| **PAC-5** | A `pending` sale shows "Pending invoice — not yet a fiscal document"; no clave, tax total or document number is ever displayed before Odoo returns it | payment/receipt tests | ⏳ UI |
| **PAC-6** | Invoice retries are idempotent (`source_model:source_id:write_date`): replaying the queue never duplicates an invoice in Odoo | `tests/test_odoo_bridge.py` | ✅ |
| **PAC-7** | On Odoo post, `PosSale` transitions to `invoiced` and stores the **verbatim** `l10n_ec_sri_access_key` (mod-11 validated by the bridge); the `retail_sale` CTE carries it as `comprobante` | bridge + traceability tests | ✅ seam / 🔨 wiring |
| **PAC-8** | Tender buttons render SRI codes fetched live from Odoo (01/16/19/17/20 mapping); while R-SFT-POS-06 is open, `sri_code_source="manual-map"` is recorded and the UI **never** claims certified codes | payment tests + R-SFT-POS-06 gate | ⛔ (until Odoo fix) |
| **PAC-9** | Add-client rejects invalid cédula (mod-10) / RUC (mod-11) and wrong 3rd-digit type **locally**, before any network call | customer tests (A7) | ⏳ UI (checks ✅ `apps/directory/sri.py`) |
| **PAC-10** | `detect_taxpayer`/`get_client_data` populate the SRI result card; `missing_from_sri` prompts for the missing data instead of silently accepting | customer tests | ⏳ UI |
| **PAC-11** | `ensure_partner` is idempotent by VAT: creating an existing customer returns the existing `erp_ref` and never duplicates `res.partner` | `tests/test_odoo_bridge.py` | ✅ |
| **PAC-12** | A customer created offline is marked "pending SRI validation" and **cannot** have an invoice posted until validated at sync | offline customer tests | ⏳ UI |
| **PAC-13** | Factura 01 requires a RUC-validated customer; the payment screen blocks and routes to the add-client detour instead of failing late | payment tests | ⏳ UI |
| **PAC-14** | Returns only ever **propose** a credit note (outbox `bridge.recall_proposal`/credit-note proposal) with an RCV Art. 15 cause; SomaPos never issues a fiscal document; day-7 window respected | finance bridge tests | ✅ seam |
| **PAC-15** | The Z-report truthfully lists sales totals per SRI payment code, returns, discounts and **N pending invoices**; close requires a variance reason above threshold and manager approval over the limit | shift tests | ⏳ UI |
| **PAC-16** | The sync queue requires **no manual re-entry ever**: retry is per-row/all and idempotent; discard demands manager role + reason and leaves an audit-grade void path; row errors display the verbatim bridge error | sync tests (NFR-SFT-18) | ⏳ UI |
| **PAC-17** | The receipt shows lot_refs and QR journey links per line; for `pending` sales it shows "pending" and **never a fabricated clave**; reprint is audited | receipt tests | ⏳ UI |
| **PAC-18** | Inventory integrity: allocations never exceed lot quantities (over-allocation surfaces an integrity alert), and the periodic reconciliation vs Odoo `stock.quant` reports variance rather than silently correcting | stock/reconciliation tests | ✅ engine / ⏳ reconciliation |

**Recommended build order:** SCR-POS-03/04 (engine is ✅) → SCR-POS-08 → SCR-POS-02 →
SCR-POS-05 → SCR-POS-06 → SCR-POS-10 → SCR-POS-09/11. **Definition of done for v1:** a sale made
with Odoo down is invoiced later with **no manual re-entry**, carries the real clave de acceso in
the chain, and the Z-report truthfully lists what was pending.

*End of controlled document SFT-33 v1.1. Changes to the sale lifecycle, the Odoo seam, SRI
document behavior or any acceptance criterion require a version bump and a revision-history entry.*
