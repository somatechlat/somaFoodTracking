# SFT-24 — Farm POS: Specification & RFP Benchmark (Consolidated ISO Document)

**Document ID:** SFT-24 · **Version:** 0.1 · **Date:** 2026-12-07
**Status:** Draft for approval (no implementation before sign-off) · **Owner:** Somatech.dev (Platform Owner)
**Next review:** 2027-06-07 · **Supersedes:** `FR-SFT-52` (SFT-02 §POS — "no separate POS in v1")
**Normative:** ISO 9001:2015 §7.5 (documented information) · ISO/IEC/IEEE 29148:2018 (SRS) ·
ISO/IEC/IEEE 42010:2011 (architecture views) · ISO/IEC 27001:2022 (Annex A) · ISO 31000:2018 (risk) ·
ISO/IEC/IEEE 29119:2022 (test) · Ecuador: SRI (facturación electrónica), BCE/SPI (transferencias), LOPDP (privacy)

**Code repository (DEC-L32):** the Farm POS module lives in its own product repository —
`https://github.com/somatechlat/SomaPos.git` (platform kernel:
`https://github.com/somatechlat/somanetworkCore.git`).

**Consolidated instrument:** this single file is both the **Specification (Part A, SRS per ISO 29148)**
and the **RFP / competitive benchmark (Part B)** for the SomaFood Farm Point-of-Sale. It is the
traceability-matrix source for the POS, exactly as `14_RFP_ISO_BENCHMARK` is for the traceability core.

---

## 0. Executive summary

SomaFood owns the **master data + full farm-to-fork traceability process**; Odoo owns **finance + POS +
Ecuadorian SRI compliance** (boundary locked in `integration/ODOO_FINANCE_POS_CONTRACT.md`, ADR-SFT-007).
This document specifies the **Farm POS**: a farm-optimized point-of-sale *front-end* in SomaFood that
**drives the existing SRI-certified Odoo POS** (`l10n_ec_pos`) for the legal transaction. One financial
source of truth (Odoo); SomaFood delivers the "best-in-world for farms" UX + traceability no generic POS has.

**Three proven differentiators** (validated against the 2026 market, Part B — none of the incumbents offer all three):
1. **Lot-based stock (FIFO by harvest)** — every sale is tied to a real production lot; stock decrements from actual lots.
2. **Trace QR on every receipt** — the buyer scans and sees the parcel→fork story (which parcel, planted/harvested, lab results, journey).
3. **Farm-aware pricing & margin** — variable weight/quantity, cost+market pricing, margin per sale.

These sit on a **payments layer that is Ecuador-native** (cash, card, bank transfer, wallets) and a
**role model built on financial segregation of duties** (Part B §8). The result is a POS that is both
farm-first *and* audit-grade — a combination the market does not currently ship.

---

## PART A — SPECIFICATION (SRS)

### A1. Purpose & scope

**In scope:** checkout (fixed counter, mobile market stall, wholesale dispatch), lot-based inventory,
variable quantity/weight, payments + reconciliation, receipt + trace QR, roles/permissions, offline
(hybrid) operation, daily close, and the Odoo/SRI bridge hand-off for the legal fiscal document.

