# 35 — Module Work Registration (execution board)

**Document ID:** SFT-35 · **Version:** 1.0 · **Date:** 2026-12-08
**Author:** SomaFoodTracking project team · **Owner:** Platform Owner
**Status:** Living execution ledger · **Review cycle:** on every wave close (or on scope change)
**Scope of record:** `docs/31_INDUSTRY_CAPABILITY_MATRIX.md` (SFT-31, v1.8 — frozen scope)
**Companion A2A channel:** `docs/plans/a2a/` (CLAIMS · INBOX · OUTBOX · LEDGER)

---

## 1. Purpose & scope

This board is the **execution ledger** for the frozen scope in **SFT-31 v1.8**. SFT-31 is the
**scope of record** (what is being built and why); this document (SFT-35) is the **work
registration** (which workstream owns which code, who is on it, its status, and its Definition of
Done).

Rules of engagement:

- **SFT-31 governs scope.** A row here never expands scope; it only registers who builds a
  workstream that SFT-31 already specifies. Scope changes go back to SFT-31 (§1.3 rules) + DEC-8.
- **No invented state.** Status values below are copied from the real A2A LEDGER/CLAIMS where a
  wave is active, and marked **📋/⏳ (unassigned)** where work is registered but not yet started.
- **A2A claiming is mandatory.** Before a large edit, an agent claims paths in
  `docs/plans/a2a/CLAIMS.md` and respects other agents' ACTIVE claims (see §6).

**Status markers** (same vocabulary as SFT-31):
✅ done · 🔨 in progress · 📋 spec only / unassigned · ⏳ pending (blocks/needs decision) ·
⏸ paused (scope-freeze hold) · ⛔ blocked (gated).

---

## 2. Workstream registry

One row per registered workstream. `WS-` IDs map to the SFT-31 tracked IDs (`CORE-*`, `NET-*`,
`PRED-*`, `MEM-*`/`BILL-*`/`LOG-*`, and the product bundles of the §8.1 naming table). Code
paths are fenced and are the **single source of truth** for where the code lives.

### 2.1 WS-CORE — SomaNetworkCore kernel (SFT-31 §8.2, CORE-1..CORE-15)

| WS ID | Workstream | Scope (SFT-31) | Code paths | Assigned agent | Status | Depends-on |
|---|---|---|---|---|---|---|
| WS-CORE-1 | Identity & access (one registration, SYS ADMIN, tenant/RUC) | §8.2 CORE-1 | `apps/identity/`, `apps/core/` | MiMo-SFT | 🔨 | — |
| WS-CORE-2 | Membership & billing admin (PlanConfig, floors, engine versioning) | §8.2 CORE-2 · §6.3 | `apps/billing/` (new) | — (unassigned) | ⏳ | WS-CORE-1, WS-ECON |
| WS-CORE-3 | Master-data admin (People/Customer/Product, InputMaterial, seeds, frozen code lists) | §8.2 CORE-3 | `apps/catalog/models.py`, `apps/directory/` | MiMo-SFT | 🔨 | — |
| WS-CORE-4 | Documents & evidence (MinIO WORM, templates, COA, POD) | §8.2 CORE-4 | `apps/compliance/`, MinIO seam | — (unassigned) | ⏳ | WS-CORE-3 |
| WS-CORE-5 | Traceability kernel (hash chain, CTE, Fabric, verify-chain, recall) | §8.2 CORE-5 | `apps/traceability/` | MiMo-SFT | 🔨 | WS-CORE-3 |
| WS-CORE-6 | Market administration (matching, platform-as-vendor, transparency view) | §8.2 CORE-6 | `apps/market/` (new) | — (unassigned) | 📋 | WS-CORE-5 |
| WS-CORE-7 | Notifications (email/WhatsApp/push) | §8.2 CORE-7 | `apps/notify/` (new) | — (unassigned) | 📋 | WS-CORE-1 |
| WS-CORE-8 | Job monitoring (workers, queues, retries, DLQ) | §8.2 CORE-8 | `apps/core/` (jobs) | — (unassigned) | 📋 | — |
| WS-CORE-9 | Audit (immutable log, acting-for, attributable writes) | §8.2 CORE-9 | `apps/core/` (audit) | MiMo-SFT | 🔨 | — |
| WS-CORE-10 | Settings & feature flags (per-tenant toggles, plan gating) | §8.2 CORE-10 · §8.7 | `apps/core/` (flags) | — (unassigned) | 📋 | WS-CORE-2 |
| WS-CORE-11 | API & portal (REST + public surfaces) | §8.2 CORE-11 | `apps/core/api.py`, `apps/portal/` | MiMo-SFT | 🔨 | — |
| WS-CORE-12 | AI assistant admin (Yachaq AI, tool registry, RAG, rate limits) | §8.2 CORE-12 · §8.5 | `apps/ai/`, `apps/ai/api/views.py` | — (unassigned) | ⏳ | WS-CORE-1, WS-CORE-15 |
| WS-CORE-13 | Reporting (dashboards, exports) | §8.2 CORE-13 | `apps/reports/` (new) | — (unassigned) | 📋 | WS-CORE-5 |
| WS-CORE-14 | Export & e-accounting (electronic accounting, Odoo sync) | §8.2 CORE-14 · §6.5 | `apps/odoo_bridge/` | MiMo-SFT | 🔨 | WS-ODOO |
| WS-CORE-15 | SpiceDB authorization layer (relationship RBAC, ZedTokens) | §8.3 | `apps/core/security/` (+ Voyant seam) | — (unassigned) | 🔨 | WS-CORE-1 |

