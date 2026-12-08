# SFT-02 — Software Requirements Specification (SRS)

**Document ID:** SFT-02 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Draft for approval · **Owner:** Requirements Owner
**Next review:** 2027-06-04
**Normative:** ISO/IEC/IEEE 29148:2018 · **Related:** SFT-01, SFT-04, SFT-05, SFT-06, SFT-07, SFT-08
**Pattern source:** `../odoo_saas_ecuador/docs/srs/SRS_VERTICAL_AGRO_TRACEABILITY.md` (SRS-VERT-AGRO-2026-001)
· `SRS_SOMATECH_ODOO_BRIDGE.md` (SRS-BRIDGE-2026-001)

---

## 1. Purpose & Scope

Specifies SomaFoodTracking v1: a farm-to-fork traceability platform integrating the existing
Odoo 18 ERP through SOMATECH-ODOO-BRIDGE. Requirements are identified `FR-SFT-NN` (functional)
and `NFR-SFT-NN` (non-functional). Unverified statements are `[VERIFY]`.

**In scope:** capabilities C1..C6 (SFT-01 §4.1) and their Odoo integration.
**Out of scope:** SFT-01 §4.2.

## 2. Definitions

Full glossary in SFT-13. Key terms: **CTE** (Critical Tracking Event), **KDE** (Key Data
Element), **lot/lote** (atomic traceability unit, Odoo `stock.lot` + agro attributes),
**genealogy** (upstream/downstream lot links), **GTIN** (GS1 product ID), **digital link**
(GS1-resolvable QR target), **TrustQR** (consumer-facing QR experience, FoodTraze trademark —
ours is named **SomaStory** `[VERIFY]` naming decision), **DPP** (Digital Product Passport).

## 3. System Context

```
[ Field / Process / Logistics capture ]      [ Consumers ]
        |                                        |
        v                                        v
+------------------------------------------------------+
|             SomaFoodTracking platform                |
|  Event Gateway · CTE/KDE store · Recall · Compliance  |
|  Sustainability · Vendor Trust · DPP · SomaStory (QR) |
+------------------------------------------------------+
        |  (only via SOMATECH-ODOO-BRIDGE)      |
        v                                       v
+---------------------------+      +-------------------------+
| Odoo 18 + l10n_ec*  (ERP) |      | Reused traceability    |
| products, lots, partners, |      | engine (FoodTraze OSS   |
| stock, invoices (SRI),    |      | network) [ADR-SFT-002]  |
| quality, MRP              |      +-------------------------+
+---------------------------+
```

## 4. Actors

| Actor | Description |
|---|---|
| Field operator | Records cultivation/harvest CTEs (may be offline-tolerant) |
| Process operator | Records receiving, transformation, packing, quality CTEs |
| Logistics operator | Records dispatch, transit, custody, warehouse, delivery CTEs |
| Compliance officer | Maintains certifications, compliance packs, evidence exports |
| Recall manager | Executes recall simulations and real recalls |
| Consumer | Scans TrustQR / SomaStory QR, views product journey (public, read-only) |
| Supplier admin | Maintains vendor-trust credentials and certificates |
| ERP user | Normal Odoo user — **must see no difference** (S1 success criterion) |
| Integration service | SOMATECH-ODOO-BRIDGE (machine actor) |
| Auditor / regulator | Reads evidence exports (scoped, audited access) |

## 5. Functional Requirements