**Out of scope:** emitting the SRI document itself (Odoo `l10n_ec_edi`/`l10n_ec_pos` — MiMoCode's domain),
general ledger/accounting (Odoo), and the traceability record chain itself (SFT-06 core, owned by SomaFood).

### A2. Architecture decision (supersedes FR-SFT-52)

> **Decision (ADR-SFT-007):** the SomaFood Farm POS is a **front-end that drives the existing Odoo POS**.
> When a sale completes, SomaFood drives the Odoo bridge (`create_invoice`/`post_invoice`, `pos.order`)
> for the legal transaction (factura 01, clave de acceso, SRI payments, RIDE). **One financial source of
> truth (Odoo).** SomaFood is the farm-first UX + the traceability seam.

Two integration surfaces (`integration/ODOO_FINANCE_POS_CONTRACT.md`):
- **Surface A (SomaFood→Odoo):** MCP write tools (`register_production_lot`, `record_lab_analysis`,
  `register_trace_event`) + `create_invoice`/`post_invoice`. Scoped `db` + `company_id` (RUC) + tenant.
- **Surface B (Odoo→SomaFood):** `pos.order`/`account.move`/`stock.picking` → CTE via
  `apps/interop/bridge/mapping.py` (idempotent `source_model:source_id:write_date`) so the sale feeds the trace.

**The seam:** the **production lot** and the **SRI clave de acceso** stitch the two systems together
(`stock.lot.name` == SomaFood lot ref; `register_trace_event.comprobante` == clave de acceso).

### A3. Functional requirements (FR-SFT-70 … )

Acceptance: each FR is demonstrable in the running system with evidence (test, artifact, screenshot).

#### Sale flow & cart
| ID | Requirement | Priority |
|---|---|---|
| FR-SFT-70 | The POS SHALL ring a sale with a cart of line items, each backed by a **product** (`ProductProfile`) and, when applicable, a **production lot**. | Must |
| FR-SFT-71 | The POS SHALL support **variable quantity/weight** (kg, bunch, crate) per line, computing price on the fly (scale input or manual entry), with decimal weights. | Must |
| FR-SFT-72 | The POS SHALL decrement stock from **real lots, FIFO by harvest date**, and refuse (or warn on) overselling a lot. | Must |
| FR-SFT-73 | The POS SHALL show **price, unit cost and margin per line and per sale**, and apply bulk/wholesale price tiers. | Must |
| FR-SFT-74 | The POS SHALL support held/suspended carts and recall within the same shift. | Should |

#### Payments (Ecuador-native) & recording
| ID | Requirement | Priority |
|---|---|---|
| FR-SFT-75 | The POS SHALL accept **cash** (USD), computing change and recording tendered/received. | Must |
| FR-SFT-76 | The POS SHALL accept **card** payments (Visa/Mastercard/Diners; debit `SRI 16`, credit `SRI 19`) via the configured datáfono/gateway, recording the authorization reference. | Must |
| FR-SFT-77 | The POS SHALL accept **bank transfer** (SPI/interbank) and capture the transfer **comprobante** fields for reconciliation (bank, número de comprobante, origin account + holder + ID, date/time, amount, concept, destination account). | Must |
| FR-SFT-78 | The POS SHALL accept **digital wallets** (DeUna `SRI 17`, PayPhone, bank wallets) and record the wallet reference. | Should |
| FR-SFT-79 | Every payment SHALL be registered as **"payment received"** with method, amount, reference, actor, timestamp, and linked sale; split-tender (multiple methods per sale) supported. | Must |
| FR-SFT-80 | The POS SHALL record each payment transaction in an **append-only** ledger and reconcile card/transfer settlements against the bank (Pichincha, Guayaquil) by número de comprobante. | Must |
| FR-SFT-81 | The POS SHALL flag a transfer payment as `pending_verification` → `confirmed` when ref + amount + date + account match, per bank acreditación window (SPI cuts 7h50/11h50/15h59). | Must |

#### Receipt & trace
| ID | Requirement | Priority |
|---|---|---|
| FR-SFT-82 | Every receipt SHALL carry a **trace QR** (GS1 Digital Link where applicable) that resolves to the full trace of the items sold (parcel, planting/harvest dates, lab results, journey). | Must |
| FR-SFT-83 | The receipt SHALL show the SRI reference (clave de acceso) once Odoo emits the fiscal document, and the lot codes sold. | Must |
| FR-SFT-84 | The POS SHALL print/queue receipts (thermal printer) and support digital (e-mail/WhatsApp/wallet) delivery. | Should |

#### Roles, permissions & controls (see B8)
| ID | Requirement | Priority |
|---|---|---|
| FR-SFT-85 | The POS SHALL enforce **role-based access** (Cashier, Shift supervisor, Farm manager, Owner/admin) with **deny-by-default** per action. | Must |
| FR-SFT-86 | Sensitive actions (price override, void, refund, no-sale drawer, stock write-off) SHALL require a **supervisor step-up (PIN) override** capturing actor + approver + reason + time. | Must |
| FR-SFT-87 | The POS SHALL emit **exception reports** (repeated voids, refunds under threshold, frequent manual discounts, no-sale opens, cash variance, post-close stock edits) per user/shift. | Must |
| FR-SFT-88 | Every POS action SHALL be written to an **append-only, hash-chained audit trail**, anchored to Hyperledger (FoodTraze) per FR-SFT-66. | Must |

#### Offline (hybrid) & sync
| ID | Requirement | Priority |
|---|---|---|
| FR-SFT-89 | The POS SHALL operate **offline at market stalls**: complete cash sales locally (local receipt + lot/trace recorded on-device), queue them, and reconcile/regularize when connectivity returns. | Must |
| FR-SFT-90 | The POS SHALL operate **online at the counter**: full factura flow via Odoo. Mode is per-till/per-session. | Must |
| FR-SFT-91 | Queued offline sales SHALL replay **idempotently** (no double-post) and emit the SRI document via Odoo once online. | Must |

#### Daily close & reconciliation
| ID | Requirement | Priority |
|---|---|---|
| FR-SFT-92 | The POS SHALL support **blind cash count**, opening float, cash drawer per cashier, and a **Z-report / daily close** (X-report mid-shift). | Must |
| FR-SFT-93 | Daily close SHALL reconcile expected vs counted cash, list card/transfer/wallet settlements, and record deposits (per finance control: deposit > $1,000 within 1 business day). | Must |
| FR-SFT-94 | The POS SHALL reconcile transfers against bank comprobantes (Pichincha/Guayaquil) and surface unmatched items. | Must |

#### Odoo / SRI hand-off
| ID | Requirement | Priority |
|---|---|---|
| FR-SFT-95 | On sale completion (online), the POS SHALL drive Odoo to create/post the invoice and obtain the **clave de acceso** (factura 01; guía 06 for dispatch; retención 07 when applicable). | Must |
| FR-SFT-96 | The POS SHALL register the production lot in Odoo (`register_production_lot`) and the trace (`register_trace_event`) so the sale is joined to the chain by lot + comprobante. | Must |
| FR-SFT-97 | All Odoo calls SHALL be scoped `db` + `company_id` (RUC) + tenant; no write may cross a RUC boundary. | Must |

### A4. Non-functional requirements (NFR-SFT-16 …)
| ID | Requirement | Target |
|---|---|---|
| NFR-SFT-16 | Checkout latency (add line → total) on-device | ≤ 100 ms p95 |
| NFR-SFT-17 | Offline sale completion (local) | works with no network; sync ≤ 60 s after reconnect |
| NFR-SFT-18 | Payment data is PCI-aware: no raw card PAN stored; tokenized auth reference only | 100% |
| NFR-SFT-19 | Audit trail completeness (every POS action) | 100% (append-only, hash-chained) |
| NFR-SFT-20 | Cross-tenant/RUC isolation of POS data | enforced + tested |
| NFR-SFT-21 | Availability of the POS surface | 99.5% monthly; offline mode covers connectivity loss |
| NFR-SFT-22 | Privacy (LOPDP): customer payment/identity data minimized, consented, retention-limited | compliant |

### A5. UI/UX Specification & System-Wide Design Language

The POS UI/UX MUST be **world-class: incredible, simple, usable** — a cashier is productive in minutes and
moves a line fast. It inherits the **system-wide SomaTech / YACHAQ design language verbatim** (no invented
colors or styles), so the POS looks and feels like the rest of the platform.

#### A5.1 System-wide design tokens (source of truth: `www.yachaq.ai` + `somatech.dev`)
| Token | Value | Use |
|---|---|---|
| Brand (primary) | **`#FF4D00`** | primary actions, accents, `::selection`, section rules, focus |
| Ink | **`#050505`** | primary text; dark-mode surface |
| Surface — dark | `#050505` (sections) · `#121212` (cards) | dark mode |
| Surface — light | `#f5f5f5` (cards) · `#fafafa` (panels) · `#ffffff` | light mode |
| Muted text | `#555`/`#666`/`#444` · `rgba(255,255,255,0.5–0.65)` | secondary text |
| Borders | `rgba(0,0,0,0.05–0.08)` · `rgba(255,255,255,0.05–0.10)` | hairlines |
| Type — display | **Geist** 900, UPPERCASE, `letter-spacing:-0.06em` | headings/amounts hero |
| Type — body | **Inter** 400–700 | labels, body |
| Type — numeric | **JetBrains Mono** | prices, totals, refs, comprobante numbers |
| Shape | pill buttons (`rounded-full`), `rounded-2xl` cards, thin `#FF4D00` rule before section labels, dark/light toggle, `shadow-brand/10` | everywhere |
| Density | `html{font-size:85%}` — compact, information-dense but calm | global |

> **Rule:** the POS introduces **no new brand colors**. Semantic status colors (success/warn/error) are
> used sparingly and accessibly (contrast ≥ 4.5:1), never for decoration. Dark + light both supported (REQ-22).

#### A5.2 UX laws (benchmark: Shopify, Final POS, Framna, Bright Inventions, Snabble, NielsenIQ)
| # | Law | Applied to the Farm POS |
|---|---|---|
| 1 | **Speed is the metric** | ≤ 2 taps to ring a best-seller; barcode/QR scan > typed search; measured taps from "that's everything"→pay |
| 2 | **One-tap best-sellers** | first screen = a smart grid of top products **by real sales data**, not alphabet |
| 3 | **Split layout** | cart/lines + total on one side; actions + payment + customer on the other (fewer click-paths) |
| 4 | **Don't Make Me Think** | one obvious next action; strong button hierarchy (primary = `#FF4D00`, larger) |
| 5 | **Cut useless steps** | no routine confirmations; no mandatory customer fields for walk-ins; receipts = **one question** (print / e-mail / skip) |
| 6 | **Recognizable payments** | cash / card / transfer / wallet shown as **icon + text label**, familiar patterns |
| 7 | **Forms for speed** | vertical fields, labels above inputs, remove every non-essential field (transfer capture) |
| 8 | **Motion = clarity only** | informative animation for payment progress/success only; never decorative |
| 9 | **Touch-first** | large targets, generous spacing, thumb-reachable primary actions on mobile |
| 10 | **Consistent + accessible** | same UI on counter + mobile; high contrast; colorblind-safe status |
| 11 | **Contextual relevance** | show only what the current step needs (role-gated: extra actions stay hidden, not disabled) |
| 12 | **Brand-consistent receipt** | receipt carries the farm brand + trace QR (FR-SFT-82) |

#### A5.3 UX requirements (FR-SFT-98 …)
| ID | Requirement | Priority |
|---|---|---|
| FR-SFT-98 | The POS home SHALL show a **one-tap smart grid** of top products (by real sales data), with search + barcode/QR scan always reachable. | Must |
| FR-SFT-99 | The checkout SHALL use a **split layout** (cart+total \| actions+payment) with a single visually-prominent primary action per step. | Must |
| FR-SFT-100 | Payment selection SHALL present **icon + text** buttons (Cash / Card / Transfer / Wallet) and a fast numeric keypad for cash (auto change). | Must |
| FR-SFT-101 | Receipt SHALL be a **single question** (print / e-mail / skip) with no extra screens; tips/prompts, if any, occur on the reader, not as extra stops. | Must |
| FR-SFT-102 | The POS SHALL render in **dark + light** using the system-wide tokens (A5.1) with no bespoke styling, and meet WCAG AA contrast. | Must |
| FR-SFT-103 | Every interactive control SHALL have a **touch target ≥ 44 px**, clear pressed/confirmed state, and the whole flow SHALL be navigable without a mouse. | Must |
| FR-SFT-104 | Role-gated actions SHALL be **hidden** (not shown-disabled) for unauthorized roles, with a clear warning + step-up on sensitive actions (FR-SFT-86). | Must |

### A6. Data provenance — SRI data MUST come from Odoo (hard rule)
**No SRI data element is authored, hardcoded, or re-derived in SomaFood. Every SRI value flows from the
existing Odoo SRI system (`l10n_ec_pos` + `l10n_ec_edi`) — the single source of truth for fiscal data.**

| SRI data element | Source of truth (always Odoo) |
|---|---|
| Document types (factura 01, guía 06, retención 07) | Odoo SRI document-type table |
| **Clave de acceso** (49-digit) | Odoo generates; POS displays on receipt |
| **Tax codes** (IVA 15/5/0, ICE, IRBPNR, ISD) | Odoo `l10n_ec.tax.code` resolver |
| **Formas de pago** codes (Tabla 01) | Odoo SRI payment-code table |
| RUC / cédula validation | Odoo live SRI lookup + mod-10/mod-11 |
| XML 2.1.0 + XAdES-BES signing + SOAP + authorization | Odoo (`post_invoice`) |
| Authorization number / date (RIDE) | Odoo (`l10n_ec_sri_auth_number`, `l10n_ec_authorization_date`) |

**Farm POS adds only the farm layer Odoo lacks** (lot FIFO, trace QR, variable weight, smart pricing/margin,
transfer reconciliation, roles, Z-report), then **posts the sale to Odoo**, which returns the SRI voucher +
clave de acceso printed on the receipt. **No parallel SRI logic, no re-computed tax, no hand-built XML in
SomaFood.** This is ADR-SFT-007. `[VERIFY]` The one known data-quality defect in Odoo's source data (the
`pos.config` payment-code labels vs. the real SRI Catálogo, B5) MUST be fixed Odoo-side (R-SFT-POS-06)
so the values drawn from it are correct.

