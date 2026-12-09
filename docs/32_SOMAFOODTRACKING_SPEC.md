# SPDX-License-Identifier: Apache-2.0
# 32 — SomaFoodTracking: Build-Ready Product Specification (Agriculture Module on SomaNetworkCore)

**Document ID:** SFT-32 · **Version:** 1.1 · **Date:** 2026-12-08
**Author:** SomaFoodTracking project team · **Owner:** Platform Owner
**Status:** Approved-for-build · **Review cycle:** every 6 months (next review 2027-06-08), or on any
change to a screen contract, feature toggle, or the SomaNetworkCore kernel boundary
**Normative:** ISO 9001:2015 §7.5 (documented information) · ISO/IEC/IEEE 29148:2018 (SRS) ·
ISO 22000:2018 §8.5/§8.9 · ISO 22005:2007 (traceability) · ISO 27001:2022 Annex A (evidence
integrity) · FSMA 204 / 21 CFR 1 Subpart S (CTE/KDE sets, applied voluntarily where out of FTL scope)
**Related:** `docs/30_ARCHITECTURE_AND_RESILIENCE.md` (locked stack & trust layers) ·
`docs/31_INDUSTRY_CAPABILITY_MATRIX.md` (verticals, Soma Market, multi-vertical tenants) ·
`docs/28_FEATURES_TO_IMPLEMENT.md` (D1–D10 decisions + feature register) ·
`docs/29_CROP_PROCESS_PACKS.md` (crop packs) · `docs/integration/ODOO_FINANCE_POS_CONTRACT.md`
(SOMA-INT-ODOO-001) · `docs/33_SOMAPOS_SPEC.md` (the farm-gate POS product spec) ·
ADR-SFT-003 · ADR-SFT-006 · ADR-SFT-007

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 1.0 | 2026-12-08 | SomaFoodTracking project team | Initial issue — module-on-core architecture (SomaNetworkCore kernel, per-tenant feature toggles); screen-by-screen specification for the full farm console; feature-toggle matrix; entity/data-model summary; event (Kafka) / evidence (MinIO) / prediction (PRED) contracts; cross-cutting behavior contracts (no-dead-end detours, soft-delete + audit, tenant isolation, honest degradation) |
| 1.1 | 2026-12-08 | SomaFoodTracking project team | Re-issued at full build-ready depth: every screen contract expanded to field/action/state/**event**/audit/Odoo-touchpoint/AI-touchpoint level; explicit CTE event-type names per write; §8 Acceptance Criteria **AC-1…AC-25** added (the QA gate); Kafka/MinIO/PRED sections deepened; references to `docs/33_SOMAPOS_SPEC.md` retained |

---

**Scope:** this controlled document is the **build-ready product specification** of
**SomaFoodTracking** — the agriculture module that runs ON the **SomaNetworkCore** generic
kernel. It specifies, screen by screen and field by field, what the product is, who uses it,
what it writes (including exact CTE event types), and how it touches Odoo (finance/tax truth),
Voyant (sensor-data truth) and the Yachaq AI assistant. Where the code exists today, the spec
names the real code path (✅/🔨); where the product is defined but not yet built, the spec defines
it precisely (⏳/📋); external blockers are ⛔. **No screen in this document is invented** — every
screen marked ✅ or 🔨 maps to a route, template, form and model in this repository. §8 is the
acceptance checklist (AC-1…AC-25) that QA runs against every build.

**Status legend:** ✅ done & tested · 🔨 building (active) · ⏳ planned (later, specified here) ·
📋 spec-only (defined here / in research, not scheduled) · ⛔ blocked (external dependency).
**Honesty rule:** anything not built, deployed or confirmed is **not** ✅. No aspirational markers.
**Fiscal rule:** Ecuadorian tax facts are owned by Odoo (D1/D10); this document asserts no tax
rate, base or regime — it asserts *system behavior* only.

**Audience:** product builders (agents and engineers implementing these screens), UX reviewers,
SYS ADMIN designers, auditors, QA (each screen's field table + §8 AC rows are the acceptance
checklist).

**Screen ID convention:** `SCR-SFT-nn` identifies a screen contract in §3. Feature IDs
(`POS-…`, `CAN-F…`, `TEL-…`, `MT-…`, `FR-SFT-…`) point at their owning registers
(docs/28, docs/31, docs/24, docs/30). Acceptance criteria are `AC-n` (§8).

---

## 1. Product overview

### 1.1 What SomaFoodTracking is

SomaFoodTracking is the **agriculture module of the Soma Network**: a multi-tenant,
farm-to-fork management and traceability product for Ecuadorian agriculture (Phase 1 vertical of
`docs/31` §4.1), built on the generic **SomaNetworkCore** kernel and wired to three external
truths:

| Truth | Owner | Rule (locked) |
|---|---|---|
| **Finance, tax & company truth** | **Odoo 18 (`l10n_ec_*`)** | RUC identity, SRI documents (factura 01, guía 06, retención 07, notas 04/05, liquidación 03), clave de acceso, inventory of record, costing. SomaFood **never** computes taxes or builds SRI XML (D1/D10, A6 of SFT-24). |
| **Sensor-data truth** | **Voyant** | ALL sensor data is ingested and saved in Voyant (repository + all calculations: aggregation, windows, derived metrics). SomaFood keeps only the sensor registry, the shared `metric_key` catalog and thresholds/alerts (SFT-30 §5). |
| **Tamper-evidence truth** | **FoodTraze / Hyperledger Fabric + MinIO + hash chain** | CTE events are hash-chained (per-tenant chain), periodically anchored by Merkle roots on Fabric; evidence files are WORM objects in MinIO. "Verify chain" reports exactly what is proven, never more. |

SomaFood owns **master data + the full traceability process + the farm/POS UX**: land registry,
crop seasons driven by process packs, field operations, sensors registry, inputs, harvest →
production lots, genealogy, recall, compliance records, and (as a toggleable **POS feature**) the
farm-gate POS that *drives* Odoo for the legal fiscal document (ADR-SFT-007,
`docs/33_SOMAPOS_SPEC.md`).

### 1.2 Architecture — module ↔ core ↔ external truths

```mermaid
flowchart TB
    subgraph USERS["Users & surfaces"]
        WEB["Farm console (Django templates)"]
        MOB["TypeScript field client (soma-ts PWA)"]
        POSUI["SomaPos farm-gate POS UI (POS feature)"]
        PUB["Public QR journey /t/<lot>"]
        AIU["Yachaq AI assistant (chat / ask)"]
    end

    subgraph MODULE["SomaFoodTracking — agriculture module (this repo)"]
        FARM["Farm domain: farms · land & map · people · resources · sensors · inputs · crops · packs"]
        POSM["POS domain engine (apps/pos): FIFO lots · sales · payments"]
        TRC["Traceability kernel seam: CTE events · lots · genealogy · recall"]
        CANN["Cannabis overlay (licenses · THC · destruction) — gated"]
        COMP["Compliance: FSMA plan · FDA export"]
    end

    subgraph CORE["SomaNetworkCore — generic kernel (shared, never forked)"]
        ID["Identity & RBAC (SpiceDB) + tenant/RUC scoping"]
        MEM["Membership & billing + dynamic economic engine"]
        MDM["Master data · evidence · audit · notifications · reporting"]
        EVT["Event backbone: transactional outbox → Kafka · hash chain · Fabric anchors"]
        MKT["Market engine (Soma Market)"]
        AIA["AI agent API (permission-bound)"]
    end

    subgraph EXTERNAL["External systems of record"]
        ODOO["Odoo 18 l10n_ec_* — finance · inventory · SRI"]
        VOY["Voyant — ALL sensor data + calculations + predictions (PRED)"]
        FAB["FoodTraze / Fabric — Merkle anchors"]
        MIN["MinIO — WORM evidence"]
    end

    WEB --> MODULE
    MOB --> MODULE
    POSUI --> POSM
    PUB --> TRC
    AIU --> AIA
    MODULE --> CORE
    TRC --> EVT
    EVT --> FAB
    MDM --> MIN
    POSM -->|"Surface A: create/post invoice · register_harvest_lot · record_lab_analysis"| ODOO
    FARM -->|"RUC lookup · ensure_partner (erp_ref anchor)"| ODOO
    ODOO -->|"Surface B: pos.order / account.move / stock.picking → CTE"| TRC
    FARM -->|"registry sync POST /v1/sensors · device tokens vdt_…"| VOY
    VOY -->|"voyant.sensor.aggregates · PRED rows (read-only)"| FARM
```

**ASCII fallback (same architecture):**

```
 USERS & SURFACES                SOMAFOODTRACKING MODULE          SOMANETWORKCORE KERNEL         EXTERNAL TRUTHS
┌───────────────────┐           ┌──────────────────────────┐    ┌────────────────────────┐   ┌──────────────────────┐
│ Farm console      │──────────▶│ Farm domain              │───▶│ Identity/RBAC (SpiceDB)│   │ Odoo 18 l10n_ec_*    │
│ TS PWA field app  │           │  farms·land·people·sensors│    │ Membership/billing +   │   │  finance · inventory │
│ SomaPos POS UI    │──────────▶│  inputs·crops·packs      │    │  economic engine       │   │  SRI 01/06/07 ·      │
│ Public QR journey │──────────▶│ Traceability seam        │───▶│ Master data · evidence │   │  clave de acceso     │
│ Yachaq AI chat    │──────────▶│  CTE·lots·genealogy      │    │  audit · notifications │   │                      │
└───────────────────┘           │ POS domain engine (FIFO) │    │ Event backbone: outbox │   │ Voyant               │
                                │ Cannabis overlay (gated) │    │  → Kafka → hash chain  │   │  ALL sensor data +   │
                                │ Compliance / FDA export  │    │  → Fabric anchors      │   │  calculations + PRED │
                                └───────────┬──────────────┘    │ Market engine · AI API │   │                      │
                                            │                    └────────────────────────┘   │ FoodTraze/Fabric     │
              Surface A (SomaFood → Odoo): invoice/post · harvest lot · lab · trace ─────────▶│  Merkle anchors      │
              Surface B (Odoo → SomaFood): pos.order/account.move/stock.picking → CTE ◀───────│ MinIO WORM evidence  │
              Voyant seam: POST /v1/sensors (write) · voyant.sensor.aggregates + PRED (read) ─▶└──────────────────────┘
```

### 1.3 Feature flags (per tenant)

A tenant (one company = one RUC) activates a **primary vertical + 0..N secondaries**
(SFT-31 §1.6) and the tenant-creation wizard derives the **module set** (union). On top of the
vertical module set, five **features** can be toggled per tenant; each feature lights up specific
screens/sections (§4). Toggles are **audited settings changes**, never re-provisioning.

| Feature flag | Product meaning | Default for `agriculture` tenant | Screens/sections it governs (§3/§4) | Status |
|---|---|---|---|---|
| `feature.pos` | **POS feature** — farm-gate POS module (product SomaPos, `docs/33`) | ON for farm-gate sellers | SCR-SFT-16 toggle block; nav entry to SomaPos; harvest→lot→sale seam | engine ✅ · UI ⏳ |
| `feature.logistics` | **Logistics feature** — dispatch, guía 06 hand-off, POD, delivery routes (future SomaLogistics) | OFF | Shipment sections on crop detail/lots; market dispatch rows | 📋 |
| `feature.labs` | **Labs feature** — LIMS: sampling, chain-of-custody, analyte rows, COA evidence, release gates | OFF (spec-ready) | SCR-SFT-12 quality/labs section; lot release state | 📋 (CAN-F5) |
| `feature.cannabis` | **Cannabis vertical overlay** — license gates (AM 003-2025 Lic. 1–7), THC thresholds, seed-to-sale | OFF | SCR-SFT-15 + cannabis overlay card on SCR-SFT-12 | 📋 (CAN-F1…F13) |
| `feature.market` | **Market listing** — list produce on Soma Market (SFT-31 §5) | OFF | Listing actions on lots/harvests; market status cards | ⏳ (MT-1…MT-9) |

