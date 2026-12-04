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
| FR-SFT-52 | POS/retail flows SHALL be satisfied by the existing Odoo POS via the bridge; no separate POS is built in v1. | Won't (v1) | /pos (explicitly deferred) |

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
| OI-05 | Incorporate Odoo localization audit findings into SFT-04/08/10 | Integration Owner | P0 |