### A7. Add Client — SRI taxpayer onboarding (drives Odoo `detect_taxpayer` / `get_client_data` / `create_partner`)
When a cashier adds a new person or company in the Farm POS, the POS **drives the existing Odoo SRI
lookup pipeline** to validate the ID and auto-fill the partner **by taxpayer / company type**. The POS
authors **no** taxpayer classification — Odoo decides persona natural vs. jurídica, retention, and the CF
limit. This is the state-of-the-art "one-tap verified client" flow.

#### A7.1 Flow (one obvious next action, ≤ 3 taps after ID entry)
1. **ID entry + live checksum.** Enter **Cédula** (10 digits) / **RUC** (13 digits) / **Passport/foreigner**.
   Odoo `rules.validate_vat` runs **mod-10** (cédula) / **mod-11** (RUC) checksum live; `classify_ruc`
   detects `person_type` from the RUC's **3rd digit** (natural vs. jurídica). Invalid → inline error, no submit.
2. **One tap "Search in SRI"** (`sri_lookup` service → `detect_taxpayer` → live `ConsolidadoContribuyente`
   via `obtenerPorNumerosRuc` / `obtenerPorNumeroCedula` / `obtenerPorRazonSocial`).
3. **Auto-fill by taxpayer type** (real registry fields — see A7.2). No re-keying.
4. **Status badges** rendered from SRI flags (estado, contribuyente especial, agente de retención, obligado a
   contabilidad, RIMPE, contribuyente fantasma) — these drive retention, the CF $50 limit, and invoice needs.