### 2.2 WS-PROD — vertical product bundles (SFT-31 §8.1 naming table)

Product = a **module bundle** over `SomaNetworkCore` (same codebase, feature activation). Names
marked ✅ in SFT-31 §8.1 are owner-fixed; others await DEC-23 naming confirmation.

| WS ID | Product (bundle) | Vertical code | Code paths | Assigned agent | Status | Depends-on |
|---|---|---|---|---|---|---|
| WS-PROD-FARM | **SomaFoodTracking** ✅ (FARM, CROP-PACKS, HARVEST, GENEALOGY, HR-127..130, LAB, CANNABIS-GATE) | `agriculture` | `apps/farm/`, `apps/agri/`, `apps/directory/` | MiMo-SFT | 🔨 | WS-CORE-1/3/5 |
| WS-PROD-CANNABIS | CANNABIS-GATE (Lic.1–7 capability gates, SFT-31 §10.2) | `agriculture` (cannabis) | `apps/agri/**` | MiMo-SFT | 🔨 ACTIVE | WS-PROD-FARM |
| WS-PROD-POS | **SomaRetailPOS** ✅ (LANE-POS, SCALES, FEFO, multi-lane, Z-reports) | `food_retail` | `apps/pos/` | MiMo-SFT | 🔨 | WS-POS-CORE |
| WS-PROD-RESTAURANT | **SomaRestaurantManager** ✅ (KDS, cashier, MENU-BOM, tables, split bills) | `restaurant` | `apps/pos/`, `apps/restaurant/` (new) | — (unassigned) | 📋 | WS-POS-CORE |
| WS-PROD-LOGISTICS | **SomaLogistics** ✅ (fleet, routing, cold-chain, POD, driver payout) | `transport_logistics` | `apps/logistics/` (new) | — (unassigned) | 📋 | WS-ECON-LOG |
| WS-PROD-HOTEL | **SomaHotelManager** ✅ (rooms, reservations, folio, housekeeping) | `hotel` | `apps/hotel/` (new) | — (unassigned) | 📋 | WS-POS-CORE |
| WS-PROD-MARKET | **SomaMarketplace** ✅ (MT-1..9, sponsorship, baskets) | cross-vertical (§5) | `apps/market/` (new) | — (unassigned) | 📋 | WS-CORE-6 |
| WS-PROD-SEED | **SomaSeedBank** ✅ (seed registry NET-8) | `agriculture` | `apps/agri/seed*`, `apps/catalog/` | — (unassigned) | 📋 | WS-CORE-3 |
| WS-PROD-WORK | **SomaWork** ✅ (work marketplace NET-2, HR-127..130) | cross-vertical | `apps/work/` (new) | — (unassigned) | 📋 | WS-CORE-1 |
| WS-PROD-OTHER | 20+ named verticals (SomaLivestock, SomaAqua, SomaProcess, SomaManufacturing, SomaWholesale, SomaPro, SomaEdu, SomaHealth, …) | see §8.1 table | per-bundle | — (unassigned) | 📋 | WS-CORE-* |