**Toggle semantics (normative):**
1. A toggle is evaluated at the **command layer** for writes (like license gates: API, console,
   mobile and AI-assistant actions are all covered) and at the **UI layer** for display
   (hidden, never shown-disabled).
2. Turning a feature **off** never deletes data or history; it hides entry points and blocks new
   writes. Turning it **on** is immediate and audited.
3. `feature.cannabis` implies license gating: no cannabis event may be written without a valid
   matching license (SCR-SFT-15); every gated event carries the license reference in the chain.
4. Toggles live in tenant settings (SCR-SFT-16) and are provisioned by the Phase 2 tenant wizard
   (SFT-31 §1.6 "wizard order"). Today the toggle *store* is ⏳ (feature work in `docs/28`
   SEC-3/SEC-4 family); screens in this spec already branch on them in their "feature" rows.

---

## 2. Platform composition: SomaNetworkCore kernel + module

### 2.1 SomaNetworkCore kernel services (generic, vertical-blind)

The kernel is product-positioned as the shared platform layer; the table maps each kernel
service to its implementation in this codebase today (the kernel is **specified** as a product
boundary — the repo implements it as the shared Django apps every module reuses).

| Kernel service | Responsibility | Implementation today | Status |
|---|---|---|---|
| Identity / RBAC / tenant scoping | Users, sessions/OIDC, roles, RUC-boundary enforcement | `apps/identity`, `apps/core` (`Tenant`), SpiceDB integration ⏳ (roles enforced app-side today) | ✅ app-side / ⏳ SpiceDB |
| Membership & billing + dynamic economic engine | Tenant membership, tariffs, commission/fee configuration | `Tenant`, `FarmMembership`; billing ⏳ (SFT-31 §5 fees, DEC-16) | 🔨 / ⏳ |
| Master data registry | Organizations, people, sites/facilities, resources, sensors, products, materials — CRUD + soft-delete + audit | `apps/directory`, `apps/catalog`, `apps/sensors` | ✅ |
| Evidence store | Immutable documents (COAs, RIDE/factura PDFs, certificates, photos), hash-bound to events | MinIO (SFT-30 §3.1.3); binding 🔨 | ⏳ deployment / 🔨 binding |
| Traceability kernel | Hash-chained CTE events, lots, genealogy (`LotRelation`), QR/journey, redaction | `apps/traceability` (`domain/hashing.py`, `record_event`), `apps/portal` journey | ✅ |
| Anchoring (Fabric/FoodTraze) | Periodic Merkle-root anchors of event batches | `apps/trust`; local FoodTraze network exists | ⏳ (production topology) |
| Event backbone | Transactional outbox → Kafka (tenant/RUC partitioned) → idempotent consumers | Outbox (`apps/core.models.OutboxEntry`) ✅; Kafka prod topology ⏳ (dev persists directly) | 🔨 / ⏳ |
| Market engine | Soma Market listings, matching, inter-tenant orders, trust | spec (SFT-31 §5) | ⏳ (MT-1…MT-9) |
| AI agent API | Permission-bound read + act, audited (Yachaq / Agent Zero) | `apps/ai` (AssistCapture, LotStory, RecallRisk, Ask) | 🔨 |
| Audit log | Who/what/when/before/after/reason on every mutation, tenant-scoped | `apps/core.models.AuditLog` | ✅ |
| Notifications | Email/in-app templates, trigger catalog | spec (SFT-31 §2) | ⏳ |
| Reporting / exports | FDA sortable spreadsheet (21 CFR 1.1455), journey/story, GS1 layer | `apps/compliance`, `apps/gs1` | ✅ / 🔨 |
| Settings & module toggles | Tenant-scoped, audited feature toggles | SCR-SFT-16 | ⏳ |

### 2.2 What the agriculture module adds on top

| Module capability | Where | Status |
|---|---|---|
| Farms registry (multi-farm, RUC anchor, Odoo `ensure_partner`) | `apps/farm/views.py::farms_registry`, `apps/directory/sri.py`, `apps/odoo_bridge/partners.py` | ✅ |
| Land & map registry: sectors, parcels, typed colour areas, geometry editor (Leaflet + OSM + Nominatim), geodesic hectares | `apps/farm/views.py::land_registry` + `_geo_action`, `apps/directory/area_types.py` | ✅ |
| People registry + role catalog | `apps/farm/views.py::people_registry` | ✅ |
| Resources registry (machinery, irrigation, vehicles, storage, tools) | `apps/farm/views.py::resources_registry` | ✅ |
| Sensors registry + device-token capture + Voyant sync | `apps/sensors/` (`services.register_sensor`, `voyant.py`, `sync.py`) | ✅ registry/sync · ⏳ thresholds engine (TEL-4) |
| Inputs: global JADAM/permaculture/organic/mineral material catalog + per-farm stock | `apps/catalog.models.InputMaterial`, `apps/directory.models.InputStock` | ✅ |
| Crops: multi-crop seasons per farm, lifecycle personalization (`CropProfile`) | `apps/farm/` (`Crop`, `ui.profile_for`) | ✅ |
| Crop process packs (banana 16 / coffee 21 / cacao 17 + `generic_pack`) → stage schedules & stage records writing real CTEs | `apps/agri/` (`crop_packs.py`, `services.instantiate_pack/record_stage`) | ✅ engine · 🔨 console screens |
| Harvest → production lot → FIFO inventory (POS feature) | `apps/traceability.models.Lot`, `apps/pos/fifo.py` | ✅ |
| Recall / genealogy blast radius | `apps/recall/services.py::blast_radius` | ✅ engine · 🔨 console |
| Compliance: FSMA-204 Traceability Plan + FDA spreadsheet export | `apps/compliance/` | ✅ |
| Cannabis overlay: license gates, THC thresholds, destruction manifests | spec + research (`docs/plans/2026-12-08-cannabis-*`) | 📋 (CAN-F1…F13) |

### 2.3 Access model (roles)

Membership of a **farm** (`FarmMembership.role`) gates everything in the console. Platform
admins (`SomaUser.is_superuser`) act as owner on every active farm.

| Role | `can_manage` | `can_log` | May do (summary) |
|---|---|---|---|
| `owner` | ✅ | ✅ | Everything: manage farms (incl. RUC/Odoo anchor), members, all master data, crops, stages, settings |
| `manager` | ✅ | ✅ | Same as owner except member administration and tenant-level settings |
| `worker` | ❌ | ✅ | Read registries; log activities and stage records on crops |
| `viewer` | ❌ | ❌ | Read-only |
| platform-admin (`is_superuser`) | ✅ (owner bypass) | ✅ | All farms of the tenant platform-wide; farms-registry maintenance |

**Cross-vertical note (SFT-31 §1.6/DEC-21):** when the tenant activates secondary verticals, the
permission model becomes **(vertical scope × role × module)**; this spec's screens remain gated by
`can_manage`/`can_log` within the agriculture scope. 🔨 (role-scoping extension with the wizard).

### 2.4 Global UI shell (every console screen)

Shared chrome: `apps/farm/templates/farm/base_app.html` + `apps/portal/console.py::render_console`.

| Shell element | Behavior |
|---|---|
| Top nav | Overview · Farms · Land & Map · People · Resources · Sensors · Crops · Inputs (plus feature-gated entries: SomaPos ⏳, Market ⏳, Cannabis ⏳, Compliance) |
| Farm switcher | Every registry screen carries `?org=<org_id>`; `_scope_org` picks the tenant's **default farm** (`Tenant.default_organization`) when absent (FR-SFT-116) |
| Theme toggle | Light/dark, Soma brand tokens (`#FF4D00` brand, `#050505` ink; Geist/Inter/JetBrains Mono — D8) |
| Detour banner | "Done — back on your form…" when a create/edit round-trip returns (§7.1) |
| Session auth | Console session (`farm_user_id`), session-key cycle on login (F-10), login rate limiting (SFT-09 §5) |
| Accessibility | Every interactive control has an associated `<label>`; enforced by `tests/test_labels.py` — keep it green |

---

## 3. Screen-by-screen specification

Each screen lists: **Purpose** · **Route & files** · **Roles** · **Layout (sections/cards)** ·
**Fields** (validation) · **Actions** · **States** · **Data written** · **Events written (CTE)**
· **Audit entries** · **Odoo touchpoints** · **Yachaq AI touchpoints**. Field/action tables are
the acceptance checklist; §8 gives the cross-screen acceptance criteria (AC-1…AC-25).

---

### SCR-SFT-01 · Login

**Route & files:** `GET|POST /farm/login` (`farm_login`) · `farm/login.html` · `LoginForm`.
**Status:** ✅.

**Purpose:** authenticate a console user (session auth; OIDC lands at Phase 2) with brute-force
protection.

**Roles:** anonymous (all users pass through).

**Layout:** single card — username, password, submit, inline error area.

**Fields:**

| Field | Type | Required | Validation |
|---|---|---|---|
| Username | text (≤150) | yes | must match an active `SomaUser` |
| Password | password | yes | verified with Django `check_password` against stored hash |

**Actions:**

| Action | Who | Behavior |
|---|---|---|
| Sign in | anonymous | On success: `request.session.cycle_key()` (anti session-fixation), `session.farm_user_id = user.id`, redirect to SCR-SFT-03. On failure: `record_failed_login(username, ip)` and generic error "Invalid username or password." |
| Blocked submit | anonymous | If `login_blocked(username, ip)` → HTTP 429 with "Too many failed login attempts. Try again in a few minutes."; successful login clears the window |
| Already signed in | user | `GET` redirects straight to SCR-SFT-03 |
| Sign out | user | `/farm/logout` pops `farm_user_id`, redirect to login |

**States:** error banner (bad credentials) · 429 lockout · redirect-if-authenticated.
**Data written:** session only. **Events written (CTE):** none.
**Audit:** none (login attempts tracked in the rate-limit store).
**Odoo:** none. **AI:** none.

---

### SCR-SFT-02 · Farms registry (SYS-ADMIN / owner)

**Route & files:** `GET|POST /farm/farms` (`farms_registry`) · `farm/farms.html` · `FarmForm` ·
`apps/directory/sri.py::lookup_taxpayer` · `apps/odoo_bridge/partners.py::ensure_partner`.
**Status:** ✅ (FR-SFT-114/115/116).

**Purpose:** create/edit/soft-delete farms (organizations), assign a RUC from the **live SRI
lookup**, anchor the farm to Odoo (`res.partner`), and set the tenant's default console farm.

**Roles:** any member sees the farms they belong to; mutations require `can_manage`
(platform-admin bypasses as owner of every farm).

**Layout:**

1. Farm cards list — name, kind, role badge, default-farm marker, RUC/SRI status badge,
   **integration card** (Odoo reachable / honest error; `erp_ref` anchored or not).
2. Create-farm panel (form).
3. Edit panel (`?edit=<org_id>`) and delete panel (`?delete=<org_id>`) with reason field.
4. Notice/error banner area (`?notice=` / `?error=`).

**Fields (FarmForm + RUC block):**