5. **Create in Odoo** via `create_partner` (idempotent by VAT). Odoo fills `street` (dirección+cantón+provincia),
   `phone`, `email` when the SRI has them and **asks only for what the SRI lacks** (`missing_from_sri` prompts:
   name / street / email / phone) — never more.

#### A7.2 Adaptive form by taxpayer / company type (from `classify_ruc` / `taxpayer_profile`)
| Type | Detection | Fields the POS shows (auto-filled from SRI) |
|---|---|---|
| **Persona natural** | cédula 10d, or RUC 13d with 3rd digit 0–5 | name (`razon_social`), personal ID, dirección, teléfono, email |
| **Persona jurídica / sociedad** | RUC 13d with 3rd digit **6 or 9** | **razón social**, **nombre comercial**, RUC, dirección legal, teléfono, email, legal-rep contact |
| **Extranjero / passport** | passport / foreigner ID | name, country, foreign ID (no SRI registry → manual name, no auto-fill) |
| **Consumidor Final** | `is_consumidor_final(vat)` | no identification needed; CF **$50 limit** enforced (factura required above it) |

#### A7.3 Real SRI fields consumed (source of truth = Odoo `sri_client` / `taxpayer_profile`)
`razon_social`, `nombre_comercial`, `estado` (ACTIVO/PASIVO), `clase_contribuyente`, `tipo_contribuyente`,
`actividad_economica`, `codigo_actividad`, `direccion`, `canton`, `provincia`, `telefono`, `email`,
`fecha_inicio_actividades`, `contribuyente_especial`, `contribuyente_fantasma`, `regimen_rimpe`,
`obligado_contabilidad`, `agente_retencion`. Derived (Odoo decides): `retention_applies`, `cf_limit_applies`,
`cf_limit`, `missing_for_invoice`, `legally_required`.