### 5.1 C1 — CTE/KDE Traceability Core

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-01 | The system SHALL capture Critical Tracking Events of at least these types: Planting, Irrigation, Input Application, Harvest, Product Receiving, Quality Inspection, Processing, Packaging, Shipment Dispatch, Transportation/Transit, Transfer of Custody, Warehouse Receiving, Delivery Confirmation, Export Consignment, Customs Clearance. | Must | FoodTraze CTE catalog; some map to Odoo stock moves (SFT-04 §5) |
| FR-SFT-02 | Each CTE SHALL carry a configurable set of KDEs (SFT-06 §3) with type, unit, and validation rules; missing mandatory KDEs SHALL block event commit. | Must | |
| FR-SFT-03 | The system SHALL maintain lot identity end-to-end: lot creation at harvest/production, repacking SHALL create child lots with parent links (genealogy). | Must | Aligns with `stock.lot` + agro attrs (SRS-VERT-AGRO §6) `[VERIFY]` field mapping |
| FR-SFT-04 | The system SHALL answer, for any lot: full upstream genealogy (inputs, source lots, suppliers) and full downstream genealogy (derived lots, shipments, customers, invoices). | Must | Odoo docs referenced by ID, not copied |
| FR-SFT-05 | The system SHALL reconcile quantities across transformations (input lots → output lots) and flag discrepancies over a configurable tolerance. | Must | |
| FR-SFT-06 | The system SHALL capture, per event: actor, organization, timestamp (with timezone), location (facility + optional geo), and evidence attachments (lab reports, photos, certificates). | Must | Evidence handling = FoodTraze "Evidence API" concept |
| FR-SFT-07 | The system SHALL support crop-agnostic product typing (crop/variety as catalog data, never schema) — inherits the SRS-VERT-AGRO D-05 rule. | Must | |
| FR-SFT-08 | The system SHALL support offline-tolerant event capture with later synchronization and conflict detection (field mobile). | Should | P3; FoodTraze mobile pattern |
| FR-SFT-09 | The system SHALL assign GS1-compatible identifiers: GTIN where applicable, and a serialized/batch-level identifier (SGTIN/lot) resolvable via digital link. | Should | SFT-06 §5 |
| FR-SFT-10 | The system SHALL record every event as append-only and expose an audit history per lot (who/what/when/where, before/after). | Must | Feeds ADR-SFT-001 |

### 5.2 C2 — TrustQR / SomaStory Consumer Portal

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-11 | The system SHALL render, for a scanned QR, a public product page: product identity (name, GTIN, lot), origin (country/region, producer), journey timeline (key dates & locations), available certifications, and sustainability info when data exists. | Must | FoodTraze TrustQR KDE list |
| FR-SFT-12 | The portal SHALL show sustainability/carbon figures ONLY when supporting data and methodology exist (no unbacked claims). | Must | Claim-integrity rule; compliance risk |
| FR-SFT-13 | The portal SHALL expose product composition, allergens, storage instructions, best-before/expiry, and manufacturer contact where provided. | Should | |
| FR-SFT-14 | The system SHALL generate QR codes (GS1 Digital Link URI syntax) per product/lot, printable for packaging, with redirect service that survives re-packaging/relabeling. | Must | |
| FR-SFT-15 | Scan analytics (count, time, coarse region) SHALL be collectable per tenant with an on/off switch; when off, no personal data is stored. | Should | SFT-09 §8 (privacy) |
| FR-SFT-16 | The portal SHALL be served publicly without authentication, and SHALL NOT expose supplier-sensitive or fiscal data (invoices, prices). | Must | Redaction rules in SFT-07 §6 |

### 5.3 C3 — Recall Management

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-17 | Given a lot and date range, the system SHALL list every affected downstream lot, shipment, customer, and Odoo invoice (by document reference), in minutes (KPI-SFT-03). | Must | Core recall query |
| FR-SFT-18 | The system SHALL support recall simulation (dry-run) producing an evidence report without notifying anyone. | Must | |
| FR-SFT-19 | The system SHALL integrate with Odoo credit-note workflow: propose affected invoices via the bridge; issuing credit notes stays in Odoo. | Must | Boundary rule: fiscal docs live in Odoo |
| FR-SFT-20 | The system SHALL notify configured roles (email/webhook) on recall activation with the affected-lot report attached. | Should | |
| FR-SFT-21 | The system SHALL record recall actions (decision, actor, timestamp) as audit events. | Must | |

### 5.4 C4 — Compliance Packs

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-22 | The system SHALL implement compliance packs as data+checks (not code forks) for: ISO 22000, HACCP, GlobalG.A.P., FSMA 204, EUDR, and Ecuador ARCSA/AGROCALIDAD requirements `[VERIFY]`. | Must | SFT-08 is the source of rows |
| FR-SFT-23 | For each pack, the system SHALL map required KDEs to CTEs and indicate completeness/missing evidence per lot/product. | Must | |
| FR-SFT-24 | HACCP: the system SHALL support defining critical control points (CCPs) per product/process and capture monitoring records against them. | Should | |
| FR-SFT-25 | FSMA 204: the system SHALL capture and export the KDEs and traceability lot codes for foods on the Food Traceability List `[VERIFY]` applicability for Ecuadorian exporters. | Should | |
| FR-SFT-26 | EUDR: the system SHALL store geolocation of production plots (polygon/point) and operator due-diligence statements, and export a DDS-ready dataset `[VERIFY]` format. | Should | |
| FR-SFT-27 | The system SHALL produce compliance evidence packs (PDF/JSON export) per lot/period, with a stable evidence manifest (hash list). | Must | |
| FR-SFT-28 | The system SHALL track certification documents (certifier, scope, validity dates, status) and flag expiry to compliance officers. | Must | Also used by C6 |