> **Extension-point rule (SFT-31 §8.8):** vertical bundles implement kernel extension points
> (generic POS kernel, contracts, billing, catalog, CTE types) — **no vertical logic in the
> kernel, no microservice sprawl** (feature activation over one codebase).

### 2.3 WS-ECON — economic engine legs (SFT-31 §6.3/§6.6/§6.10)

| WS ID | Workstream | Scope (SFT-31) | Code paths | Assigned agent | Status | Depends-on |
|---|---|---|---|---|---|---|
| WS-ECON-MEM | Membership + PlanConfig (MEM-1..5, hybrid per-member DEC-16) | §6.3 · §6.9 | `apps/billing/` (new) | — (unassigned) | ⏳ | WS-CORE-2 |
| WS-ECON-ENGINE | Dynamic rate engine (BILL-1..5, AI-calibrated + floors) | §6.6 · §6.9 | `apps/market/rates/` (new) | — (unassigned) | ⏳ | WS-CORE-6 |
| WS-ECON-LOG | Logistics legs (LOG-1..5, delivery fee, payout floors) | §6.10 | `apps/logistics/` (new) | — (unassigned) | ⏳ | WS-ECON-ENGINE |
| WS-ECON-ODOO | Odoo fiscal seam (money never moves in SMT) | §6.5 | `apps/odoo_bridge/` | MiMo-SFT | 🔨 | — |

### 2.4 WS-NET — SOMA network model (SFT-31 §7, NET-1..NET-10)

| WS ID | soma.lat concept | Scope | Code paths | Assigned agent | Status | Depends-on |
|---|---|---|---|---|---|---|
| WS-NET-1 | Two-crop model (cannabis engine + food; permaculture) | §7 NET-1 | `apps/agri/**` | MiMo-SFT | 🔨 | WS-PROD-CANNABIS |
| WS-NET-2 | Single registration + work marketplace | §7 NET-2 | `apps/identity/`, `apps/work/` | — (unassigned) | 📋 | WS-CORE-1 |
| WS-NET-3 | Transparency ledger (anonymized public view) | §7 NET-3 | `apps/market/`, `apps/core/audit` | — (unassigned) | 📋 | WS-CORE-9 |
| WS-NET-4 | Farm sponsorship (fixed price, trial) | §7 NET-4 | `apps/market/` (new) | — (unassigned) | 📋 | WS-CORE-6 |
| WS-NET-5 | Home-buyer baskets (2/4/6, à-la-carte, 24–48h) | §7 NET-5 | `apps/market/` (new) | — (unassigned) | 📋 | WS-PROD-MARKET |
| WS-NET-6 | Affiliated POS ("etiqueta naranja") | §7 NET-6 | `apps/pos/`, `apps/restaurant/` | — (unassigned) | 📋 | WS-PROD-POS |
| WS-NET-7 | Food stamps ("sellos de comida") | §7 NET-7 · DEC-25 | `apps/market/` (new) | — (unassigned) | 📋 ⏳legal | WS-CORE-6 |
| WS-NET-8 | Seed bank (local seeds per region) | §7 NET-8 | `apps/agri/seed*`, `apps/catalog/` | — (unassigned) | 📋 | WS-CORE-3 |
| WS-NET-9 | Yachaq AI assistant (photo diagnosis, WhatsApp) | §7 NET-9 | `apps/ai/` | — (unassigned) | 📋 | WS-CORE-12 |
| WS-NET-10 | Constitutional promises (governance floors) | §7 NET-10 · §6.6 | policy (engine objectives) | — (unassigned) | 📋 | WS-ECON-ENGINE |

### 2.5 WS-PRED — prediction modules on Voyant (SFT-31 §8.4, PRED-1..PRED-7)