| Field | Type | Required | Validation / source |
|---|---|---|---|
| Farm name | text (≤200) | yes | free text |
| Kind | select | yes | `Organization.KIND_CHOICES`: Farm/producer · Processor · Logistics/warehouse · Retailer · Exporter · Laboratory |
| Description | textarea (2 rows) | no | free text |
| RUC | text (13 digits) | no (create) / on demand | `lookup_taxpayer` (live SRI via Odoo XML-RPC `l10n_ec.sri.ruc.service`); stdnum-accurate mod-10/mod-11 checks in `apps/directory/sri.py`. On success stores `ruc`, `legal_name`, `taxpayer_type`, `sri_status`, `sri_checked_at`. **On failure nothing is stored** — fields stay empty |

**Actions:**

| Action | `action=` | Who | Behavior |
|---|---|---|---|
| RUC lookup (AJAX) | `ruc_lookup` | can_manage | `POST` JSON response: `{"status":"ok","taxpayer":…}` · 422 invalid RUC (`SriLookupError`) · 502 SRI unreachable (`SriUnavailable`) |
| Create farm | `farm_create` | any signed-in user | Creates `Organization` (tenant-scoped) + an `owner` `FarmMembership` for the creator; redirects to its edit panel |
| Edit farm | `farm_update` | can_manage | Updates name/kind/description |
| Delete farm | `farm_delete` | can_manage | **Soft delete** (`is_active=False`) + reason (≤200 chars) |
| Set default farm | `farm_set_default` | can_manage | `Tenant.default_organization = org` (FR-SFT-116) |
| Assign RUC | `farm_ruc` | can_manage | Live `lookup_taxpayer`; stores verified fields; on failure redirects with "SRI lookup unavailable — nothing stored: …" |
| Anchor to Odoo | `odoo_anchor` | can_manage | `ensure_partner(OdooClient(), org)` → idempotent `res.partner` anchor; stores `Organization.erp_ref`; success notice "Anchored to Odoo res.partner <id>"; failure "Odoo anchor failed — nothing stored: …". **Never re-anchors an existing `erp_ref`** |

**States:** empty (first farm → create panel is the primary action) · error banner (`?error=`) ·
notice banner (`?notice=`) · permission-denied ("manager role required", HTTP 403) · Odoo probe
failure shown honestly on the integration card without breaking the page.

**Data written:** `Organization` (create/update/soft-delete), `FarmMembership`,
`Tenant.default_organization`, `Organization.erp_ref`.
**Events written (CTE):** none (master data; change events ride `sft.events.master` ⏳).

**Audit entries:** `farm_create`, `farm_update`, `farm_delete` (+reason), `farm_set_default`,
`farm_ruc` (payload: ruc, sri_status), `odoo_anchor` (payload: erp_ref).

**Odoo touchpoints:** live SRI RUC lookup (read) · `ensure_partner` (write, RUC-scoped, idempotent
by VAT). **AI:** none direct (farm facts are readable via Ask).

---

### SCR-SFT-03 · Farm dashboard (Overview)

**Route & files:** `GET /farm/` (`dashboard`) · `farm/dashboard.html` + `apps/farm/ui.py`.
**Status:** ✅.

**Purpose:** the operator's morning view — what exists, what to do next, what happened.

**Roles:** any signed-in user (data scoped to their memberships).

**Layout:**

1. Greeting header ("Good morning/afternoon/evening, {user}").
2. Stat tiles: Active crops (across N farms) · Parcels · CTE events · Last-30-days activity.
3. **Next actions** card — suggested work derived from `CropProfile` lifecycle per crop
   (`ui.next_actions`), one action card per item.
4. **Crop distribution** chart (per crop type, `ui.crop_distribution`).
5. **Activity rhythm** chart — CTE events per week, last 8 weeks (`ui.activity_series`).
6. **Recent activity** card — 8 most recent CTE events (type, crop, date); empty state: "Nothing
   recorded yet — log an activity on a crop card."

**Fields:** none (read-only). **Actions:** navigation only (each next-action card links to the crop).

**States:** empty (no crops → stats at 0, honest empty copy in cards).
**Data written:** none. **Events written (CTE):** none. **Audit:** none. **Odoo:** none.
**AI:** none on-screen today; the Yachaq "Lot story"/"Ask" capabilities (§7.4) are the assistant
seam for dashboard questions (🔨).

---

### SCR-SFT-04 · Farm detail

**Route & files:** `GET /farm/farm/<org_id>` (`farm_detail`) · `farm/farm_detail.html`.
**Status:** ✅.

**Purpose:** one-farm summary: crops with activity counts, fields, members.

**Roles:** any member of the farm (404 otherwise — membership is the access boundary).

**Layout:** farm header (name, kind, RUC badge) · crops table (crop, lot ref, activity counts:
fertilized/irrigated/sprayed/harvested) · fields list · members list (user, role).

**Actions:** "New crop" → SCR-SFT-11 (managers only; 404 for non-managers). Navigation to
SCR-SFT-12 per crop.

**States:** empty lists with honest copy. **Data written:** none. **Events written (CTE):** none.
**Audit:** none.
**Odoo:** shows `erp_ref`/RUC anchor state if present. **AI:** none.

---

### SCR-SFT-05 · Land & map registry

**Route & files:** `GET|POST /farm/land` (`land_registry`) · `farm/land.html` (887-line Leaflet
map) · `SectorForm`, `ParcelForm` · JSON endpoint `_geo_action` (same route, `Content-Type:
application/json`) · `apps/directory/area_types.py` (10 `AreaType`s).
**Status:** ✅ (CRUD + typed areas + geodesic area).

**Purpose:** register the farm's real-world structure — sectors (zones) and parcels/sections with
typed colour-coded areas on ONE real map (Leaflet + OpenStreetMap tiles + Nominatim search);
georeference by drawing/editing real boundaries. **Parcels appear on the map only with stored
coordinates — nothing is simulated.**

**Roles:** view = any member; create/edit/delete + geometry = `can_manage`.

**Layout:**

1. Map canvas (whole-farm outline + parcel polygons coloured by `area_type` + optional sensor
   pins) with legend (only types actually present), "Show sensors" toggle, area-type filter.
2. Geometry toolbar: search place (Nominatim) · draw parcel boundary · draw whole-farm boundary ·
   edit vertices · translate whole shape · clear shape.
3. Sector registry panel (create/edit/delete).
4. Parcel registry panel (create/edit/delete) incl. area-type picker.

**Fields — SectorForm:**

| Field | Type | Required | Validation |
|---|---|---|---|
| Sector name | text (≤200) | yes | free text |
| Code | text (≤64) | no | e.g. `N1` |
| Description | textarea | no | free text |

**Fields — ParcelForm (Facility):**

| Field | Type | Required | Validation |
|---|---|---|---|
| Parcel name | text (≤200) | yes | free text |
| Code | text (≤64) | no | free text (maps to Odoo `agro.plot.code` when anchored) |
| Area type | select | no (defaults `crop`) | `AREA_TYPE_CHOICES` (10 typed areas: crop · greenhouse · barn · livestock_pasture · input_production · processing_plant · post_harvest · storage · water · infrastructure); each type has a fixed map colour + legend icon |
| Sector | select | yes | active sectors of the farm |
| Area (hectares) | decimal(12,4) | no | optional; **computed from the drawn boundary** (geodesic) — never an invented number |
| Soil type | text (≤64) | no | free text |
| Water source | text (≤100) | no | free text |

**Actions:**

| Action | Payload | Who | Behavior |
|---|---|---|---|
| Create/update/delete sector | `sector_create` / `sector_update` / `sector_delete` | can_manage | delete = soft delete + reason + audit; update returns through detour when mid-form (§7.1) |
| Create/update/delete parcel | `parcel_create` / `parcel_update` / `parcel_delete` | can_manage | update keeps the stored `area_type` when the field is absent (non-destructive); area recalculated on geometry save |
| Save geometry | JSON `geo_save` | can_manage | Target = whole farm (`organization_id`) or parcel (`facility_id`); accepts GeoJSON `Polygon`/`MultiPolygon` boundary and/or `lat`/`lng`; stores `boundary`, **computes `area_hectares` geodesically**, centroid as coordinates when no explicit lat/lng |
| Clear geometry | JSON `geo_clear` | can_manage | Clears boundary/area/coordinates; **the record is kept** |
| Clear sensor pin | JSON `sensor_clear_pos` | can_manage | Clears a sensor's coordinates; sensor record kept |

**States:** empty farm (invite to draw the farm outline first) · error banner (form errors) ·
400 invalid GeoJSON ("boundary must be GeoJSON Polygon/MultiPolygon") · 404 unknown parcel ·
403 "manager role required" (JSON) · CSRF enforced on shape save (regression-tested).

**Data written:** `Sector`, `Facility` (incl. `area_type`, `boundary`, `area_hectares`,
`latitude`, `longitude`), `Organization.boundary/area_hectares/lat/lng` for the farm outline.
**Events written (CTE):** none directly (planting events reference `field_id` later; master-data
change events ride `sft.events.master` ⏳).

**Audit entries:** `sector_update`, `sector_delete` (+reason), `parcel_update`, `parcel_delete`
(+reason). Geometry saves are record edits; they update the row (the map save is the audit-grade
change — capture as `*_geo` audit payloads 🔨 for parity).

**Odoo touchpoints:** parcels map 1:1 to `l10n_ec.agro.plot` (`Facility.plot_refs` string codes,
centroid lat/lon exported) — write side via `apps/odoo_bridge` ⏳ (mapping confirmed; export
wiring 🔨).
**AI:** none on-screen.

---

### SCR-SFT-06 · People registry (+ role catalog)

**Route & files:** `GET|POST /farm/people` (`people_registry`) · `farm/people.html` ·
`PersonnelForm`, `RoleForm`.
**Status:** ✅.

**Purpose:** the farm's persona master (workers, technicians, supervisors) and the role catalog
that classifies them.

**Roles:** view = any member; mutations = `can_manage`.

**Layout:** people table (name, employee code, role, phone, email) · create panel · edit/delete
panels (`?edit=`, `?delete=`) · role catalog table + role create/edit/delete panel.

**Fields — PersonnelForm:**

| Field | Type | Required | Validation |
|---|---|---|---|
| Full name | text (≤200) | yes | free text |
| Employee code | text (≤64) | no | free text |
| Role | select | no | `PersonRole` catalog (global) |
| Phone | text (≤40) | no | free text |
| Email | email | no | valid email |

**Fields — RoleForm (`PersonRole`, global catalog):** Code (slug, unique) · Role name (≤100) ·
Description.

**Actions:** `person_create` (default POST) · `person_update` · `person_delete` (soft delete +
reason) · `role_create` · `role_update` · `role_delete` (hard delete; PROTECT-guarded — if
referenced by people the delete is refused with a clear message 🔨 parity with materials/metrics).
Detour targets: **role** combos across the app and **person** (responsible) on SCR-SFT-11/12.

**States:** empty registry · form errors ("Please fix the person form.") · 403/404 on
non-manager POSTs.

**Data written:** `Personnel`, `PersonRole`. **Events written (CTE):** none (responsible person
appears as actor on later events).
**Audit:** `person_create`, `person_update`, `person_delete` (+reason), `role_create`,
`role_update`, `role_delete`.
**Odoo:** none (HR/payroll seam per D3 is opt-in ⏳). **AI:** none.

---

### SCR-SFT-07 · Resources registry

**Route & files:** `GET|POST /farm/resources` (`resources_registry`) · `farm/resources.html` ·
`ResourceForm`.
**Status:** ✅.