### 5.5 C5 — Sustainability & Carbon

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-29 | The system SHALL compute or ingest per-lot carbon footprint figures (inputs, transport, energy) using a documented methodology; raw inputs and factors SHALL both be stored. | Should | Methodology `[VERIFY]` (GHG Protocol / ISO 14064 choice) |
| FR-SFT-30 | The system SHALL aggregate ESG metrics per product/tenant/period for reporting export. | Could | |
| FR-SFT-31 | The system SHALL store farm boundary geometry (geo-digital mapping) and link plots to lots (traceability geolocation). | Should | Shared with FR-SFT-26 |
| FR-SFT-32 | The system SHALL record sustainability claims with their supporting evidence references; claims without evidence SHALL not surface publicly (ties FR-SFT-12). | Must | |

### 5.6 C6 — Vendor Trust Network & DPP

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-33 | The system SHALL maintain a supplier directory (org, contacts, roles in the chain) fed from Odoo partners via the bridge, extended with traceability profile. | Must | Odoo partners remain master data |
| FR-SFT-34 | The system SHALL store and verify supplier credentials (certificates, audits, insurance) with validity tracking and status (verified/expired/revoked). | Should | |
| FR-SFT-35 | The system SHALL expose a trust score/profile view per supplier derived from credential status + traceability completeness (formula documented, transparent). | Could | |
| FR-SFT-36 | The system SHALL export a Digital Product Passport per product/lot: identity, journey, materials/ingredients, carbon, certifications, in a machine-readable schema (EU DPP/ESPR-ready direction `[VERIFY]` final schema). | Should | |

### 5.7 Platform / Integration Requirements

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-37 | All business-master data (products, lots, partners, UoM, companies) SHALL be sourced from Odoo via SOMATECH-ODOO-BRIDGE; SomaFoodTracking SHALL NOT create competing masters. | Must | ADR-SFT-003 |
| FR-SFT-38 | The system SHALL consume Odoo business events (stock moves, manufacturing orders, invoices validated, quality checks) as CTE sources, through the bridge's event/poll surface. | Must | SFT-04 §5 |
| FR-SFT-39 | The system SHALL expose an OpenTHC-style common API (single neutral contract) so third-party systems integrate once (SFT-07). | Must | |
| FR-SFT-40 | The system SHALL support multi-tenancy with strict data isolation (1 Odoo DB = 1 tenant mapping). | Must | ISO-EC-09 TEN-01 |
| FR-SFT-41 | The system SHALL provide an admin console: CTE/KDE configuration, pack configuration, QR management, integration monitoring (sync lag, errors). | Must | |
| FR-SFT-42 | Every inbound/outbound integration call SHALL be logged with correlation ID for audit (AUD-style, SFT-09 §7). | Must | |

### 5.8 C7 — OpenTHC-Class Interoperability Layer (implemented in Django)

OpenTHC's *features* are adopted; its legacy technology is not (ADR-SFT-004). Each requirement
below corresponds to an OpenTHC capability re-implemented with modern Django design patterns.

**Scope rule (operator, 2026-12-04):** the OpenTHC-derived feature set applies **ONLY to the
cannabis crop type** (vertical overlay — e.g. the CANNACHAIN reference tenant: seed-to-sale
stages, strain catalog, license directory, track-and-trace normalization). **All other crop/food
categories follow the FoodTraze software model** (§5.1–§5.6 unchanged). Shared components (SSO,
Directory, SomaNexus, SomaInspect) serve all tenants; cannabis-specific semantics activate only
for tenants whose crop type is cannabis — as configuration/data, never schema (FR-SFT-07).