#### A7.4 Add-Client requirements (FR-SFT-105 …)
| ID | Requirement | Priority |
|---|---|---|
| FR-SFT-105 | The Add Client form SHALL accept Cédula / RUC / Passport and run Odoo's **mod-10/mod-11** checksum live, rejecting invalid IDs before submit. | Must |
| FR-SFT-106 | On "Search in SRI" the POS SHALL call the Odoo `detect_taxpayer`/`get_client_data` lookup and **auto-fill** name/razón social, dirección, teléfono, email from the live SRI registry — never requiring re-keying of data the SRI has. | Must |
| FR-SFT-107 | The form SHALL **adapt to taxpayer type** (persona natural / jurídica / extranjero / CF) driven by Odoo `classify_ruc` (RUC 3rd digit), showing only the relevant fields. | Must |
| FR-SFT-108 | The POS SHALL display SRI status badges (estado, contribuyente especial, agente de retención, obligado a contabilidad, RIMPE) and act on Odoo's derived flags: `retention_applies`, `cf_limit_applies` ($50 CF limit). | Must |
| FR-SFT-109 | Client creation SHALL go through Odoo `create_partner` (idempotent by VAT) and ask **only** for fields the SRI lacks (`missing_from_sri`); the POS SHALL NOT invent taxpayer classification or SRI data (A6). | Must |
| FR-SFT-110 | If the SRI returns estado ≠ ACTIVO the POS SHALL warn (soft-block) before invoicing to that client. | Should |