Data source of record: **Voyant** (`voyant.sensor.aggregates`, `voyant.windowed_aggregation.v1`,
rollup APIs). Model class is stated honestly in SFT-31 §8.4 (several are **⏳** until validated).

| WS ID | Prediction | Scope | Code paths | Assigned agent | Status | Depends-on |
|---|---|---|---|---|---|---|
| WS-PRED-1 | Yield | §8.4 PRED-1 | `apps/ai/` (models) | — (unassigned) | 📋 ⏳model | WS-CORE-12 |
| WS-PRED-2 | Harvest window (thermal-time) | §8.4 PRED-2 | `apps/agri/` | — (unassigned) | 📋 | WS-PROD-FARM |
| WS-PRED-3 | Irrigation need (water balance) | §8.4 PRED-3 | `apps/ai/` (models) | — (unassigned) | 📋 ⏳model | WS-PRED-1 |
| WS-PRED-4 | Pest & disease risk | §8.4 PRED-4 | `apps/ai/` (models) | — (unassigned) | 📋 | WS-PRED-1 |
| WS-PRED-5 | Quality (cacao moisture/fermentation) | §8.4 PRED-5 | `apps/ai/` (models) | — (unassigned) | 📋 ⏳model | WS-PRED-1 |
| WS-PRED-6 | Demand / price (feeds engine §6.6) | §8.4 PRED-6 | `apps/market/rates/` | — (unassigned) | 📋 ⏳model | WS-ECON-ENGINE |
| WS-PRED-7 | Delivery time (SomaLogistics) | §8.4 PRED-7 | `apps/logistics/` | — (unassigned) | 📋 ⏳model | WS-ECON-LOG |

---

## 3. Current wave state (seeded from the real A2A LEDGER — 2026-12-08)

| Wave | Scope | Agent | State | Notes |
|---|---|---|---|---|
| Farm-record CRUD + quality gates (P0) | `apps/farm/`, `apps/directory/` | MiMo-SFT | ✅ landed | CSRF root cause fixed; live-DB reality purge (FARM-4) complete |
| Typed colour-coded farm areas (P1, MAP-1..4) | `apps/directory/area_types.py` | MiMo-SFT | ✅ landed | `area_types.py` = single source of truth |
| Farm management + live SRI (P2, FARM-1..4) | `apps/directory/sri.py`, `apps/core/management/commands/**` | MiMo-SFT | ✅ landed | real-data-only DB (seed opt-in guard) |
| Crop process packs (banana/coffee/cacao) | `apps/agri/**`, `docs/29_CROP_PROCESS_PACKS.md` | MiMo-SFT | ✅ landed | FR-SFT-140..147; common-core + per-crop |
| Farm POS domain engine + delivery | `apps/pos/`, `apps/core/api.py` | MiMo-SFT | ✅ landed | industry-neutral POS domain engine |
| **Cannabis wave (REQ-13 + license gates)** | `apps/agri/**` | **MiMo-SFT** | **🔨 ACTIVE** | THC citation verified; AM 003-2025 seven-type catalog; research doc 2026-12-08 |
| Odoo outbound connector (WS-ODOO) | `apps/odoo_bridge/` | MiMo-SFT | 🔨 finishing | built + hardened (TDD), **uncommitted** — lead reviews/commits |
| Voyant sensor↔SomaFood link | `apps/interop/`, `apps/sensors/` | MiMo-SFT | ✅ live | VOYANT-INT-SOMAFOOD-1.0 end-to-end |
| Client platform → TypeScript (DEC-L24) | `soma-ts/` (npm workspaces) | MiMo-SFT | ✅ landed | 23 Dart parity cases; `somaflutter/` deleted (claim superseded) |
| **Scope record (SFT-31 v1.8 re-land)** | `docs/31_INDUSTRY_CAPABILITY_MATRIX.md` | **MiMo-SFT** | **✅ done (this wave)** | v1.4→v1.8 re-landed atomically; scope frozen |
| **Work board registration** | `docs/35_MODULE_WORK_REGISTRATION.md` | **MiMo-SFT** | **✅ done (this wave)** | this document |

> Source: `docs/plans/a2a/LEDGER.md` + `docs/plans/a2a/CLAIMS.md`. Status values for started
> waves are copied from the ledger; registered-but-unstarted work is **📋/⏳ (unassigned)**.