**Purpose:** machinery, irrigation equipment, vehicles, storage, sensors and tools — where each
is based and its availability.

**Roles:** view = any member; mutations = `can_manage`.

**Layout:** resources table (name, code, category, status, based-at section, notes) · create ·
edit/delete panels.

**Fields — ResourceForm:**

| Field | Type | Required | Validation |
|---|---|---|---|
| Resource name | text (≤200) | yes | free text |
| Code | text (≤64) | no | free text |
| Category | select | no (default `other`) | Machinery · Irrigation · Vehicle · Storage · Sensor · Tool · Other |
| Status | select | no (default `available`) | Available · In use · Maintenance · Retired |
| Based at (section) | select | no | active `Facility` of the farm (**detour: add/edit area** §7.1) |
| Notes | textarea | no | free text |

**Actions:** create (default POST) · `resource_update` · `resource_delete` (soft delete + reason).

**States:** empty registry · form errors · 403/404 on non-manager POSTs.
**Data written:** `Resource`. **Events written (CTE):** none. **Audit:** `resource_update`,
`resource_delete` (+reason). **Odoo:** none. **AI:** none.

---

### SCR-SFT-08 · Sensors registry + thresholds (Voyant seam)

**Route & files:** `GET|POST /farm/sensors` (`sensors_registry`) · `farm/sensors.html` ·
`SensorForm`, `SensorEditForm`, `SensorTypeForm` · `GET /farm/sensors/<sensor_id>/readings`
(`sensor_readings_json`) · `apps/sensors/` (models, `services.register_sensor`, `voyant.py`,
`sync.py`).
**Status:** ✅ registry + one-time device token + live read modal + Voyant registry sync (TEL-1) ·
⏳ threshold engine (TEL-4) · ⏳ aggregates consumer (TEL-2) · ⛔ 4 metric codes (TEL-3).

**Purpose:** the **registry + thresholds** screen — place devices on sections, view live readings,
manage the shared metric catalog. Per SFT-30 §5 this screen must **never** grow a telemetry
store: raw sensor data lives in Voyant; here you see registry facts, latest values and
(thresholds, 🔨) alert configuration.

**Roles:** view + read modal = any member; register/edit/delete + metric catalog = `can_manage`.

**Layout:**

1. Sensor cards/table: name, device ID (`external_id`), metric (type name + unit), section,
   status, online dot, latest value per metric.
2. Register-sensor panel.
3. Edit panel (`?edit=`) — name/section/status only (device id + metric immutable).
4. Metric catalog panel (`SensorType`: code, name, metric_key, unit, description) with CRUD.
5. One-time **device token** banner after registration (shown once; hash-only in DB).
6. Read modal: recent readings per metric via `sensor_readings_json` (limit, metric filter).
7. **Thresholds panel (🔨 TEL-4):** per sensor/metric threshold rows (min/max/duration → alert);
   evaluated in SFT over Voyant windowed aggregates.

**Fields — SensorForm:**

| Field | Type | Required | Validation |
|---|---|---|---|
| Device ID (hardware EUI) | text (≤128) | yes | unique per tenant (`external_id`), e.g. `eui-0004a30b001c0530`; immutable after registration |
| Sensor name | text (≤160) | yes | free text |
| Metric it measures | select | yes | `SensorType.metric_key` of active types (label: "Name (unit)") |
| Section | select | no | active `Facility` (**detour: add/edit area**) |

**Fields — SensorEditForm:** name · section · status (`active`/`inactive`/… per
`Sensor.STATUS_CHOICES`). Device id and metric are **not editable** (hardware identity).

**Fields — SensorTypeForm (metric catalog):** Code (slug, unique) · Metric name · Metric key ·
Unit (e.g. `%`, `degC`, `mm`) · Description.

**Actions:**

| Action | `action=` | Behavior |
|---|---|---|
| Register sensor | (default) | `register_sensor(...)` → creates `Sensor`, issues device push token **once** (`vdt_…`-class token shown in-session, stored hash-only), registers the device in Voyant via `POST /v1/sensors` (idempotent, fail-closed) |
| Edit sensor | `sensor_update` | name/section/status only; audited |
| Delete sensor | `sensor_delete` | soft delete + reason; readings kept |
| Metric CRUD | `metric_create` / `metric_update` / `metric_delete` | PROTECT-guarded delete: "This metric is referenced by registered sensors and cannot be removed." |
| Rotate device token | (token action, TEL-1) | `POST /v1/sensors/{external_id}/rotate-token`; new token shown once; Vault custody ⏳ |
| Open readings | `GET …/readings` | JSON rows `{metric, value, ts, quality}` (limit 1–1000, default 50), org-scoped, 401 unauthenticated, 404 unknown sensor |