---

## PART B — RFP / COMPETITIVE BENCHMARK

### B1. Farm POS benchmark (market, Oct–Dec 2026)
| System | Strength | Weight/variable qty | Lot stock | Trace QR | Offline | Roles | Weakness for us |
|---|---|---|---|---|---|---|---|
| **Locally Grown** | Tap-to-Pay, no hardware, instant payout | ✅ price-by-lb | ❌ | ❌ | partial | basic | marketplace-centric |
| **Local Line** | inventory + POS + wholesale | ✅ | pooled | ❌ | partial | medium | $99/mo, proprietary terminal |
| **Barn2Door** | D2C farm store | ✅ | pooled | ❌ | partial | medium | retail-focused |
| **GrazeCart** | meat-by-weight, shipping | ✅ best-in-class | by unit | ❌ | partial | medium | meat/shipping-centric |
| **Square / Lightspeed** | scale, payments, CRM | manual | ❌ | ❌ | ✅ | ✅ best | **not farm/lot/trace aware** |
| **AMS / FarmTrace** | farmers-market, offline, chain-of-custody | ✅ | batch | ✅ CoC | ✅ | ✅ | not farm-to-fork QR, not Ecuador SRI |

**Conclusion:** the generic leaders (Square, Lightspeed) win on roles/payments/offline but are **not
lot-based, not trace-QR, not farm-to-fork**. The farm leaders (GrazeCart, Local Line) do weight well but
lack lot genealogy + trace QR + Ecuador SRI. **SomaFood's wedge = lot FIFO + trace QR + farm-aware margin,
on top of world-class roles/payments/offline.** No incumbent ships all three together.

### B2. Ecuadorian payments benchmark (2026)
| Method | Scheme / rail | Merchant cost | SRI code | Notes |
|---|---|---|---|---|
| Cash | USD | — | 01 | still dominant at markets |
| Debit card | Visa/MC/Maestro | ~2.5–4.5% (datáfono) | 16 | everyday card at POS |
| Credit card | Visa/MC/Diners | ~2.5–4.5% | 19 | **diferidos** (installments) common |
| DeUna (Pichincha) | wallet/QR | **0%** | 17 | 6M+ users, 620k merchants |
| PayPhone | wallet/gateway | 5%+IVA (card) | 17 / 16 / 19 | withdraw-to-bank ~6% |
| Bank transfer (SPI) | BCE interbank | low | 20 / 21 | B2B + wholesale; acreditación by SPI cut-off |
| PagoEfectivo | cash code | — | — | online cash |

**Implication:** the POS must support **cash + card (16/19) + transfer (20/21) + wallet (17)** and map each
to its SRI payment code on the factura (Odoo emits; SomaFood supplies the method + reference).

### B3. Payment & reconciliation data model (from bank comprobantes)
A transfer *comprobante* (verified for **Banco del Pichincha** and **Banco de Guayaquil**) carries the
fields we capture and reconcile (FR-SFT-77/80/81):

| Field | Pichincha | Guayaquil | POS use |
|---|---|---|---|
| **Número de comprobante** | ✅ | ✅ (9-digit, from *movimientos*) | **reconciliation key** |
| Cuenta origen + titular + identificación | ✅ | ✅ | verify payer |
| Fecha / hora | ✅ | ✅ | match to sale |
| Monto | ✅ | ✅ | match amount |
| Concepto / motivo | ✅ | ✅ | map to sale/order ref |
| Cuenta destino (farm) | ✅ | ✅ | which farm account |
| Estado / acreditación (SPI) | same-day if *convenio*, else next business day | SPI cuts 7h50/11h50/15h59 | `pending_verification`→`confirmed` |

> **Note (Guayaquil):** the comprobante *document* number ≠ the transaction code — reconcile on the
> **número de comprobante** specifically. Pichincha verification needs *origin account + fecha + nº comprobante*.

### B4. Role & internal-controls benchmark (finance + POS best practice)
Gold standard = **segregation of duties**: no single person *initiates + approves + records + reconciles +
holds the asset*. Four duty categories: **Authorization · Custody · Recording · Reconciliation**.
A sensitive action is **a "moment", not a password handover** (supervisor PIN step-up; both users audited).