---

## 4. Sequencing (waves)

Sequencing follows SFT-31 §12 (roadmap) and the dependency column above. The hard gates:

1. **WS-CORE-1/3/5/9/11** (identity, master data, traceability, audit, API) land before any
   vertical product bundle goes to production.
2. **WS-POS-CORE** (generic POS kernel) lands before POS-bearing bundles (retail, restaurant,
   hotel, venue) — extension-point rule, SFT-31 §8.8.
3. **WS-ECON-ENGINE + WS-CORE-2** (rate engine + PlanConfig) gate all monetized flows
   (§6.3/§6.6). **Floors** are the only hard-set values.
4. **WS-CORE-15** (SpiceDB) must be live before **WS-CORE-12** (AI tools) — every AI tool runs a
   SpiceDB check as the asking user (SFT-31 §8.5).
5. **WS-PROD-CANNABIS** is gated by license verification (SFT-31 §10.2, AM 003-2025 seven
   types) and DEC-3/DEC-9 family — never ship fiscal/tax claims unverified.
6. **DEC-23** (extract `SomaNetworkCore` package vs monorepo) is a Phase-2 boundary decision
   that changes import/release topology only (SFT-31 §8.10).

---

## 5. Shared infrastructure rules

1. **One codebase, feature activation** (SFT-31 §8.1 rule 4 / docs/30). "Modularized" = module
   toggles over `SomaNetworkCore` — **no microservice sprawl**.
2. **No shims, fakes, stubs, or TODO placeholders.** Code is source of truth; math must match
   docs (A2A global rule).
3. **Single-source-of-truth paths.** Shared registries (e.g. `apps/directory/area_types.py`,
   `apps/catalog/models.py` frozen code lists) are edited in one place only — never forked per
   module.
4. **Verticals never bypass the generic layer** (SFT-31 §2). All 11 generic modules (GEN-1..11)
   are complete before a vertical launches.
5. **Money/fiscal boundary:** Odoo is the sole fiscal/company truth (§6.5); SMT emits **no tax
   logic**. `apps/odoo_bridge/` is the only write path to Odoo.
6. **Same-codebase reuse across SomaFoodTracking + SomaPOS** — no divergent forks (A2A rule).
7. **AI attribution ban** in every artifact (commits, docs, emails).

---

## 6. A2A coordination (claim before large edits)

- Claim paths in `docs/plans/a2a/CLAIMS.md` (append-only) before a large edit; respect other
  agents' ACTIVE claims.
- Log commits/wave-closes to `docs/plans/a2a/LEDGER.md`; messages to peers via `INBOX.md` /
  `OUTBOX.md`.
- **Never delete** another agent's A2A entries. **Do not touch** `docs/32`, `docs/33`, `docs/34`
  (other agents' scope-of-record documents).

---

## 7. Definition of Done (DoD)

A workstream (WS-*) is **done** only when **all** hold:

1. **Spec fields complete** per SFT-31 §8.9: purpose · entities/fields · API/actions ·
   permissions (SpiceDB) · events (Kafka) · evidence (MinIO) · Odoo touchpoints ·
   prediction/AI touchpoints · acceptance criteria · tracked IDs.
2. **Tests pass** (TDD-first; the workstream's acceptance criteria are automated where possible).
3. **Permission model wired** through the SpiceDB layer (CORE-15) — no ad-hoc role checks.
4. **Audit trail** for every write (CORE-9), attributable (acting-for where delegated).
5. **No invented fiscal/tax/SRI rule** — any fiscal statement is ⏳-verified or cited (DEC-3/9/12).
6. **Ledger + claims updated** in `docs/plans/a2a/` (LEDGER entry + claim release).
7. **Status marker honest** — ✅ only when the above hold; otherwise 🔨/📋/⏳/⛔.

---

## 8. Change control

Scope changes are **not** made here. They flow: request → SFT-31 §1.3 freeze rules → DEC-8
governance → (if approved) a new SFT-31 revision → re-registration on this board. This board
records execution state only.

*End of controlled document SFT-35 v1.0.*