**States:** empty registry · token-shown-once banner · error banner ("Please fix the sensor
form.", `SensorError` messages e.g. duplicate external id) · 404/403 on protected edits · read
modal empty ("no readings yet — capture comes from the real device").

**Data written:** `SensorType`, `Sensor` (+ `auth_token_hash`, `voyant_synced_at`),
`SensorReading` (via device ingest API `/api/v1/sensors/.../readings` — the capture sink; syncing
to Voyant is watermark-based and idempotent).
**Events written (CTE):** none (telemetry is Voyant's; never a chain event).

**Audit:** `sensor_update`, `sensor_delete` (+reason), `metric_create`, `metric_update`,
`metric_delete`; token issuance/rotation 🔨 (add audit payloads).

**Odoo:** none (Voyant telemetry must **never** be written to `l10n_ec.agro.analysis` — that model
is for lab analysis only, SOMA-INT-ODOO-001 Q3).

**Voyant touchpoints:** `POST /v1/sensors` (registry write) · `POST /v1/sensors/{id}/rotate-token` ·
device ingest `POST /v1/sensors/{external_id}/readings` / batch / MQTT · read APIs
`GET /v1/sensors/{id}/readings{,/latest}` · consumed topic `voyant.sensor.aggregates` (TEL-2 ⏳) ·
metric-key mapping `soil_pH → soil_ph`; `rainfall`, `wind_speed`, `light_intensity`,
`leaf_wetness` are **not** in Voyant's shipped catalog (TEL-3 ⛔ provisioning by Voyant operators).

**AI:** none on-screen; sensor-window questions route through Ask (§7.4) over consumed aggregates 🔨.

---

### SCR-SFT-09 · Inputs (stock + material catalog)

**Route & files:** `GET|POST /farm/inputs` (`inputs_catalog`) · `farm/inputs.html` ·
`InputStockForm`, `InputMaterialForm` · `apps/catalog.models.InputMaterial`,
`apps/directory.models.InputStock`.
**Status:** ✅.

**Purpose:** the agronomy input catalog (JADAM · Permaculture · Organic · Mineral) grouped by
system with real usage counts, and the per-farm **input stock** rows (a catalog material held at a
site).

**Roles:** view = any member; stock + catalog mutations = `can_manage`.

**Layout:**

1. Material catalog grouped by system (JADAM / Permaculture / Organic / Mineral): code, name,
   role, materials/ingredients, application method, uom, source, logged-usage count per material
   (from `input_application` CTEs) + usage chart (`ui.input_usage_series`).
2. Input stock table (material, facility, quantity, uom) + create/edit/delete panels.
3. Material create/edit panel + delete (PROTECT-guarded).

**Fields — InputStockForm:**

| Field | Type | Required | Validation |
|---|---|---|---|
| Input material | select | yes | `InputMaterial` catalog (**detour: add/edit material**) |
| Stored at (section) | select | no | active `Facility` (**detour: add/edit area**) |
| Quantity | decimal(14,3) | yes | ≥ 0 |
| Unit | text (≤16) | yes | e.g. `kg`, `L` |

**Fields — InputMaterialForm (global catalog):** Code (slug) · Material name · System (JADAM /
Permaculture / Organic / Mineral) · Role (`microbial / nutrient / wetting / pest / soil / mulch /
disease`) · Materials/ingredients (real ingredients — never invented) · Application (method, not
invented rates) · Unit · Source.

**Actions:** `input_stock_create` · `input_stock_update` · `input_stock_delete` (soft delete +
reason) · `material_create` · `material_update` · `material_delete` (hard delete, PROTECT-guarded:
"This material is referenced by stock records and cannot be removed.").

**States:** empty stock · empty usage ("no applications logged yet") · form errors ·
PROTECT refusal message · 403/404 on non-manager POSTs.

**Data written:** `InputStock`, `InputMaterial`. **Events written (CTE):** none at stock level —
real consumption is the `input_application` CTE written from SCR-SFT-12.
**Audit:** `input_stock_update`, `input_stock_delete` (+reason), `material_create`,
`material_update`, `material_delete`.
**Odoo:** input purchases/cost flow (contract §6.5) — supplier RUC validation, factura 01 /
liquidación 03 / retención 07 via Odoo ⏳ (surface exists in `apps/odoo_bridge/finance.py`; the
purchase UX is ⏳). **AI:** none on-screen.

---

### SCR-SFT-10 · Crops list

**Route & files:** `GET|POST /farm/crops` (`crops_index`) · `farm/crops.html` · `CropEditForm`.
**Status:** ✅.

**Purpose:** every crop season as a card with lifecycle progress; quick edit/soft-delete for
managers.

**Roles:** view = any member; edit/delete = `can_manage` (403 "manager role required").

**Layout:** header "My crops" + "New crop" button (→ SCR-SFT-11 for the selected farm) ·
crop cards: crop type + variety, lot ref (mono), farm/section, planting date, lifecycle stage
chips derived from CTE evidence (`ui.stage_state`), profile colour + botanical family chip ·
inline edit panel (`?edit=`) · delete panel (`?delete=`) with reason.

**Fields — CropEditForm:** Section (planting area) · Crop type (≤64) · Variety (≤100, optional) ·
Planting date (required) · Expected harvest date (optional) · Quantity planted (decimal 12,2,
optional) · Unit (≤16, optional, default `kg`) · Area hectares (decimal 10,2, optional) ·
Responsible person (select of `Personnel`, optional). **Lot reference is immutable** — the
traceability identity (Lot key + planting CTE idempotency key); it is never editable nor
re-identifiable.

**Actions:** `crop_update` (audit `crop_update`) · `crop_delete` (soft delete + reason, audit
`crop_delete`) · detour combos on Section (**add/edit area**) and Responsible (**add/edit person**).

**States:** empty ("no crops yet — create the first crop season") · form errors ("Please fix the
crop form.") · pick_notice banner (detour return) · 403/404 guards.

**Data written:** `Crop` (update/soft-delete). **Events written (CTE):** none (the planting CTE
was written at registration; edits are master-data changes).
**Audit:** `crop_update`, `crop_delete` (+reason).
**Odoo:** crop seasons map to `l10n_ec.agro.cycle` (contract Q1/Option A) — write side 🔨.
**AI:** none on-screen.

---

### SCR-SFT-11 · Crop registration form (multi-crop, no dead ends)

**Route & files:** `GET|POST /farm/farm/<org_id>/crops/new` (`crop_create`) · `farm/crop_form.html` ·
`CropForm` · `apps/farm/services.py::create_crop`.
**Status:** ✅.

**Purpose:** register a new crop season on a parcel — the entry point of the whole
planting→harvest→lot→sale chain. **Multi-crop:** a farm registers any number of seasons of any
mix of crop types (banana + coffee + cacao + generic; each resolves its own process pack).

**Roles:** `can_manage` (404 otherwise).

**Layout:** "New crop" single form with master-data combos, each referencing a registry screen
through the detour round-trip (§7.1) so no field is ever a dead end.

**Fields (CropForm):**

| Field | Type | Required | Validation | No-dead-end combo |
|---|---|---|---|---|
| Section (planting area) | select | yes | active `Facility` **with a sector** (`sector__isnull=False`) of this farm | "➕ Add new area…" / "✏️ Edit selected…" → SCR-SFT-05 |
| Crop type | text (≤64) | yes | free text key (lowercased for profile/pack lookup; `cocoa` is an alias of `cacao`) | — (pack catalog is data, `apps/agri/crop_packs.py`) |
| Variety | text (≤100) | no | free text | — |
| Lot reference | text (≤64) | yes | becomes `Lot.lot_ref` + planting CTE idempotency key — **immutable from here on** | — |
| Planting date | date | yes | real date (date picker) | — |
| Expected harvest date | date | no | ≥ planting date (informative) | — |
| Quantity planted | decimal(12,2) | no | ≥ 0 | — |
| Unit | text (≤16) | no | default `kg` | — |
| Area (hectares) | decimal(10,2) | no | optional | — |
| Responsible person | select | no | active `Personnel` of this farm | "➕ Add new person…" / "✏️ Edit selected…" → SCR-SFT-06 |

**Actions:**

| Action | Behavior |
|---|---|
| Create crop and track season | `create_crop(...)` → creates `Crop`, creates/links the production `Lot` (lot_ref), writes the **planting CTE event** (hash-chained, idempotent per lot_ref) — then redirect to SCR-SFT-04 |
| Detour buttons | POST the whole in-progress form to `/farm/farm/<org>/detour` (mode `new_*`/`edit_*`); the form is stashed in the session and the user lands on the REAL registry screen; on return everything typed is preserved and the new record is pre-selected (banner: "Done — back on your form…") |
| Detour cancel | `/detour/back` returns to the waiting form with typed input preserved |

**States:** empty combos (no areas/people yet → detour buttons are the path) · `FarmPermissionError`
rendered as 403 with message · pick_notice banner.

**Data written:** `Crop`, `Lot`.
**Events written (CTE):** `planting` (KDEs: `farm_location`, `crop_type`, `crop_variety`,
`field_id`, `planting_date`; idempotent per lot_ref — a browser retry can never double-plant).
**Audit:** crop creation is evidenced by the planting CTE itself; `AuditLog` entry 🔨 recommended
for parity.
**Odoo:** `agro.cycle` creation 🔨 (contract Q1). **AI:** none on-screen.

---

### SCR-SFT-12 · Crop detail (stages · activities · inputs · harvest · quality/labs)

**Route & files:** `GET|POST /farm/crop/<crop_id>` (`crop_detail`) · `farm/crop_detail.html` ·
`ActivityForm` · `apps/farm/ui.py` (lifecycle personalization) · `apps/agri/services.py`
(stage records, to-build UI).
**Status:** ✅ (lifecycle + activities + counters + cannabis overlay card) · 🔨 stage-record
screens (engine exists) · ⏳ harvest/quality-labs panels.

**Purpose:** the season's working page: where the crop is in its lifecycle, what has been done,
what to do next, and the full CTE timeline.

**Roles:** view = any member of the farm (404 otherwise); log activities = `can_log`;
stage records = `can_log` (farm membership required).

**Layout:**

1. Header: crop type · variety · lot ref (mono) · section · status.
2. **Lifecycle** stepper — stage progress **derived from recorded CTE events** (never simulated):
   each stage `done`/`todo`; current = first stage without evidence after the last evidenced one.
3. **At {stage} / Suggested work** — next actions from the crop profile.
4. **Fitted inputs** — catalog inputs recommended for the current stage (`ui.inputs_for_stage`);
   honest empty copy at harvest ("Harvest stage — no inputs prescribed.").
5. **Cannabis seed-to-sale overlay** card (only when `CropProfile.category == "cannabis"`,
   `feature.cannabis` ON): compliance plant tag · chemotype (Type I/II/III) · THC/CBD lab result ·
   dry+cure stages past harvest · photoperiod 12/12 at flower. Records attach to the lot and flow
   into the compliance chain.
6. **Season counters**: Fertilized ×N · Irrigated ×N · Sprayed ×N · Harvests ×N · Total events.
7. **Log an activity** form (`can_log` only).
8. **Timeline** — every CTE event touching this crop's lot, oldest first (type, date, payload).

**Fields — ActivityForm:**

| Field | Type | Required | Validation |
|---|---|---|---|
| Activity | select | yes | Fertilize · Irrigate · Spray/pest control · Harvest |
| Date | date | yes | real date |
| Product name | text (≤200) | no | fertilizer/pesticide product |
| Quantity | text (≤32) | no | free (unit in value) |
| Method | text (≤64) | no | irrigation method (drip, sprinkler…) |
| Water source | text (≤100) | no | for irrigate |
| Water quantity | text (≤32) | no | for irrigate |
| Notes | textarea | no | free text |
| Submission id | hidden | set per render | **double-submit identity (F-20)**: one rendered form = one activity; a browser retry replays the SAME key and is reported visibly ("Already logged — … the duplicate submission was ignored.") |

**Actions:**

| Action | Behavior | Writes |
|---|---|---|
| Record activity | `log_activity(...)` → real CTE event per kind linked to the crop's lot; duplicate submission detected by `submission_id` | `Event`, `EventLot`; harvest also creates/updates the production `Lot` |
| View timeline | read-only CTE chain of the lot | — |
| **Record stage (🔨)** | stage-record screen over `apps/agri.services.record_stage`: status (pending/done/skipped), `occurred_on`, **observations = observed control-parameter values**; missing required KDEs are **rejected naming the missing keys — values are never fabricated** | `CropStageRecord` + CTE event per pack binding (see Events below) |
| **Instantiate pack (🔨)** | `instantiate_pack(crop, user)` → `CropStageSchedule` + ordered `CropStageRecord` rows from the pack (banana 16 / coffee 21 / cacao 17 / `generic_pack`); idempotent per (crop, pack, version) | `CropStageSchedule`, `CropStageRecord` |
| **Harvest panel (⏳)** | harvest record → quantity/quality → new production lot (TLC) → FIFO inventory + Odoo `register_harvest_lot` (contract §6.1: `stock.lot` upsert + done IN receipt) | `Lot`, CTE `harvest`, Odoo write |
| **Quality / labs panel (⏳ `feature.labs`)** | sampling plan → chain-of-custody → analyte rows (12-analyte contract) → COA PDF to WORM → pass/fail release gate on the lot (CAN-F5) | `quality_inspection` CTE + lab rows + COA evidence |

**States:** stage-less crop (no pack resolved: "no process pack for crop_type … declare stages
explicitly or use banana/coffee/cacao") · duplicate-submit notice · `FarmPermissionError`/`ValueError`
inline errors · timeline empty ("no events yet — log the first activity").

**Data written:** `Event`/`EventLot` (activities), `Lot` (harvest), `CropStageSchedule`/
`CropStageRecord` + CTE events (stage records), lab rows (⏳), COA evidence (⏳).
**Events written (CTE):** `input_application` (fertilize/spray) · `irrigation` (irrigate) ·
`harvest` (KDEs: `harvest_date`, `harvest_quantity`, `batch_id`, `harvest_location`) ·
`agronomic_activity` (generic stage work) · `cooling` (`cooling_date`, `cooling_location`,
`temperature_c`, `duration_hours`) · `packaging` (`packaging_date`, `packaging_type`,
`product_lot_number`, `quantity_packed`) · `processing` (`processing_method`, `processing_date`,
`input_batch`, `output_batch`) · `shipment_dispatch` / `product_receiving` (post-harvest stages) ·
`quality_inspection` (`inspection_date`, `quality_status`, `test_results`, `inspector_name`) —
exact mapping per pack binding (`docs/29`).

**Audit:** activity/stage records are themselves chain events; `AuditLog` rows for non-event
mutations 🔨 recommended.
**Odoo:** harvest → `register_harvest_lot` (§6.1) 🔨 · lab → `record_lab_analysis` (strict THC
`value < limit`) 🔨 · trace → `register_trace_event` (comprobante = clave de acceso) 🔨.
**AI:** **Lot story** (`POST /api/v1/ai/lot-story`) renders the parcel→fork narrative of this
crop's lot ✅ seam · **Recall risk** (`POST /api/v1/ai/recall-risk`) 🔨 · Ask (§7.4).

---

### SCR-SFT-13 · Compliance & traceability viewer (CTE chain + Verify chain)

**Route & files:** compliance plan: `GET|POST /compliance/plan/<org_id>` + FDA export
`/compliance/plan/<org_id>/fda-spreadsheet` (`apps/compliance/`) ✅ · lot journey:
`GET /api/v1/lots/<lot_ref>/journey` (`apps/traceability/api`) ✅ · public story
`GET /t/<lot_ref>` + `/t/<lot_ref>/story` (`apps/portal`) ✅ · QR `GET /qr/<lot_ref>` ✅ ·
GS1 Digital Link `GET /id/<dl_path>` (`apps/gs1`) ✅ · **console chain viewer + Verify chain
panel** 🔨 (services exist: `apps/traceability/domain/hashing.py`, `apps/trust`).
**Status:** ✅ data/API layer · 🔨 console viewer.

**Purpose:** read the tenant's hash-chained CTE record per lot/season and **prove** it:
(a) hash-chain integrity across the lot's events (each event commits to its predecessor),
(b) the on-chain anchor status (Merkle roots on FoodTraze/Fabric). The viewer must **never claim
proof it does not have**: if anchoring lags it shows "hash chain OK — anchor pending".

**Roles:** any member (journey/story public-facing via QR); plan edit = `can_manage`.

**Layout:**

1. **CTE chain view** per lot/season: ordered event cards (type, occurred_at, actor, KDE payload,
   evidence links, comprobante/clave de acceso where present), chain hash links visualized
   (prev-hash → hash).
2. **Verify chain panel:** per lot — chain integrity result (OK / broken at event N), anchor
   status (anchored at batch/root · **anchor pending**), verification timestamp.
3. **FSMA-204 Traceability Plan** form (21 CFR 1.1315): plan fields per `TraceabilityPlanForm`,
   attached food list / tracing lot codes / point of contact / phone / email / records reference.
4. **FDA sortable spreadsheet** download (verbatim official template columns, 21 CFR 1.1455).
5. Public journey/story + QR rendering (branding-aware, redacted per `domain/redaction.py`).

**Fields (TraceabilityPlanForm):** per `apps/compliance/forms.py` — traceability plan narrative
fields, food list, lot-code conventions, contact person, phone, email; managers edit, all members
view.

**Actions:** edit plan (`can_manage`) · download FDA spreadsheet (all members) · run Verify chain
(🔨 read-only service call) · open journey/story/QR per lot.

**States:** plan auto-created on first view (`get_or_create`) · chain empty ("GENESIS — no events
yet") · chain broken (exact event where the hash link fails) · anchor pending (honest label) ·
public story redaction (journey omits internal-only fields per redaction rules).

**Data written:** `TraceabilityPlan` (plan edits). Verify is read-only.
**Events written (CTE):** none (the viewer reads the chain).
**Audit:** plan edits audited 🔨 (add `AuditLog` payloads).
**Odoo:** `comprobante` on sale events = SRI **clave de acceso** (the seam) — displayed verbatim
when present. **AI:** **Lot story** powers the narrative; Ask answers chain questions (§7.4).

---

### SCR-SFT-14 · Recall & blast radius

**Route & files:** `apps/recall/` (`models.Recall`, `services.blast_radius`,
`services.propose_credit_note`) ✅ engine · console screen 🔨/⏳ (no route yet).
**Status:** ✅ engine · ⏳ console.

**Purpose:** when a lot is suspect, compute the **blast radius** across the genealogy
(upstream source lots ↔ downstream derived/sold lots), scope the recall set, notify
counterparties, and propose (never issue) fiscal corrective documents.

**Roles:** `can_manage` (recall is a safety action; execution is manager-level).

**Layout (to build):**

1. Recall composer: title, severity, reason, seed lot refs (multi-select from lots).
2. **Blast radius table** — upstream (parents) and downstream (children) with depth, cycle-safe
   breadth-first over `LotRelation` (max depth 32): lot_ref · direction · depth · quantity ·
   downstream sales (POS allocations, market orders).
3. Actions panel: open recall record · queue **credit-note proposal** (outbox
   `bridge.recall_proposal`) · export evidence set (COAs, PODs, invoices from WORM).
4. Cross-tenant blast radius (`feature.market`): seller + buyer records stitched by market
   transaction IDs (SFT-31 §5.5) — recall situations override visibility scoping (audited).

**Fields (Recall):** title · severity · reason · lots (M2M) · status lifecycle.

**Actions:** compute blast radius (read) · create recall · `propose_credit_note(recall)` →
`OutboxEntry(event_type="bridge.recall_proposal", payload{recall_id, title, severity, reason,
lots, action:"credit_note_proposal"})` — **Soma proposes; Odoo issues** (ADR-SFT-003).

**States:** no genealogy ("seed lots have no relations") · depth cap reached · market counterparty
notification queued (honest).
**Data written:** `Recall`, `OutboxEntry`.
**Events written (CTE):** recall status changes 🔨 (target: `reconciliation`-class events or a
dedicated recall event type — decision open in CAN-F3-style backlog; today the recall is
evidenced by `AuditLog` + outbox).
**Audit:** recall creation + every action 🔨.
**Odoo:** credit-note **proposal** only (RCV Art. 15 causes live in `apps/odoo_bridge/finance.py`).
**AI:** **Recall risk** capability (`POST /api/v1/ai/recall-risk`) summarizes risk for the lot 🔨.

---

### SCR-SFT-15 · Cannabis screens (licenses · THC certificates · destruction)

**Route & files:** license master exists (`apps/directory.models.License`: number, license_type,
jurisdiction, issued_on, expires_on, document_hash) ✅ model · screens + gates 📋
(`docs/plans/2026-12-08-cannabis-*` research: `hmp_*`/`can_*` chains, CAN-F1…F13).
**Status:** 📋 (research complete; build list frozen) · overlay card on SCR-SFT-12 ✅ display-only.

**Purpose:** the cannabis vertical overlay under `feature.cannabis`: license registry that
**gates capabilities at the command layer**, THC/CBD certificates (lab COAs), and
destruction/waste manifests — Ecuador anchor AM 003-2025 (seven license types).

**Roles:** `can_manage` for license/manifest operations; gates apply to ALL write paths
(console, API, mobile, AI assistant).

**Layout (to build, CAN-F1…):**

1. **License registry** (CAN-F1): per farm — license number, type (Lic. 1–7 catalog below),
   jurisdiction, issued/expires, evidence document (WORM) + `document_hash`, validity badge.
2. **License gate status**: which capabilities are unlocked/blocked right now (per event class).
3. **THC certificates** (CAN-F5): analyte rows (THC/CBD panels), lab/accreditation, COA ref,
   `value` vs `limit` (**strict: conforms iff `value < limit`** — hemp < 1 % THC dry weight
   primary-source confirmed; ARCSA product ceilings < 0.3 % THC for foods), COA PDF evidence.
4. **Destruction / waste manifest** (CAN-F3): waste type, reason code, method, weight,
   witnessed two-step confirmation, photo/video evidence.

**License catalog (AM 003-2025 — verified, SFT-31 §8.2):**

| License | Unlocks (capability gate) | Blocked without it |
|---|---|---|
| Lic. 1 — Import/commercialization of propagation material | propagation-material import & sale events | those events |
| Lic. 2 — Sowing/production of propagation material (min. 5,000 m²) | nursery/propagation cycles (`hmp_*`/`can_*` propagation stages), seed lots | sowing-for-seed events |
| Lic. 3 — Cultivation non-psychoactive (greenhouse ≥1,000 m² / open sky ≥1 ha) | cultivation stages on registered area | planting/cultivation events |
| Lic. 4 — Industrial hemp cultivation (min. 5 ha) | `hmp_*` cultivation (fiber/grain/CBD) | industrial-hemp cultivation events |
| Lic. 5 — Processing/derivatives (form FOR06) | extraction/drying/transformation (`can_*` post-harvest) | processing events |
| Lic. 6 — Breeding, germplasm banks, research | breeding/germplasm/research records | those events |
| Lic. 7 — Acquisition of derivatives/biomass/flower for commercialization/export | acquisition-for-resale, commercialization & export sales | those events |

**Gates (normative):** enforced at the **command/domain layer** — event write rejected with an
explicit "license required (Lic. N)" reason (UI hiding is a courtesy, never the control); every
gated event carries the **license reference** in the chain; license changes are audited, effective
for new events, never retro-deleting history; THC thresholds are **configurable parameters**, never
hard-coded; minimum-area conditions (Lic. 2/3/4) are checked against registered plot area (GIS).

**⛔ Honest gap — CAN-F3 destruction CTE:** the platform CTE catalog has **no `destruction` event
type yet** (`apps/traceability/domain/catalog.py`). Until it is added (backlog CAN-F3, with
`DestructionManifest`), destruction/waste falls back to `reconciliation` events + evidence
attachments (witness records). The destruction screen must not be built as if the CTE exists.

**⛔ Honest gap — transport:** AM 003-2025 has **no transport license**; transport of cannabis
material falls under other regulation (⏳ legal verification). Dispatch events are gated by the
sender's/receiver's Lic. 3/4/5/7 as applicable.

**Data written (target):** `License` ✅ model · lab/COA rows (CAN-F5 ⏳) · `DestructionManifest`
(CAN-F3 ⏳) · gated CTE events with license refs.
**Events written (CTE):** gated cultivation/processing/acquisition events carry `license_ref`
KDE; destruction today = `reconciliation` + witness evidence (CAN-F3 gap above).
**Odoo:** `record_lab_analysis` (frozen 12-analyte contract; strict THC boundary) 🔨.
**AI:** Ask answers compliance questions with citations; never invents thresholds (§7.4).

---

### SCR-SFT-16 · Settings

**Route & files:** settings console 🔨/⏳ (extends SEC-3/SEC-4 family, `docs/28`); tenant model
`apps/core.models.Tenant` (incl. `default_organization`).
**Status:** ⏳ (spec here = build target).

**Purpose:** tenant-scoped, audited configuration: jurisdiction, feature toggles, default farm,
finance/identity integrations, HR/accounting toggles.

**Roles:** owner/manager (`can_manage` on the tenant); platform-admin for platform settings.

**Layout:**

1. **General:** tenant name · jurisdiction · default farm (links SCR-SFT-02) · catalog version stamp.
2. **Features** (§1.3): toggles for POS · logistics · labs · cannabis · market listing, each with
   description, dependencies and last-change audit.
3. **Integrations:** Odoo connector status (probe like SCR-SFT-02 card) · Voyant connector status
   + metric-key mapping health (TEL-3) · FoodTraze anchoring status · Vault/secrets posture
   ("secrets.json is dev-only" enforcement note).
4. **Verticals (Phase 2 wizard):** primary + secondary verticals, module-set derivation (union),
   role templates per vertical (DEC-4/DEC-21).
5. **Data governance:** retention, purge tooling entry (`purge_demo_data` with dry-run default +
   chain guard), export/backup status.

**Fields:** each toggle = boolean with owner + timestamp; verticals = catalog codes (frozen
`lower_snake_case`, SFT-31 §1.3).

**Actions:** save settings (audited), rotate integration credentials (Vault ⏳), run purge
(dry-run → confirm), run connector probes.

**States:** read-only for non-managers · connector errors honest ("Odoo unreachable — queued work
will retry") · pending-decision banners for ⏳ rows (DEC-1…DEC-22 register).

**Data written:** `Tenant` + feature-toggle rows (new model 🔨) + `AuditLog` for every change.
**Events written (CTE):** none (settings are not chain events; audit-logged).
**Odoo:** probes only. **AI:** none.

---

## 4. Feature-toggle matrix (screen × feature)

Legend: **F** = full screen/section enabled · **§** = section only · — = unaffected · (off) = screen
hidden when feature is off.

| Screen | base (no feature) | + `feature.pos` | + `feature.logistics` | + `feature.labs` | + `feature.cannabis` | + `feature.market` |
|---|---|---|---|---|---|---|
| SCR-SFT-01 Login | F | — | — | — | — | — |
| SCR-SFT-02 Farms | F | § integration card gains POS channel state | § dispatch address fields | — | § license badge on farm card | § market seller badge |
| SCR-SFT-03 Dashboard | F | § "today at the till" tile (→ SomaPos) | § dispatches today | § pending lab results | § compliance alerts | § market orders tile |
| SCR-SFT-04 Farm detail | F | § sellable-lots count | § outbound loads | § COA coverage | § license status | § listings |
| SCR-SFT-05 Land & map | F | — | § delivery-zone overlay ⏳ | — | § plot area vs license minimum (Lic. 2/3/4) | § proximity data for ranking (read) |
| SCR-SFT-06 People | F | § cashier/supervisor role presets | § driver roles | § lab roles | § compliance officer role | § market roles (sell/buy/logistics) |
| SCR-SFT-07 Resources | F | § till/terminal resources | § vehicles/routes | § lab equipment | — | — |
| SCR-SFT-08 Sensors | F | — | § cold-chain metrics (Voyant) | § lab-env monitoring | § grow-room metrics | § cold-chain on dispatch |
| SCR-SFT-09 Inputs | F | § `internal` channel products | — | § input compliance records | § restricted-input flags | § supplier listings |
| SCR-SFT-10 Crops | F | § lot availability chip | § dispatch-ready chip | § lab-state chip | § license-gated crop types | § listed chip |
| SCR-SFT-11 Crop form | F | — | — | — | § license selector + gates | — |
| SCR-SFT-12 Crop detail | F | § harvest → sellable lot | § dispatch records | § quality/labs panel | § cannabis overlay card (already branches on profile) | § "list on market" action |
| SCR-SFT-13 Compliance viewer | F | § comprobante on sale events | § guía 06 on dispatch events | § COA evidence links | § license refs per event | § cross-tenant chain join |
| SCR-SFT-14 Recall | F | § downstream POS sales | § in-transit lots | § COA evidence pull | § destruction records | § cross-tenant blast radius |
| SCR-SFT-15 Cannabis | — (hidden) | — | — | — | **F (off ⇒ hidden)** | — |
| SCR-SFT-16 Settings | F | § POS settings | § logistics settings | § labs settings | § cannabis thresholds | § market settings (fees ⏳ DEC-16) |
| SomaPos screens (`docs/33`) | (off ⇒ hidden) | **F (off ⇒ hidden)** | — | — | § purchase limits 📋 (CAN-F8) | § market orders as sales source |

---

## 5. Entity / data model summary

### 5.1 Core entities (as implemented)

| Entity | App | Key fields | Notes | Status |
|---|---|---|---|---|
| `Tenant` | core | name, `default_organization`, catalog version | one company = one RUC = one tenant | ✅ |
| `Organization` | directory | name, kind, `erp_ref` (Odoo `res.partner`), `ruc`, `legal_name`, `taxpayer_type`, `sri_status`, `sri_checked_at`, boundary/lat/lng/area | farm/business master; unique RUC per tenant | ✅ |
| `Sector` | directory | name, code, description, parent | farm zone | ✅ |
| `Facility` | directory | name, code, `area_type` (10 typed), sector, boundary, area_hectares (geodesic), soil/water, lat/lng | parcel/section ↔ `l10n_ec.agro.plot` | ✅ |
| `PersonRole` / `Personnel` | directory | code/name · full_name, employee_code, role, phone, email | persona master | ✅ |
| `Resource` | directory | name, code, category (7), status (4), facility, notes | machinery…tools | ✅ |
| `License` | directory | number, license_type, jurisdiction, issued/expires, document_hash | cannabis licensing (CAN-F1) | ✅ model |
| `InputMaterial` | catalog | code, name, system (JADAM/Permaculture/Organic/Mineral), role, materials, application, uom, suitable_stages, source | **global** agronomy catalog | ✅ |
| `InputStock` | directory | material, facility, quantity, uom | per-farm stock row | ✅ |
| `Variety` / `ProductProfile` | catalog | crop_type, attributes · name, gtin, category, variety, `erp_ref` (`product.product`), `sale_channels` | saleable catalog (POS grid source) | ✅ |
| `CropProfile` | catalog | crop_type (unique slug), display_name, botanical_family, rotation_group, category (food/cannabis), ui_color, lifecycle, stage_inputs, stage_activities, dashboard_kpis | per-crop personalization (screens read this) | ✅ |
| `FarmMembership` | farm | user, organization, role (owner/manager/worker/viewer), `can_manage`, `can_log` | access boundary of the console | ✅ |
| `Crop` | farm | organization, facility (PROTECT), crop_type, variety, `lot`/`lot_ref`, planting/expected-harvest dates, quantity/unit, area, status, responsible | one growing season | ✅ |
| `SensorType` | sensors | code, name, `metric_key` (shared with Voyant), unit | metric catalog (10 seeded keys) | ✅ |
| `Sensor` | sensors | external_id, name, sensor_type, unit, status, lat/lng, `auth_token_hash`, `last_seen_at`, `voyant_synced_at` | device registry | ✅ |
| `SensorReading` | sensors | sensor, ts, metric, value, quality | **capture sink only** — syncs to Voyant (never the analytics home) | ✅ |
| `CropStageSchedule` / `CropStageRecord` | agri | crop, pack_key@version · stage_key, stage_order, status, occurred_on, observations (JSON), `event` (FK to CTE) | process-pack execution (FR-SFT-140…147) | ✅ engine |
| `Event` / `EventLot` | traceability | type, occurred_at, recorded_at, actor, payload (KDEs), prev_hash/hash, idempotency key | the hash chain (one per tenant) | ✅ |
| `Lot` / `LotRelation` | traceability | lot_ref, product, quantity, unit, status (active/hold/recalled/transformed), genealogy edges parent→child | production lots + recall genealogy | ✅ |
| `TraceabilityPlan` | compliance | FSMA-204 plan fields | 21 CFR 1.1315 | ✅ |
| `Recall` | recall | title, severity, reason, lots, status | recall records | ✅ |
| `OutboxEntry` | core | event_type, payload | transactional outbox (bridge proposals, domain events) | ✅ |
| `AuditLog` | core | actor, action, target, payload, timestamp | append-only, tenant-scoped | ✅ |
| `AIInteraction` | ai | capability, subject, actor, context_id | assistant audit trail | ✅ |
| `PosSale`/`PosSaleLine`/`PosLotAllocation`/`PosPayment` | pos | see `docs/33` §7 | POS feature domain | ✅ engine |
| Feature toggle store (new) | core/settings | tenant, feature key, enabled, changed_by/at | §1.3 | ⏳ |
| `DestructionManifest` (new) | traceability/agri | waste type, reason, method, weight, witnesses | CAN-F3 — **needs `destruction` CTE type** | ⏳ |

### 5.2 Multi-crop model (SFT-31 §8.1)

One farm registers N crop seasons across any mix of crop types. Each crop resolves its
**process pack** (`apps/agri/crop_packs.py`: banana 16 · coffee 21 · cacao 17 ·
`generic_pack()` for anything else; `cocoa` is a tolerated alias of `cacao` and never forks the
pack). Stage keys (`ban_*`/`cof_*`/`cac_*`, researched `hmp_*`/`can_*`) are **frozen — never
renamed**; superseded stages are deactivated, never deleted. All crops write into **the same
tenant event chain** — crops are dimensions on events, not separate ledgers. Non-cannabis crops
require **no permissions beyond RBAC**; license gating exists only under `feature.cannabis`.

---

## 6. Events, evidence, predictions

### 6.1 Event model (the chain)

- **Write path (locked, SFT-30 §4):** domain write → Postgres transaction (state + **outbox row**
  atomically) → outbox relay → **Kafka** (partition key = tenant/RUC) → idempotent consumers
  (Odoo writes · notifications · provisioning · AI actions · chain anchoring) → read models +
  MinIO evidence + Fabric anchors.
- **CTE events** are the traceability vocabulary (`apps/traceability/domain/catalog.py`,
  ~22 types incl. `planting`, `irrigation`, `input_application`, `agronomic_activity`, `harvest`,
  `cooling`, `quality_inspection`, `processing`, `packaging`, `shipment_dispatch`,
  `transfer_of_custody`, `delivery_confirmation`, `product_receiving`, `export_prep`,
  `customs_clearance`, `import_receiving`, `reconciliation`, `lot_creation`, `retail_sale`).
  Required KDEs per type are enforced; conservation types must balance input/output quantities
  (FR-SFT-05); transfer types (`shipment_dispatch`, `transfer_of_custody`,
  `delivery_confirmation`) mark custody hand-off.
- **Hash chain:** every event commits to its predecessor
  (`apps/traceability/domain/hashing.py`, tamper-evident, tested). One chain per tenant.
- **Idempotency:** event keys dedup consumers; planting is idempotent per `lot_ref`; the Odoo
  bridge idempotency key is `source_model:source_id:write_date`.
- **Envelope:** `schemas/event-envelope.json` (event_id, tenant, type, occurred_at, actor,
  payload KDEs, lot links, comprobante).

### 6.2 Kafka topics by name pattern

Naming pattern (spec convention; production topology ⏳ — dev runs direct persistence):

| Topic pattern | Direction | Payload | Status |
|---|---|---|---|
| `sft.events.cte` | SFT → Kafka | CTE envelopes (hash-chained traceability events), key = tenant/RUC | ⏳ (dev: direct persistence; outbox ✅) |
| `sft.events.master` | SFT → Kafka | master-data change events (org/parcel/person/sensor…) | ⏳ |
| `sft.pos.sales` | SFT → Kafka | POS sale/payment/lifecycle events (POS feature) | ⏳ |
| `sft.bridge.in` | Odoo → SFT | Surface B documents (`pos.order`/`account.move`/`stock.picking` → CTE mappings) | 🔨 (interop mapping ✅) |
| `sft.outbox.relay` | internal | outbox relay (at-least-once; consumers dedup by `event_id`) | ✅ (DB table) / ⏳ (Kafka) |
| `voyant.sensor.readings` | Voyant internal | raw telemetry (SFT never consumes raw) | Voyant-owned |
| `voyant.sensor.aggregates` | Voyant → SFT | windowed aggregates (`voyant.windowed_aggregation.v1`: job_id, window_start/end, group{external_id}, metric, aggregation, value, samples) | ⏳ consumer (TEL-2) |
| `voyant.ml.predictions` | Voyant → SFT | **PRED rows** (§6.4) | ⏳ consumer |

### 6.3 Evidence produced (MinIO, WORM)

| Evidence | Produced by | Bound to | Status |
|---|---|---|---|
| Lab COA PDFs | labs panel / `record_lab_analysis` | lot + `quality_inspection` event (hash-of-file in chain) | ⏳ (CAN-F5) |
| RIDE / factura PDFs | Odoo (surface) | sale event `comprobante` (clave de acceso) | ⏳ (Odoo-side fields, SFT-24 gap 2) |
| Licenses / certificates | SCR-SFT-15 | `License.document_hash` | ✅ model / 📋 UX |
| Photos (field, destruction, POD) | capture surfaces | the event that references them | ⏳ |
| Plan/exports | compliance | plan version | ✅ export (spreadsheet) |

Evidence writes are content-addressed and idempotent (retries cannot duplicate); object-lock
(WORM) + versioning per SFT-30 §3.1.3. Hashes are published into the event chain so file
substitution is detectable.

### 6.4 Predictions consumed (PRED rows)

SFT computes **nothing** over raw telemetry (SFT-30 §5/§7). Predictions are produced by
**Voyant's ML module** and consumed read-only as **PRED rows** (prediction outputs — weather/
forecast, pest-risk, irrigation advisories — schema governed by Voyant's ML module spec):

| Row | Meaning | Consumer in SFT | Status |
|---|---|---|---|
| `PRED` (forecast rows) | windowed forecast per station/field | dashboard "next actions" enrichment; SCR-SFT-08 thresholds context | ⏳ |
| `PRED` (pest/disease risk) | risk score per crop/parcel | SCR-SFT-12 suggested work; AI assistant grounding | ⏳ |
| `PRED` (irrigation advisory) | ETo / soil-moisture balance outputs (AGRO-3) | SCR-SFT-12 suggested work | ⏳ |

Rule: predictions are advisory data with provenance (model, window, generated_at); the UI shows
"no data" rather than an invented number, and an AI answer must cite the PRED row or say it has
none.

---

## 7. Cross-cutting behavior contracts

### 7.1 No-dead-end create/edit round-trips (form detour)

**User rule:** *every master-referencing combo lets you create/edit WITHOUT losing your screen.*
Mechanism (`apps/farm/views.py::farm_detour` / `farm_detour_back` / `_detour_return` /
`_detour_apply`):

1. The in-progress form POSTs to `/farm/farm/<org>/detour` (`detour=new_<kind>` or `edit_<kind>`);
   all typed values are stashed in the session (`form_detour`).
2. The user lands on the **real registry screen** (never a reinvented modal) with its edit param
   pre-targeted for `edit_*`.
3. When the record is created/edited there, the registry returns to the waiting form
   (`_detour_return`): typed values preserved + the new record pre-selected
   ("Done — back on your form: everything you typed is preserved and the new record is selected below.").
4. `farm_detour_back` cancels: back to the form with typed input preserved.

| Kind | Registry screen | Edit param | Selected into form field | Used on |
|---|---|---|---|---|
| `area` | SCR-SFT-05 Land & map | `edit_parcel` | facility/section | crop create + crop edit; resources/inputs/sensors placement |
| `sector` | SCR-SFT-05 Land & map | `edit_sector` | sector | parcel form |
| `person` | SCR-SFT-06 People | `edit` | responsible | crop create + crop edit |
| `role` | SCR-SFT-06 People | `edit_role` | role | people form |
| `material` | SCR-SFT-09 Inputs | `edit_material` | material | input stock form |
| `metric` | SCR-SFT-08 Sensors | `edit_metric` | sensor_type (`metric_key`) | sensor form |

Detour POSTs are role-gated (`can_manage`), org-checked, and reject unsafe `detour_to` targets
(must be a single-slash internal path).

### 7.2 Soft delete + audit (FR-SFT-65/66)

No master record is ever hard-deleted except global catalog rows (roles/materials/metrics —
PROTECT-guarded). Deactivation sets `is_active=False` **with a required reason (≤200 chars)** and
writes an `AuditLog` row (`payload.reason`). Records keep their identity (lot_ref, external_id
immutable). A purge tooling (`purge_demo_data`) exists for live-DB cleanup with **dry-run default
and a chain guard** that refuses to delete events a surviving event chains onto (NFR-SFT-11).

### 7.3 Tenant isolation & honest degradation

- Every query is org-scoped through membership (`membership_for`); cross-tenant access is 404.
- Odoo writes carry `db` + `company_id` (RUC) + tenant; the guard refuses missing/mismatched RUC
  (`resolve_company`/`require_company`).
- When Odoo/SRI/Voyant is unreachable: work is queued and retried; the UI shows the real
  condition ("SRI lookup unavailable — nothing stored", "Odoo anchor failed — nothing stored",
  "anchor pending"). **The product never invents** fiscal documents, access keys, sensor values
  or stage measurements (SFT-30 §3.3).

### 7.4 Yachaq AI assistant touchpoints (ADR-SFT-006)

| Capability | Endpoint | Used from | Boundaries | Status |
|---|---|---|---|---|
| Assist capture | `POST /api/v1/ai/assist-capture` | activity capture helper | runs under caller's RBAC; every interaction audited (`AIInteraction`) | 🔨 |
| Lot story | `POST /api/v1/ai/lot-story` (also `/t/<lot>/story` cached) | SCR-SFT-12/13, public journey | redacted per `domain/redaction.py`; no invented events | ✅ |
| Recall risk | `POST /api/v1/ai/recall-risk` | SCR-SFT-14 | read-only over genealogy | 🔨 |
| Ask | `POST /api/v1/ai/ask` | console + POS | inside the user's persistent chat window (below) | ✅ seam |
| Clear chat history | `POST /api/v1/ai/session/reset` (legacy `/ai/ask/end`) · console **Agent settings** (`/ai/settings`) button | agent settings | the ONLY clear path (DEC-L28) | ✅ |

**Chat sessions — DEC-L28 (owner, 2026-12-08).** **TENANT + USER, one open chat per pair**:
a single persistent Agent Zero conversation per user per tenant (`AIChatSession`, DB-enforced
one-open constraint), reused across every turn and every capability so the agent accumulates
all information and help given to that user. Nothing deletes or expires the chat except the
user pressing **"Clear chat history"** in agent settings (`reset_session`), which removes the
whole history locally and on the agent (honest `closed_remote_pending` + automatic retry when
the agent is unreachable at that moment — never silent loss). Two users never share a window
(F-14); consumer TrustQR scans get a per-visitor identity (`scan:<ulid>` cookie) so their chats
never enter an operator's window. The agent's returned `context_id` is always persisted —
window rotation/expiry is followed honestly, never assumed.

**The chat is the ONLY memory (enforced, not just asked).** Agent Zero's cross-chat
persistence plugins are disabled for the `somafoodtracking` profile+project on
agente.soma.lat (`.toggle-0` for `_memory` and `_promptinclude`; the auto-maintained
`user_facts.promptinclude.md` removed): nothing the user says or is told may live
outside their window. Proven live 2026-12-08/09: a fact stated in a window is recalled
in that window, and after "Clear chat history" a fresh window answers "UNKNOWN".
Other profiles/projects on the shared agent (avender, yachaq-ai, ingelsi …) are
untouched.

Rules: the assistant **acts** only through permission-bound operations (each lands in the audit
log); it must say "no data" instead of inventing; thresholds and fiscal facts are quoted from
config/Odoo or cited, never asserted from memory.

### 7.5 Quality gates every builder must keep green

`ruff` clean · `black -l 100` clean · `pyright` 0 errors · `manage.py check` clean ·
`makemigrations --check` clean · full pytest suite green · `tests/test_labels.py` green (every
control labelled) · CSRF enforced on all POSTs incl. JSON map actions.

---

## 8. Acceptance criteria (AC-1 … AC-25)

The QA gate for this module. Every AC is testable against a build; each names its evidence.
A build that fails any AC is not done. Markers show the state of the criterion **today**.

| AC | Criterion (testable) | Evidence / test | State |
|---|---|---|---|
| **AC-1** | Login rejects bad credentials with a generic error, cycles the session key on success, and returns HTTP 429 after the failed-attempt window; successful login clears the window | auth tests (rate-limit + session cycle) | ✅ |
| **AC-2** | Farm create assigns owner membership to the creator; non-`can_manage` mutations return 403/404; delete is soft with a required reason recorded in `AuditLog` | `tests/test_farm_management.py` | ✅ |
| **AC-3** | RUC assignment stores `ruc/legal_name/taxpayer_type/sri_status/sri_checked_at` **only** on a successful live SRI lookup; on failure nothing is stored and the UI says so | SRI tests (`SriLookupError`/`SriUnavailable` paths) | ✅ |
| **AC-4** | `ensure_partner` is idempotent by VAT: re-anchoring an anchored farm never creates a second `res.partner` and never overwrites `erp_ref` | `tests/test_odoo_bridge.py` | ✅ |
| **AC-5** | Setting the default farm changes `_scope_org` behavior: URLs without `?org=` land on that farm (FR-SFT-116) | farm management tests | ✅ |
| **AC-6** | Saving a GeoJSON polygon computes `area_hectares` geodesically and stores the centroid when no explicit lat/lng; clearing geometry keeps the record; invalid GeoJSON → 400 | land/geo tests incl. CSRF regression | ✅ |
| **AC-7** | Exactly 10 typed areas render with fixed colours/legend; parcels without coordinates never appear on the map (nothing simulated) | land tests + template assertions | ✅ |
| **AC-8** | Role/metric/material deletes are PROTECT-guarded: a referenced row cannot be deleted and the refusal names the constraint | registry tests | ✅ (metrics/materials) · 🔨 (roles parity) |
| **AC-9** | A registered sensor issues its device token exactly once (hash-only at rest); the token is never rendered again after the banner | sensor tests | ✅ |
| **AC-10** | Sensor registration syncs to Voyant idempotently and fail-closed; telemetry is **never** written to `l10n_ec.agro.analysis` | sensor/Voyant tests + contract Q3 | ✅ |
| **AC-11** | TEL-3 honesty: the sensor UI never claims `rainfall`, `wind_speed`, `light_intensity`, `leaf_wetness` are Voyant-provisioned while the catalog gap exists; `soil_pH→soil_ph` mapping is applied | Voyant seam tests | ✅ (honesty) · ⛔ (provisioning) |
| **AC-12** | A crop's `lot_ref` is immutable after creation and planting is idempotent per `lot_ref` (double submit cannot double-plant) | crop create tests | ✅ |
| **AC-13** | Multi-crop: banana/coffee/cacao resolve packs 16/21/17 stages; `cocoa` resolves `cacao`; anything else resolves `generic_pack` without error | `tests/test_crop_packs.py` | ✅ |
| **AC-14** | All six detour kinds (`area`/`sector`/`person`/`role`/`material`/`metric`) round-trip: typed form values survive, the new record returns pre-selected, cancel preserves input | `tests/test_form_detour.py` | ✅ |
| **AC-15** | Activity logging is double-submit safe: a replayed `submission_id` logs nothing and reports "Already logged … duplicate submission was ignored" | activity tests (F-20) | ✅ |
| **AC-16** | Stage records reject missing required KDEs **by name** and never fabricate values; every recorded stage writes its pack-bound CTE event into the tenant chain | `apps/agri` tests | ✅ engine · 🔨 UI |
| **AC-17** | Every CTE event hash-chains to its predecessor; tampering with any payload breaks verification at exactly that event; one chain per tenant | `domain/hashing` tests | ✅ |
| **AC-18** | Verify chain reports only what is proven: "anchor pending" when anchoring lags; it never claims Fabric proof without an anchor | trust/verify tests | 🔨 |
| **AC-19** | The FDA sortable spreadsheet contains the verbatim 21 CFR 1.1455 columns and downloads for any member | compliance tests | ✅ |
| **AC-20** | Blast radius is cycle-safe (max depth 32), lists upstream and downstream lots with depths, and the credit-note flow only ever **proposes** (outbox) — no fiscal document is issued | recall tests + outbox assertions | ✅ engine |
| **AC-21** | Cannabis license gates reject ungated writes at the command layer with "license required (Lic. N)" and every gated event carries the license reference; THC conformance is strict `value < limit` | cannabis gate tests (📋 target) | 📋 |
| **AC-22** | The destruction flow never pretends a `destruction` CTE exists: it writes `reconciliation` + witness evidence until CAN-F3 lands | CAN-F3 gap test (📋 target) | 📋 |
| **AC-23** | Feature toggles are enforced at the command layer (API/console/mobile/AI) and hide UI rather than disable it; toggling off blocks writes but never deletes data/history | toggle tests (⏳ target) | ⏳ |
| **AC-24** | Tenant isolation: any cross-tenant id returns 404; every mutation writes an `AuditLog` row with actor/action/target/payload; the AI assistant's actions are audit-logged and it answers "no data" rather than inventing | isolation + audit + AI boundary tests | ✅ (isolation/audit) · 🔨 (AI acts) |
| **AC-25** | Quality gates: `ruff`, `black -l 100`, `pyright`, `manage.py check`, `makemigrations --check`, full pytest, `tests/test_labels.py` and CSRF-on-all-POSTs all pass | CI run | ✅ |

---

## 9. Status summary & open gaps

| Area | Status | Gap / next step |
|---|---|---|
| Master data registries (farms, land, people, resources, inputs, sensors) | ✅ | keep label/CRUD gates green |
| Crops + lifecycle + activities + CTE chain | ✅ | — |
| Crop process packs (banana/coffee/cacao/generic) | ✅ engine | 🔨 console screens for schedules + stage records (SCR-SFT-12) |
| Harvest → lot → FIFO inventory | ✅ | Odoo `register_harvest_lot` write 🔨 (contract §6.1) |
| Compliance plan + FDA export | ✅ | — |
| Chain viewer + Verify chain console | 🔨 | build SCR-SFT-13 panel over existing hashing/anchor services |
| Recall console | ⏳ | build SCR-SFT-14 over `blast_radius` + proposals |
| Sensor thresholds (TEL-4) + aggregates consumer (TEL-2) | ⏳ | blocked on topic consumer; TEL-3 ⛔ 4 metric codes on Voyant operators |
| Feature-toggle store + Settings screen | ⏳ | SEC-3/SEC-4 family + Phase 2 wizard (DEC-6) |
| Cannabis overlay | 📋 | CAN-F1…F13; **CAN-F3 needs a `destruction` CTE type first** |
| POS feature (UI) | ⏳ | `docs/33_SOMAPOS_SPEC.md` (engine ✅) |
| Kafka production topology + Fabric anchoring | ⏳ | SFT-30 §3 deployment-only change |
| Odoo write path end-to-end (Surface B POS channel) | ⛔/🔨 | owner claimed Odoo-side (`l10n_ec_pos`); **R-SFT-POS-06 payment-code fix pending** (see `docs/33` §11) |
| Soma Market | ⏳ | MT-1…MT-9 (Phase 3.5) |

*End of controlled document SFT-32 v1.1. Changes to screen contracts, feature toggles, the
kernel boundary or any acceptance criterion require a version bump and a revision-history entry.*