#### Role × action matrix (deny-by-default)
| Action | 🧾 Cashier | 🔑 Shift supervisor | 🌾 Farm manager | 👑 Owner/admin |
|---|---|---|---|---|
| Ring sale, take cash/card/transfer/wallet, receipt + trace QR | ✅ | ✅ | ✅ | ✅ |
| Own till session (open/close, blind count) | ✅ | ✅ | ✅ | ✅ |
| Price override / exceptional discount | ❌ (PIN) | ✅ ≤ threshold | ✅ | ✅ |
| Void completed sale / refund | ❌ (PIN) | ✅ ≤ threshold + reason | ✅ | ✅ |
| No-sale drawer open | ❌ (logged) | ✅ | ✅ | ✅ |
| Stock adjust / write-off / backdate | ❌ | request | ✅ | ✅ |
| Products, lot prices, cost/margin reports | ❌ | own-shift totals | ✅ | ✅ |
| Daily close (Z), reconcile transfers | ❌ | blind count | ✅ | ✅ |
| Assign cashiers / change permissions | ❌ | ❌ | request | ✅ (independent approval) |
| Tenant/Odoo/SRI config, bank accounts, audit + Hyperledger | ❌ | ❌ | ❌ | ✅ |

**Anti-theft exception reports:** repeated voids, refunds just under threshold, frequent manual discounts,
no-sale opens, cash variance, post-close stock edits — flagged per user/shift (a prompt to investigate).

**Finance separation:** cash-holder ≠ bank-reconciler; supervisor approves every refund (reason +
customer signature); deposits > $1,000 within 1 business day; surprise cash counts.

### B5. Requirement baseline derived (REQ-POS-xx) + gap
| ID | Requirement (from benchmark) | Priority | Gap |
|---|---|---|---|
| REQ-POS-01 | Lot-based FIFO stock decrement (our edge) | MUST | new build |
| REQ-POS-02 | Trace QR per receipt (our edge) | MUST | new build |
| REQ-POS-03 | Variable weight/qty pricing + margin (GrazeCart parity) | MUST | new build |
| REQ-POS-04 | Ecuador payments: cash/card/transfer/wallet + SRI codes (B2) | MUST | new build |
| REQ-POS-05 | Transfer reconciliation by nº comprobante (B3) | MUST | new build |
| REQ-POS-06 | Segregation-of-duties roles + step-up override (B4) | MUST | extend existing roles |
| REQ-POS-07 | Exception reports (anti-theft) | MUST | new build |
| REQ-POS-08 | Hybrid offline till + online counter (B-market) | MUST | extend offline queue |
| REQ-POS-09 | Daily close / Z-report / deposits (finance control) | MUST | new build |
| REQ-POS-10 | Odoo/SRI hand-off (factura 01/06/07) via bridge | MUST | depend on MiMoCode tools |
| REQ-POS-11 | Odoo POS parity for the legal transaction (one source of truth) | MUST | ADR-SFT-007 |

### B5. Odoo POS as-built survey (2026-12-07) & farm-POS gap
Survey of the real `l10n_ec_pos` (odoo_saas_ecuador). **The SRI core is strong; the farm/receipt layer is not.**

**Already implemented (Odoo `l10n_ec_pos` + core `point_of_sale`):** SRI state machine
(`draft→signed→sent→authorized/rejected/annulled`); 49-digit access key (codDoc 01); real
`l10n_ec.tax.code` resolver (IVA/ICE/IRBPNR/ISD); factura 2.1.0 XML + XAdES-BES signing + SOAP
transmit + authorization poll; CF $50 limit; annulment rules (CF never, others day-7) + unlink
protection; transmission policy (online/batch/manual) + offline contingency + hourly retry cron + 24h
window; live SRI RUC/cédula lookup (mod-10/mod-11) + partner-validation UI; back-office transmit /
verify / annul / cancel actions.

**Missing for a practical Ecuadorian farm (farm-to-fork):**
| # | Gap | Owner |
|---|---|---|
| 1 | **Reprint receipt / reimpresión** — no way to reprint a past ticket | SomaFood POS + Odoo |
| 2 | **RIDE + full legal receipt** — receipt only prints the clave de acceso, not the **authorization number/date, RUC, estab/ptoEmi** the RIDE legally requires; no RIDE PDF | Odoo (MiMoCode) |
| 3 | **Lot / trace QR on the receipt** (FR-SFT-82) | SomaFood (our seam) |
| 4 | **Variable weight / scale** pricing (FR-SFT-71) | SomaFood |
| 5 | **Bank-transfer comprobante capture + reconciliation** (Pichincha/Guayaquil, FR-SFT-77..81) | SomaFood |
| 6 | **Segregation-of-duties roles** + step-up override + exception reports (FR-SFT-85..87) | SomaFood |
| 7 | **Farm daily-close / Z-report / deposits** (FR-SFT-92..94) | SomaFood |