| ID | Requirement | Priority | OpenTHC source |
|---|---|---|---|
| FR-SFT-43 | The system SHALL define a common, versioned data model (JSON-Schema) and one neutral API so any external software integrates once against SomaFoodTracking instead of N systems. | Must | API + json-schema |
| FR-SFT-44 | The system SHALL provide a Directory service for companies, facilities, licenses and contacts, master-anchored to Odoo partners via the bridge and extended with traceability profile. | Must | /dir (feeds C6) |
| FR-SFT-45 | The system SHALL provide single sign-on (OpenID Connect) across all platform services and support federated login for partner organizations. | Must | /sso |
| FR-SFT-46 | The system SHALL maintain an open variety/cultivar reference catalog (SomaVDB), crop-agnostic, shareable under an open license, with stable external IDs. | Should | vdb.openthc.org |
| FR-SFT-47 | The system SHALL maintain product interchange profiles (SomaPDB): standardized product identity and attributes (incl. GTIN) for data interchange between systems. | Should | pdb.openthc.org |
| FR-SFT-48 | The system SHALL provide a normalization gateway (SomaNexus, BONG pattern): one modern API surface in front of heterogeneous backends (Odoo via bridge, traceability engine, future ERP/regulatory backends), with per-backend adapters and no vendor quirks leaking to clients. | Must | /bong |
| FR-SFT-49 | The system SHALL provide an integration payload inspector (SomaInspect, PIPE pattern): capture, log, diff and replay integration payloads for debugging, with filtering and correlation IDs. | Must | /pipe |
| FR-SFT-50 | The system SHALL provide direct system-to-system connectivity (SomaLink, P2P/Pub pattern): outbound webhooks, subscription management, and event streams so peer softwares exchange events without a central hub dependency. | Should | /p2p |
| FR-SFT-51 | The system SHALL validate every API request/response against the published JSON-Schema and reject contract violations with structured errors (contract = source of truth). | Must | api spec |
| FR-SFT-52 | ~~POS/retail flows SHALL be satisfied by the existing Odoo POS via the bridge; no separate POS is built in v1.~~ **SUPERSEDED 2026-12-07 by ADR-SFT-007 + SFT-24:** a Farm POS front-end (SomaFood) drives the Odoo POS for the legal transaction — lot FIFO, trace QR, Ecuador payments, roles. | Must (was Won't v1) | ADR-SFT-007; SFT-24 |

### 5.9 C8 — Farm Operations & Agronomy Management

Operator-facing farm-management scope (owner brief, 2026-12-06). Builds on C1 traceability and the
land map (SFT-22). Governing rules that apply throughout C8:
**master data first** · **real data only, no mocks/fakes** · **never physically delete a record**
(soft-delete with reason + audit) · **catalog-backed fields are cross-referenced, never free-typed** ·
**every action is role-checked with a clear warning when a role blocks it**.

**C8.1 Crop lifecycle & agronomy**

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-53 | The system SHALL model a crop lifecycle as a per-crop-type ordered stage sequence (e.g. cannabis: Germinating → Vegetative → Pre-Flower → Flowering → Harvest), driving the stage display from CTE evidence where it exists. | Must | Extends `ui.stage_state`/`STAGE_EVIDENCE` |
| FR-SFT-54 | The system SHALL provide a role-gated **"advance lifecycle"** action on the crop detail page to move a crop to its next stage manually, in addition to evidence-driven advancement. Every advance SHALL be an append-only audit + CTE event (actor, timestamp, from/to stage, reason). | Must | Lifecycle state is never silently edited |
| FR-SFT-55 | Crop-type lifecycles SHALL be **standardized but tunable**: each crop type carries a default stage sequence with per-stage **expected durations** (e.g. cannabis ≈ 4 months to Pre-Flower, ≈ 2 weeks to full Flowering), editable per crop type in the UI. | Must | Durations are data, not code |
| FR-SFT-56 | The system SHALL derive and display a **probable timeline** per crop (projected stage dates from the crop type's durations + planting date), presented as an estimate, not a guarantee. | Should | Timeline = estimate; real dates come from events |
| FR-SFT-57 | **Crop types SHALL be manageable from the Crops page** — create/edit crop types and tune their lifecycles/durations without leaving the crops workflow. | Must | Operator requirement |
| FR-SFT-58 | The system SHALL support an optional per-farm **nursery/germination area**: seedling lots, a **germination success-rate** metric, and a planting-method flag (germinate→transplant vs. direct-seed). The nursery is a per-farm **option** (small farms may skip it). | Must | Config flag per farm |
| FR-SFT-59 | The system SHALL add a **GERMINATING** lifecycle state and model seedling lots as first-class traceability units linked to the transplanted crop. | Must | |

**C8.2 Catalogs, forms & role-based management**

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-60 | Every catalog-backed field (crop inputs, fertilizers, products, people roles, soil/water types, units, metrics) SHALL use a **cross-referenced combobox (typeahead against the catalog)** — no free-text entry of catalog values. | Must | Replaces free-text like `ActivityForm.product_name` |
| FR-SFT-61 | Comboboxes SHALL offer an inline **"create new"** action (modal) to add a missing catalog value on the fly, subject to the role rules below. | Must | |
| FR-SFT-62 | All models and catalogs SHALL support **role-based create / edit / delete**, with a **clear warning** when the user's role blocks an action (e.g. can create but not edit/delete people). | Must | |
| FR-SFT-63 | The system SHALL provide a **page-by-page management surface** for each page's catalogs, types, and lifecycles: every dropdown/type/lifecycle that drives a page is either manageable in the UI or explicitly documented as a fixed code constant. | Must | Manageability inventory (SFT-23) |

**C8.3 Records: QR, soft-delete & audit → ledger**

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-64 | The system SHALL generate a **centralized QR code for every record** — person, tractor/resource, item, crop, lot — encoding the record's code (GS1 Digital Link where applicable). | Must | Extends FR-SFT-14 to all records |
| FR-SFT-65 | No record SHALL be physically deleted. Delete = **soft-delete with a mandatory reason**, moving the record to a `removed`/`deleted` state, retaining the row, and writing an append-only audit entry. | Must | Applies to crops, people, catalogs, everything |
| FR-SFT-66 | Every create/edit/soft-delete SHALL be captured as an append-only, hash-chained audit event and **anchored to the Hyperledger (FoodTraze `traze`) ledger** via the ledger port (ADR-SFT-001), for later on-chain review in Odoo. | Must | "All ledgers → Hyperledger" (owner brief) |

**C8.4 Commerce via the Odoo bridge**

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-67 | The system SHALL let a farm **sell, transport, and emit SRI documents** (factura, guía de remisión) from the TypeScript client (`soma-ts/`) through the Odoo bridge, scoped **per user · per farm · per RUC**. | Must | SFT-04; coordinated with the Odoo agent |
| FR-SFT-68 | The system SHALL register production lots in Odoo (via the bridge) so farm output is a first-class ERP lot. | Must | |
| FR-SFT-69 | The system SHALL provide a **farm-setup wizard** driven by the per-farm options (nursery on/off, crop types, lifecycle tuning, RUC/tenant, map). | Should | Deferred "at the end" per owner |

**C8.5 Farm Areas & the color-coded farm map** (answers "parcel and sector are what?")

A farm is not just crop land — it is a set of **typed AREAS** (a barn, an input-creation area, a crop
area, …). Model: **`Tenant` → `Organization` (the whole farm) → `Sector` (optional grouping) →
`Facility` (a typed AREA / parcel)**. Every area has exactly one **`AreaType`** and is drawn on the
map in that type's color. AreaType catalog (**10 types**):

`crop` (open-field) · `greenhouse` · `barn` (structures) · `livestock_pasture` (grazing) ·
`input_production` (JADAM / compost / bio-input making) · `processing_plant` · `post_harvest`
(wash/dry/grade/pack) · `storage` · `water` (reservoir/irrigation) · `infrastructure` (roads/buildings).

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-111 | The system SHALL model every farm area (`Facility`) with a required **`AreaType`** from the 10-type catalog above (cross-referenced, never free-typed — FR-SFT-60). | Must | Answers the domain question |
| FR-SFT-112 | The system SHALL render **every area on one farm map**, color-coded + icon-coded by `AreaType`, with a modern **legend + type filter + hover/lock cards**, area in **hectares computed from the real drawn geometry** (never invented — docs/22). | Must | Modern UI/UX, brand tokens |
| FR-SFT-113 | Managers SHALL **draw / edit / delete** area shapes (Leaflet toolbar) and **save them reliably** (the CSRF/token bug is fixed: the `fetch` save reads the CSRF token from the DOM, keeping `CSRF_COOKIE_HTTPONLY`). Whole-farm boundary, per-area boundaries, and sensor pins all on one map. | Must | Fixes the reported map-save failure |
| FR-SFT-114 | The system SHALL support **importing boundaries** (GeoJSON / Shapefile / CSV) in addition to drawing, and **map points** for farm assets (water, gates, buildings, bins, sensors) with history. | Should | Best-of Autarla/OpenAgri/FarmManager |
| FR-SFT-115 | Areas SHALL carry agronomic attributes by type (e.g. crop: soil/water; barn: capacity; input_production: method/recipe; storage: capacity/cold), and support **nesting a paddock/section inside an area** where useful. | Should | Type-driven attributes |

**C8.6 Farm management, RUC & unlimited multi-farm**

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-116 | The system SHALL provide a **Farms screen** with full CRUD (create/edit/soft-delete) for a farm (`Organization`): name, kind, description, logo. | Must | Master-data first |
| FR-SFT-117 | A farm SHALL be assignable a **RUC/cédula via LIVE SRI lookup** (Odoo `detect_taxpayer`/`get_client_data`): auto-fill legal name + taxpayer type, live mod-10/11 validation, SRI status badge; the RUC anchors the farm to the Odoo partner (`erp_ref`). **Real SRI data only — never invented.** | Must | Reality rule; ref farm RUC 1713488185001 = CADENA PEÑA |
| FR-SFT-118 | The system SHALL support **unlimited farms per tenant and unlimited tenants**, with a farm picker and a per-user **default farm** (the console opens on it). | Must | Multi-farm |
| FR-SFT-119 | Everything belonging to a farm SHALL be managed on/through the farm: areas (sectors + typed parcels), crops, people, resources, sensors, inputs, and **POS config** (channel-tagged products → Odoo `available_in_pos`). | Must | POS ties to a farm |

**C8.7 Multi-tenant · multi-user · role-perfect security**

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-120 | **Tenant isolation** SHALL be enforced on every query: a user only ever sees farms they are a member of; a posted `org_id`/`tenant` is never trusted (resolved from the session user's memberships). | Must | Tenant pinning |
| FR-SFT-121 | Access SHALL be **profile-driven and role-based** (`owner`/`manager`/`worker`/`viewer` + `can_manage`); every create/edit/delete is role-gated with a **clear warning** when a role blocks it (FR-SFT-62). No privilege escalation. | Must | |
| FR-SFT-122 | Every mutation SHALL write an **append-only, hash-chained audit entry** (who/what/when/reason) and anchor to the ledger (FR-SFT-66); sessions use HttpOnly/SameSite cookies + CSRF. | Must | Security perfect |

**C8.8 Full CRUD on every farm record + farm-to-fork differentiator**

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-123 | Every farm record SHALL support **Create / Read / Update / Soft-Delete** (Sector, Area, Person, Resource, Sensor, Crop, Input) — update & delete were previously missing. | Must | Fixes "CRUD not working" |
| FR-SFT-124 | **Farm-to-fork in one system**: an area's crop → production lot → trace events → POS receipt (QR/GS1) → SRI document. Most competitors stop at the farm gate; SomaFood carries it to the receipt. | Must | Differentiator vs Agworld/Granular/FarmERP |
| FR-SFT-125 | **Input-production areas** (JADAM/compost/bio-input) SHALL record batch/recipe + use, feeding the input→crop→lot cost chain (contract §6.5). | Should | Rare in the global field |
| FR-SFT-126 | The system SHALL show **agronomic plan-vs-actual + yield by area/crop/season** (money stays in Odoo; SomaFood shows the agronomy), matching the leading tools' planning/budget features. | Should | Division of capacity |

**C8.9 Human Resources — managed in SFT, Odoo-optional, country-agnostic**

All HR/people are managed in **SomaFood** (the workforce flow), with **Odoo** as the accounting/payroll
system of record **only when a farm enables it**. Three first-class engagement types: **(a) hired
employee**, **(b) occasional / time-to-time (contingent, specific-work)**, **(c) hourly / day labour**.
Labour rules are **per-country compliance packs** (Ecuador = first full pack, per its Código del Trabajo,
IESS, SRI); any farm/country can switch packs.

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-127 | The system SHALL manage the workforce in SFT — people, engagement, roles, work hours/piece-rates, tasks — covering three engagement types: **hired employee**, **occasional/contingent**, **hourly/day labour**. | Must | HR flow in SFT |
| FR-SFT-128 | Labour rules SHALL be **country-agnostic, config-driven compliance packs** (benefits, contribution rates, contract-type rules, workday limits, tax hooks). **Ecuador** is the first complete pack (Código del Trabajo contract types & limits, mandatory décimo tercero / décimo cuarto, vacation, 15% profit-sharing, overtime 50/100%, IESS employer/employee %, SRI withholding & rol de pagos). | Must | Ecuador first; any country |
| FR-SFT-129 | The system SHALL provide a **contract lifecycle** in SFT: create/assign a contract (type, wage, hours, dates), track renewals/expiry, record hours/piece-rates per person per task, soft-delete + audit (FR-SFT-65/66). | Must | Contracts + time |
| FR-SFT-130 | **Odoo tie-in is optional and per-farm**: when enabled, contracts/hours/benefits flow to Odoo for payroll, IESS, liquidaciones and accounting (Odoo = finance system of record, division of capacity); when disabled, SFT manages HR standalone with **no accounting**. | Must | Toggle per farm |

**C8.10 Farm Settings / admin panel (per-farm feature activation)**

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-131 | The system SHALL provide a **Farm Settings / admin panel** (role-gated: owner/admin) with **per-farm toggles**: activate **People/HR**, **Contracts**, **Payroll & accounting**, and choose each module's **source (SFT-native vs Odoo-sourced)**, plus compliance **jurisdiction** and the existing per-farm options (nursery, POS, crop types). Toggles drive which modules/fields appear. | Must | Admin panel |
| FR-SFT-132 | Settings changes SHALL be **tenant-scoped and audited** (who/what/when/reason); the panel reflects the division of capacity — turning on "accounting" activates the **full Odoo functions**, otherwise SFT runs finance-free. | Must | Security + capacity |

**C8.11 Native agronomy modules (agronomy depth — build thin, cherry-pick open algorithms)**

Built as native Django modules inside SomaFood (NOT by deploying an external platform). The
agronomy math (Penman-Monteith ETo, GDD phenology, pest-risk rules) is adapted from open
Apache-2.0 reference implementations; OCSM/GS1 is adopted only as an export/interop standard.

| ID | Requirement | Priority | Notes |
|---|---|---|---|
| FR-SFT-133 | The system SHALL provide a **weather & climate module** per farm: ingest forecast/history from real weather APIs, and compute **growing degree days (GDD)**, **chilling hours**, **THI** livestock heat-stress, and a **spray-window / UAV-flight forecast**. Real data only (FR-SFT-3). | Should | AGRO-1 |
| FR-SFT-134 | The system SHALL provide a **pest & disease risk engine**: a rules/threshold engine over weather + scouting + GDD phenology producing a 0–100 daily risk score and a short-range forecast, to support spray decisions. | Should | AGRO-2 |
| FR-SFT-135 | The system SHALL provide **irrigation analytics**: FAO Penman-Monteith **reference evapotranspiration (ETo)** and a **soil-moisture balance** (field capacity, permanent wilting point, irrigation-event detection) using stored sensor + weather data. | Should | AGRO-3 |
| FR-SFT-136 | The system SHALL provide a **crop-rotation & season planning board** over sectors/parcels/crops/seasons. | Could | AGRO-4 |
| FR-SFT-137 | The system SHALL generate an **agronomy reporting suite** ("collect once, use many"): GlobalGAP, organic, PDO, CAP/SAIO field notebook, from data already captured. | Should | AGRO-5 |
| FR-SFT-138 | The system SHALL support **agronomy interoperability export** mapping our entities (Organization/Facility/Sector/Crop/activity) to **OCSM/JSON-LD + GS1** for external exchange. Standards only — no external platform required. | Could | AGRO-6 |
| FR-SFT-139 | The system SHALL capture **structured scouting & observations** (geo-pinned notes, growth stage, stress, disease) that feed the pest-risk engine (FR-SFT-134). | Should | AGRO-7 |

_Benchmark note (2026-12-07): feature set derived from the leading global platforms (Agworld, Granular,
FarmERP, Farmbrite, AgriWebb, Croptracker, FarmManager, Climate FieldView, xFarm, Verdnt, Autarla,
OpenAgri). Common modules: field mapping + boundaries, crop cycles & planning, agronomy & spray records,
input/application records, tasks & labor, harvest/yield/quality, inventory & equipment, traceability &
compliance, livestock, financials, climate, reporting, multi-site, integrations, mobile/offline, and
roles. SomaFood **improves** on these by unifying farm→trace→POS→SRI in one system (124), typed
color-coded areas (111–115), live Ecuadorian SRI/RUC (117), input-production tracking (125), and
role-perfect multi-tenant security (120–122)._

## 6. Non-Functional Requirements

| ID | Category (25010) | Requirement | Target |
|---|---|---|---|
| NFR-SFT-01 | Performance | Event commit latency (API accept → durable store) | p95 ≤ 500 ms |
| NFR-SFT-02 | Performance | Odoo sync end-to-end (business doc → CTE visible) | ≤ 60 s (KPI-SFT-02) |
| NFR-SFT-03 | Performance | Recall query (lot → affected docs, 1M events tenant) | ≤ 5 min, interactive ≤ 10 s for cached graph |
| NFR-SFT-04 | Capacity | Minimum tenant size supported | 10k events/day; 1M events total per tenant |
| NFR-SFT-05 | Reliability | Platform availability (portal + API) | 99.5% monthly |
| NFR-SFT-06 | Reliability | RPO / RTO (business continuity) | RPO ≤ 6 h, RTO ≤ 24 h (mirrors ISO-EC-02) |
| NFR-SFT-07 | Security | AuthN for non-public APIs; Odoo-inherited identity via bridge where possible | 100% of endpoints |
| NFR-SFT-08 | Security | Data isolation between tenants | Verified by test (SFT-11 §5) |
| NFR-SFT-09 | Security | Secrets never in repo/logs; per-tenant credentials | 0 occurrences (scanned CI) |
| NFR-SFT-10 | Privacy | Consumer portal stores no personal data by default; scan analytics opt-in | LOPDP-aligned (SFT-09 §8) |
| NFR-SFT-11 | Compatibility | API versioning (major in URL, additive changes only within major) | Contract tests 100% |
| NFR-SFT-12 | Portability | Data export (events, lots, evidence) in open formats (JSON + CSV + PDF manifest) | Full export ≤ 24 h |
| NFR-SFT-13 | Maintainability | Reused components pinned by version; upgrade policy documented | SFT-05 §6 |
| NFR-SFT-14 | Usability | Field capture: ≤ 5 taps per event on mobile | Usability test P3 |
| NFR-SFT-15 | Auditability | Append-only event log; tamper evidence | ADR-SFT-001 |

## 7. External Interface Requirements (summary → SFT-07)

- REST/JSON API (Configuration, Event Collection, Evidence, Event Status — FoodTraze API capability
  names adopted for familiarity).
- Webhooks outbound (recall, sync failures), inbound (Odoo bridge events).
- GS1 Digital Link resolution endpoint for QR.
- Bridge client interface (SFT-04 §6): auth, entity reads, event feed, document references.

## 8. Data Requirements

See SFT-06 (CTE/KDE catalog, lot genealogy, schemas). Principal entities: Organization, Facility,
Plot, Product, Lot, Event (CTE), KDE value, Shipment, Certificate, Claim, Evidence, RecallCase,
AuditRecord.

## 9. Constraints (from SFT-01 §6)

C-1..C-6 apply. Additionally: v1 deployment must run within the ≈8 GB class envelope when the
blockchain option is disabled, and within a documented larger envelope when enabled (ADR-SFT-001).

- **C-7** The platform (all Soma-owned services) SHALL be implemented on the **modern Django
  stack** (Python 3.12+, Django 5 LTS, Django REST Framework, OpenAPI 3) using clean/hexagonal
  architecture and DDD tactical patterns (ADR-SFT-004). Reused non-Python components (e.g. the
  FoodTraze Fabric network) are integrated as black boxes behind adapters.

## 10. Verification & Acceptance

Per SFT-11: every `Must` requirement gets at least one acceptance scenario; the 16 end-to-end
scenarios style of the FAME/YACHAQ demo (SRS-BRIDGE-2026-001 §8 pattern) is reused.

## 11. Open Items

| # | Item | Owner | Due |
|---|---|---|---|
| OI-01 | Confirm naming: "SomaStory" vs other for consumer portal | Platform Owner | P0 |
| OI-02 | Carbon methodology selection (GHG Protocol vs ISO 14064) | Compliance Owner | P2 |
| OI-03 | EU DPP schema selection (ESPR delegated acts status) `[VERIFY]` | Compliance Owner | P4 |
| OI-04 | FoodTraze OSS license confirmation (SFT-05 §7) `[VERIFY]` | Integration Owner | P1 |
| OI-05 | Incorporate Odoo localization audit findings into SFT-04/08/10 | Integration Owner | **SFT-04 done 2026-12-06** (§8 confirmed); SFT-08/10 pending |