> **`[VERIFY]` — SRI payment-code compliance bug (BLOCKER before trusting `<formaPago>`):** the
> `pos.config` `l10n_ec_payment_code` labels **contradict** `pos.order`'s own SRI Tabla 01 comment,
> and **both disagree with the real SRI Catálogo de Formas de Pago** (Ecuadorian source 2026: debit
> `16`, credit `19`, e-money/DeUna `17`). Example: label "01 – Transferencia" vs comment "01 = sin
> sistema financiero" vs real "01 = efectivo"; "20 – Efectivo" vs comment "20 = otros". This writes a
> wrong `<formaPago>` into the electronic voucher. **Must be reconciled against the official SRI
> catálogo and fixed (Odoo side) before we rely on it.** Tracked as R-SFT-POS-06.

**Add-list to reach "practical Ecuadorian farm POS":** the 7 gaps above, delivered as SomaFood Farm POS
(SFT-24 Part A) for 3–7 and surfaced 1–2 through our POS driving Odoo; the Odoo-side receipt/RIDE +
payment-code fix coordinated to MiMoCode (A2A). 

---

## PART C — ACCEPTANCE, RISK, GOVERNANCE

### C1. Acceptance method (b) artifact evidence (receipt + QR,
Z-report, reconciliation match); (c) a row in `08_COMPLIANCE_MATRIX.md`. This file is the POS
traceability-matrix source. Separation of duties applies to evidence too (SFT-00 §8): the code author
is not the sole approver of its own test evidence (SFT-11 §7).

### C2. Risks (ISO 31000)
| ID | Risk | Mitigation |
|---|---|---|
| R-SFT-POS-01 | Offline sale emits no SRI until online | queue + auto-emit + clear "pending invoice" state |
| R-SFT-POS-02 | Card data exposure | tokenized auth ref only; never store PAN (NFR-SFT-18) |
| R-SFT-POS-03 | Register theft / collusion | segregation of duties + step-up + exception reports |
| R-SFT-POS-04 | Odoo tools not yet live (MiMoCode) | surface contract frozen; POS degrades to "record sale, emit later" |
| R-SFT-POS-05 | Bank comprobante format drift (Pichincha/Guayaquil) | adapter per bank; reconcile on nº comprobante |

### C3. Dependencies
- **MiMoCode (odoo_saas_ecuador):** MCP write tools (`register_production_lot`, `record_lab_analysis`,
  `register_trace_event`) + `create_invoice`/`post_invoice`. Frozen contract in `docs/plans/a2a/`.
- **`integration/ODOO_FINANCE_POS_CONTRACT.md`:** boundary + mapping (parcel = `agro.plot`, Option A).
- **ADR-SFT-007:** the POS architecture decision.

### C4. Change Log
| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-07 | Initial consolidated POS Specification (Part A: FR-SFT-70..110, NFR-SFT-16..22) + RFP benchmark (Part B: farm POS, Ecuador payments, reconciliation data model, segregation-of-duties roles) + acceptance/risk/governance (Part C). **UI/UX specification & system-wide design language (§A5): brand tokens from www.yachaq.ai + somatech.dev (`#FF4D00` brand, `#050505` ink, Geist/Inter/JetBrains Mono), world-class POS UX laws (Shopify/Final/Framna/Bright Inventions/Snabble/NielsenIQ), UX FRs 98–104. Data provenance rule (§A6): all SRI data drawn from Odoo, never authored in SomaFood. Add Client — SRI taxpayer onboarding (§A7, FRs 105–110): drives Odoo detect_taxpayer/get_client_data/create_partner, adaptive form by taxpayer type (persona natural/jurídica/extranjero/CF), live mod-10/11 validation, SRI status badges, CF $50 limit.** Supersedes FR-SFT-52. Benchmark sources: Locally Grown, Local Line, Barn2Door, GrazeCart, Square, Lightspeed, AMS, FarmTrace; Norbr/FirmaOK/Factuplan/Omno (Ecuador payments); Pichincha/Guayaquil comprobante docs; UCSD/UF/UCLA/Penn internal-controls. |
