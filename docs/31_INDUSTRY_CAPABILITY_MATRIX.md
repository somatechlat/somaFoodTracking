# SPDX-License-Identifier: Apache-2.0
# 31 — Industry × Capability Matrix: SRI-Aligned Vertical Catalog (Multi-Industry Platform Scope)

**Document ID:** SFT-31 · **Version:** 1.8 · **Date:** 2026-12-08
**Author:** SomaFoodTracking project team · **Owner:** Platform Owner
**Status:** Approved-for-review · **Review cycle:** every 6 months (next review 2027-06-08), or
on any change to the frozen industry catalog (§1)
**Normative:** ISO 9001:2015 §7.5 (controlled documents) · ISO 22000:2018 §8.5/§8.9 ·
ISO 27001:2022 Annex A (evidence integrity) · Ecuador SRI economic-activity classification
(**CIIU Rev. 4**, per the SRI's published RUC methodology) · Ecuador SRI electronic-document
regime (all fiscal statements in this document are **⏳ pending specialist confirmation**, §1.4)
**Related:** SFT-00 · SFT-02 · SFT-03 · SFT-06 · SFT-08 · SFT-21 · SFT-23 · SFT-24 · SFT-27 ·
SFT-28 · SFT-29 · the architecture & resilience document ·
`docs/integration/ODOO_FINANCE_POS_CONTRACT.md` · ADR-SFT-007.

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 1.0 | 2026-12-08 | SomaFoodTracking project team | Initial issue — 7-industry catalog; generic capability matrix; specialized matrices for agriculture / agri-processing / restaurant / hotel / food retail / distribution / services; POS specialization matrix; multi-crop & cannabis license-gate rules; decisions register (DEC-1…DEC-8); roadmap Phases 0–5 |
| 1.1 | 2026-12-08 | SomaFoodTracking project team | **Scope expanded to full SRI-aligned vertical catalog.** Catalog restructured on the SRI economic-activity classification (CIIU Rev. 4 sections/divisions) and grown from 7 to **28 verticals covering all economic sectors**; every vertical now carries a full specialized section (modules matrix, defining workflows, POS applicability, integrations, compliance/traceability requirements, Odoo-side alignment, generic-layer dependencies); new **cross-vertical reuse table** (§3, generic engines vs vertical plugins); POS specialization matrix extended to all POS-bearing verticals (the POS matrix); decisions register extended (DEC-9…DEC-15); roadmap extended to all verticals with per-vertical tracking rows (the roadmap). **Pre-freeze catalog changes** (recorded per §1.3 rule 0): `food_service_distribution` widened to `wholesale_distribution`; generic `services` retained as the fallback code; 21 new codes added. Implementation priority unchanged: **agriculture remains Phase 1** |
| 1.2 | 2026-12-08 | SomaFoodTracking project team | **Multi-vertical tenants + Soma Market (product differentiator).** (1) Tenant model upgraded to **multi-vertical**: one company/tenant = 1 primary + 0..N secondary verticals, module sets active simultaneously, cross-vertical users with (vertical scope × role × module) authorization, shared master data within a tenant, one event chain per tenant (new §1.6; DEC-4 rewritten; DEC-21/DEC-22 added). (2) New **§5 Soma Market** — the inter-farm B2B marketplace: network product catalog (provenance, grades, certifications, lab results), sourcing/matching ranked by **proximity (real Facility geometry) / quality / price** with configurable weights, request/quote → order → fulfillment → receipt flow, **cross-tenant traceability (lot chain continues farm → buyer, recall blast radius spans both tenants)**, Odoo inter-company fiscal flow (01/06/07; tax specifics ⏳), trust layer (ratings, verified certs/COAs, disputes), logistics options (pickup/delivery, cold chain via Voyant), market roles (seller/buyer/platform operator), MT-1…MT-9 tracking. (3) Roadmap: **Phase 3.5 — Soma Market** added; DEC-16…DEC-20 (market fees ⏳, payment terms, price governance, dispute resolution, cross-tenant visibility). Section renumbering (as of v1.2): POS matrix, license rules, DEC register, roadmap and approval each moved up one section number (historical note). Substrate reference: `docs/30_ARCHITECTURE_AND_RESILIENCE.md` (Kafka/MinIO/Fabric) |
| 1.3 | 2026-12-08 | SomaFoodTracking project team | **SOMA NETWORK membership & monetization + DEC-16 resolution.** New **§6 SOMA NETWORK — membership & monetization model**: the payer rule (member pays — never Soma), membership lifecycle, **PlanConfig** data-driven plan/fee engine (`billing_mode: fixed \| percent_of_sales`, `fixed_amount`, `percent_rate` with floor), Soma-as-supplier (seeds / JADAM inputs / onboarding kits 📋, platform-as-vendor governance DEC-28), fiscal reality (Odoo owns money; commission facturas on market settlement), dynamic economic engine (AI-calibrated rates; floors the only hard-set values; equilibrium objective; one versioned rate source synced to listings/contracts/Odoo/ledger/assistant; governance & explainability), worked example (CADENA PEÑA, RUC 1713488185001), marketplace linkage, and tracking IDs MEM-1…MEM-5 / BILL-1…BILL-5. **DEC-16 RESOLVED (2026-12-08, owner): hybrid, configurable per member — fixed fee OR percent-of-sales commission per member; both modes in one plan engine; switching versioned & audited; floors the only hard-set values.** Sections renumbered to open the §6 slot (POS matrix → §9, license rules → §10, DEC register → §11, roadmap → §12, approval → §13) |
| 1.4 | 2026-12-08 | SomaFoodTracking project team | **SOMA network model (source of truth: soma.lat).** New **§7 SOMA network model** transcribing only the verified soma.lat concepts — two-crop model (cannabis financial engine + food crops; permaculture/rotation/rainwater/live soil); participants + **single registration** ("te registras una sola vez") with work by proximity/oficio/earned-trust; radical money transparency (anonymized public ledger, prices proposed publicly, multi-person approval, pay-for-real-work; illustrative 15/85 split flagged as snapshot only); farm sponsorship (fixed price, guaranteed supply, trial); home buyers (weekly baskets 2/4/6, à-la-carte, 24–48h); affiliated POS ("etiqueta naranja"); food stamps ("sellos de comida", 1 stamp = 1 product, forever); seed bank (local seeds per region, origin + year, shared); SOMA Assistant = Yachaq AI (photo diagnosis, WhatsApp; SomaTech LAT, CannaChain); constitutional promises. Mapped to modules + **NET-1…NET-10** rows. SOMA MARKET linkage updated; **DEC-24…DEC-29** added (revenue-allocation governance, food-stamp legal/fiscal, payment multi-approval thresholds, public anonymous-transparency view scope, platform-as-vendor conflict-of-interest, sponsorship-contract model); §1.6 + **DEC-21** updated for single-registration multi-role |
| 1.5 | 2026-12-08 | SomaFoodTracking project team | **Who-pays precision + Soma-as-supplier + dynamic-engine legs.** Reinforced the normative **member-pays (never Soma)** rule; expanded **Soma-as-supplier** (seeds / JADAM inputs / onboarding kits 📋; platform-as-vendor DEC-28); added **§6.10 Economic-engine legs** — restaurants (plan + spot dynamic pricing + sponsorship fixed-price exception; POS/menu economics as engine inputs, farm-gate→plate one calibrated equation) and logistics (drivers/logistics as members "cargo taxi"; dynamic pay from distance/load/cold-chain/fuel/seasonality; worker-pay floors "who works, receives"; trust-score feedback; driver payouts; delivery-fee split; fleet vs independent variants); network **equilibrium equation** across food/inputs/seeds/services; **LOG-1…LOG-5** rows |
| 1.6 | 2026-12-08 | SomaFoodTracking project team | **Generic administration core = SomaNetworkCore kernel.** New **§8** — core module inventory **CORE-1…CORE-15** (identity/access incl. single-registration & SYS ADMIN; membership/billing admin incl. floors governance & engine versioning; master-data admin incl. InputMaterial systems & seed registry & frozen code lists; documents/evidence MinIO WORM; traceability kernel hash chain/CTE/Fabric/verify-chain/recall; market administration; notifications; job monitoring; audit; settings/feature flags; API/portal; AI assistant admin; reporting; export/e-accounting) · specialized module registry (vertical bundles) · composition rules (industry→verticals→plan→modules) · generic→specialized extension pattern (POS kernel/contracts/billing/catalog) · deep module spec fields template |
| 1.7 | 2026-12-08 | SomaFoodTracking project team | **SomaNetworkCore naming architecture + authorization/prediction/AI deepening.** §8.1 product naming table for all **28 verticals** (SomaFoodTracking, SomaRestaurantManager, SomaLogistics, SomaHotelManager, SomaRetailPOS, SomaMarketplace, SomaSeedBank, SomaWork, SomaManufacturing + proposed names) and four architecture rules (products = module bundles; zero vertical logic in kernel; one engine/log/marketplace/assistant; same-codebase feature activation per docs/30) · **§8.3 SpiceDB authorization layer** (relationship schema tenant/RUC·vertical·role·module·resource kinds; RBAC multi-role matrix; check-vs-expand; ZedToken read-your-writes; RUC namespace boundary; checks at API + AI-tool boundary) · **§8.4 prediction modules PRED-1…PRED-7** on Voyant (`voyant.sensor.aggregates`, `voyant.windowed_aggregation.v1`, rollup APIs) · **§8.5 AI agent API + tool registry** (tool contract: SpiceDB check as asking user, acting-for audit, streaming, WhatsApp, photo diagnosis, MinIO-vector RAG, rate limits, idempotency; tool registry table + registration convention) · **DEC-23** codebase-topology (extract SomaNetworkCore package, recommended ⏳ owner) |
| 1.8 | 2026-12-08 | SomaFoodTracking project team | **Scope freeze + approval.** Catalog (§1) marked **FROZEN**; §1.3 freeze rules now in force; specialized modules, network model and SomaNetworkCore specs frozen for implementation baseline. Sections renumbered (+2) on insertion of §7/§8: POS matrix → **§9**, license rules → **§10**, decisions register → **§11**, roadmap → **§12**, approval → **§13**. Execution board: `docs/35_MODULE_WORK_REGISTRATION.md`. Added NET-1…10, CORE-1…15, PRED-1…7, MEM-1…5, BILL-1…5, LOG-1…5 tracking rows |

---

**Scope:** this controlled document is the **scope-of-record and scope-freeze artifact** for
SomaFoodTracking's evolution into a **multi-industry, multi-company platform** (Ecuador,
Odoo-backed finance). It defines (a) the proposed **frozen vertical code catalog, aligned to
the SRI economic-activity sector classification**, covering **every economic sector**;
(b) the **generic capability set every tenant receives regardless of vertical**; (c) the
**cross-vertical reuse model** proving the architecture supports all verticals as plugins on
shared engines; (d) a **full specialized section per vertical** — modules, workflows, POS
applicability, integrations, compliance/traceability, Odoo alignment; (e) the **POS
specialization matrix**; (f) **multi-crop & cannabis license-gate rules**; (g) the **open
decisions** owed to the owner/finance; and (h) the **phased delivery roadmap** in which
**agriculture is Phase 1 implementation** while every other vertical is **specified now and
scheduled later**. **New in v1.2:** the **multi-vertical tenant model** (§1.6 — one company operates 1..N
verticals at once, with cross-vertical users) and the **Soma Market** inter-farm B2B
marketplace (§5) — the network layer connecting farms to demand verticals (restaurant, hotel
F&B, food retail, distribution) with **cross-tenant traceability**, built on the platform's
locked architecture substrate (`docs/30_ARCHITECTURE_AND_RESILIENCE.md`: Kafka events, MinIO
evidence, Fabric anchoring, Odoo fiscal truth).
**No code is authorized by this document** — it is the prerequisite the
owner requires before implementation begins.

**Status legend:** ✅ done & tested · 🔨 building (active) · ⏳ planned (later) ·
📋 spec-only (defined here / in research, not scheduled) · ⛔ blocked (external dependency).
**Honesty rule:** anything not yet built, deployed or confirmed by a qualified specialist is
**not** ✅. No aspirational markers. **Fiscal rule:** Ecuadorian tax statements are recorded
as *questions to be confirmed* (⏳/📋) — this document **never** asserts a tax rule as fact,
and **no CIIU/SRI activity code may be loaded into configuration** until finance verifies it
(§1.1, DEC-9).

**Audience:** Platform Owner, SYS ADMIN designers, finance/tax reviewers (Ecuador), module
architects, vertical implementation teams, auditors.

**Cross-refs:** feature register `docs/28_FEATURES_TO_IMPLEMENT.md` (D1–D10 boundary
decisions) · crop process packs `docs/29_CROP_PROCESS_PACKS.md` · POS specification
`docs/24_POS_SPEC_AND_RFP.md` · HR/labour `docs/27_HR_LABOUR_COMPLIANCE_PACKS.md` ·
GS1 layer `docs/21_GS1_LAYER.md` · compliance `docs/08_COMPLIANCE_MATRIX.md` ·
the architecture & resilience document (Kafka/MinIO/Vault/Fabric/Odoo trust layers) ·
ADR-SFT-007 (POS drives Odoo).

---

## 1. SRI-aligned industry catalog (frozen-code proposal)

The tenant-creation wizard (SYS ADMIN, Phase 2) begins with **vertical selection** — a
**primary vertical plus any number of secondaries (§1.6, multi-vertical tenants)**; the system
then becomes *those verticals' software* — modules, vocabulary, POS profiles, workflows and
reports are vertical-based (owner's example: a restaurant gets a **kitchen POS** and a
**cashier/user POS**, not a generic "POS"), all active simultaneously within one company. The catalog below is structured on
the **SRI's economic-activity classification**, which the SRI applies to every RUC holder.

### 1.1 Classification basis (verified) and code-verification rule

Verified from SRI/INEC published methodology (primary sources, 2026-12-08):

- The SRI catalogs **actividad económica** using **CIIU Rev. 4** (Clasificación Industrial
  Internacional Uniforme, updated to version 4.0 — the SRI notes the update effective
  2015-06-29). Every RUC declares one **primary** and may declare **secondary** activities.
- CIIU Rev. 4 hierarchy: **Sección** (letter A–U) → **División** (2 digits) → Grupo (3) →
  **Clase** (4) → Subclase (5) → **Actividad económica** (6 digits). The 6-digit level is the
  one the SRI catalogs against a taxpayer.
- INEC's *grande sector* aggregation (used in Ecuadorian official statistics): A =
  agriculture/livestock/forestry/fishing · B = mining & quarrying · C = manufacturing ·
  D+E = electricity/gas/water/sanitation · F = construction · G = commerce (incl. motor
  vehicles) · H–S = transport, hospitality, information, finance, real estate, professional,
  education, health, entertainment, other services.

**Code-verification rule (normative):** the section letters (A–U) and the division labels are
structural facts of CIIU Rev. 4. Where a specific **division or 6-digit activity code** is
shown and marked **⏳**, it is *provisional* and must be **verified by the finance owner
against the SRI's current activity catalogue before use** (DEC-9). **This document never
invents an SRI activity code as fact.** ⏳-marked code cells are placeholders in a *proposal*,
not data.

**Verified activity anchors (✅ — checked against official/primary sources, 2026-12-08):**

| CIIU 4.0 activity code | Activity | Used as anchor for |
|---|---|---|
| A0122.01 | Cultivo de bananos / plátanos | `agriculture` — banana pack |
| A0127.01 | Cultivo de café | `agriculture` — coffee pack |
| A0116.03 | Cultivo de lino y cáñamo | `agriculture` — hemp/cannabis vertical (§10) |
| — | Cacao | **UNVERIFIED** — ⏳ for finance verification (DEC-9) |

Any other code in §1.2/§1.4 is ⏳ by definition of this rule.

### 1.2 Master catalog (28 verticals — complete, frozen-code proposal)

Column "SRI sector mapping" = CIIU Rev. 4 Sección/División (⏳ = exact code for finance
verification). "Phase" = roadmap phase of first implementation (§12).

| Code (frozen slug) | Vertical | SRI sector mapping (CIIU Rev. 4) | SRI activity code | Phase | Definition |
|---|---|---|---|---|---|
| `agriculture` | Agriculture & horticulture | Sección A — Agricultura, ganadería, silvicultura y pesca (Div. A01 agriculture/crops; A02 forestry sub-case) | ✅ A0122.01 (bananos/plátanos) · ✅ A0127.01 (café) · ✅ A0116.03 (lino y cáñamo — cannabis/hemp anchor) · cacao ⏳ · per-tenant mix ⏳ | **1** | Farm/crop production: land registry, crop seasons, field operations, harvest, farm-gate sale; banana/coffee/cacao/generic packs; cannabis vertical with license gates |
| `livestock` | Livestock & animal production | Sección A (Div. A01 ganadería; dairy/meat/poultry sub-cases) | ⏳ | 6 | Cattle, dairy, meat, poultry, swine, apiculture: herd/flock registry, breeding, feed, health treatments, milk/meat/egg output lots |
| `aquaculture_fishing` | Fishing & aquaculture | Sección A (Div. A03 — Pesca y acuicultura ✅ label verified) | ⏳ | 6 | Wild catch and aquaculture (shrimp, tilapia, trout): ponds/cages/sites, stocking, feed, water quality, harvest lots, cold-chain dispatch |
| `mining_quarrying` | Mining & quarrying | Sección B — Explotación de minas y canteras (Div. B07 metallic minerals ✅ label verified; B08 non-metallic ⏳; B09 support services ✅ label verified) | ⏳ | 10 | Extraction of minerals and quarry materials: concessions/areas, extraction campaigns, tonnage lots, stockpile, dispatch, environmental monitoring records |
| `oil_gas` | Petroleum & gas | Sección B (Div. extraction of crude petroleum & natural gas ⏳; refining sub-case ⏳) | ⏳ | 10 | Upstream/midstream/downstream petroleum & gas: wells/blocks, production runs, pipeline batches, export lots, safety & environmental records |
| `agri_processing` | Agri-processing (primary transformation) | Sección C — Industrias manufactureras (Div. C10 — Elaboración de productos alimenticios ✅ label verified) | ⏳ (incl. farm-level boundary question — DEC-13) | 5 | Transformation of own/purchased raw agricultural material: cacao fermentery, coffee mill, hulling/drying, packing houses |
| `food_beverage_manufacturing` | Food & beverage manufacturing | Sección C (Div. C10 ✅ label verified; C11 beverages ⏳) | ⏳ | 7 | Industrial food & beverage production: dairy, meats, bakery, beverages, packaged goods — recipes/formulas, batches, quality release, shelf-life |
| `manufacturing_general` | General manufacturing (non-food) | Sección C (Div. C13–C33 range ⏳: textile, chemical, pharmaceutical, plastic, metal, machinery, furniture…) | ⏳ | 7 | Discrete & process manufacturing: BOM/routings, work orders, production floor terminals, QC, serials/batches, maintenance |
| `energy_utilities` | Energy & utilities | Secciones D (electricity, gas, steam ⏳) + E (water, sewerage, waste & sanitation ⏳) | ⏳ | 10 | Generation/distribution of electricity, gas, water supply, sewerage, waste management, renewables: assets, metering, service points, billing events |
| `construction` | Construction | Sección F — Construcción (building / civil works / specialized trades divisions ⏳) | ⏳ | 8 | Buildings & civil works: projects, budgets/valuation, subcontractors, site logs, materials, retention certificates, progress billing |
| `food_retail` | Food retail | Sección G — Comercio al por mayor y al por menor (retail division ⏳) | ⏳ | 4 | Grocery/supermarket/minimarket: lane POS, weighed goods, expiry/FEFO, high-volume receipts, replenishment |
| `retail_general` | General retail (non-food) | Sección G (retail division ⏳) | ⏳ | 7 | Apparel, electronics, hardware, home, pharmacy-counter retail (non-dispensing): lane POS, variants (size/color), serials, warranties, returns |
| `automotive` | Automotive & vehicle services | Sección G (Div. sale & repair of motor vehicles ⏳) | ⏳ | 7 | Vehicle sales, workshops/service bays, parts counter: work orders, labor times, VIN/serial, parts inventory, service history |
| `wholesale_distribution` | Wholesale & distribution | Sección G (wholesale division ⏳) | ⏳ | 5 | Purchase, storage and delivery of goods to hospitality/retail/institutional customers: routes, dispatch, cold chain, claims (widens v1.0 `food_service_distribution` — §1.3) |
| `direct_to_consumer` | Direct-to-consumer commerce | Sección G (retail + e-commerce/mail-order activities ⏳) | ⏳ | 7 | D2C brands, home selling, social/marketplace commerce, subscription boxes, pop-up stores: catalog, order capture, delivery, returns |
| `transport_logistics` | Transport & logistics (freight) | Sección H — Transporte y almacenamiento (road/water/air/warehousing/postal divisions ⏳) | ⏳ | 8 | Freight, 3PL warehousing, courier/last-mile: fleet, routes, waybills, warehouse locations, cold chain, POD |
| `passenger_transport` | Passenger transport | Sección H (passenger road/rail/water transport divisions ⏳) | ⏳ | 8 | Urban/interprovincial passenger transport, taxis, ride-hailing, tour buses: routes, schedules, tickets/manifests, vehicles, drivers |
| `restaurant` | Restaurant & food service | Sección I — Alojamiento y servicios de comida (food-service division ⏳) | ⏳ | 3 | On-premise preparation & sale of food/beverage: kitchen POS (KDS), cashier POS, tables, menu/recipe engineering, farm-to-plate traceability |
| `hotel` | Hotel & lodging | Sección I (accommodation division ⏳) | ⏳ | 4 | Hotels, hostels, resorts, extended stay: properties/rooms, reservations, folios, housekeeping, outlet POS, tourism taxes ⏳ |
| `tourism_services` | Tourism services | Secciones I + N (travel agencies/tour operators division ⏳) | ⏳ | 6 | Tour operators, travel agencies, guides, experience/activity operators: itineraries, packages, bookings, supplier services, passenger manifests |
| `professional_services` | Professional & technical services | Sección M — Actividades profesionales, científicas y técnicas (Div. M69 legal ✅ label verified; accounting/consulting, architecture/engineering, R&D, advertising divisions ⏳) | ⏳ | 9 | Legal, accounting, consulting, engineering, architecture, technical studies: matters/projects, time & materials, deliverables, professional obligations |
| `education` | Education & training | Sección P — Enseñanza (Div. P85 ✅ label verified) | ⏳ | 9 | Schools, academies, universities, tutoring, corporate training: enrollments, courses, cohorts, attendance, grading, tuition billing |
| `health` | Health & human services | Sección Q — Atención de la salud humana y asistencia social (health, residential care, social work divisions ⏳) | ⏳ | 9 | Clinics, hospitals, dental, physiotherapy, labs, veterinary clinics, pharmacies (dispensing sub-case), social care: patients, appointments, clinical records, prescriptions, batch/serial drug traceability |
| `technology` | Technology & information services | Sección J — Información y comunicación (telecom, IT/programming, information services divisions ⏳) | ⏳ | 9 | Software, IT services, SaaS, data centers, digital agencies, media/telecom services: subscriptions, projects, tickets/SLAs, usage metering |
| `financial_insurance` | Financial & insurance services | Sección K — Actividades financieras y de seguros (Div. ⏳) | ⏳ | 10 | Insurance brokers, cooperative/bank **agents**, remittance & payment agents, fintech operators: policies, collections, commissions, client records (operational software only — §4.25, DEC-14) |
| `real_estate` | Real estate | Sección L — Actividades inmobiliarias (Div. L68 ✅ label verified) | ⏳ | 8 | Property development, sales/rental brokerage, property administration, condominium (PH) administration: units, leases, quotas, owner billing |
| `entertainment` | Entertainment, recreation & culture | Sección R — Artes, entretenimiento y recreación (creative arts, museums, gaming, sports/recreation divisions ⏳) | ⏳ | 10 | Cinemas, events, nightlife, gyms/sports clubs, parks, cultural venues: tickets, memberships, events, capacity, concession POS |
| `services` | Other services (generic fallback) | Sección S — Otras actividades de servicios (personal services, repair, laundry, beauty, funeral, etc. divisions ⏳) | ⏳ | 9 | Generic/other service companies: contracts, time & piece work, minimal invoicing via Odoo — the fallback for any activity not covered above |

**Out-of-catalog (explicit):** CIIU Sección O (public administration & defense) — public
entities are not SaaS tenants in scope (possible future via public procurement, DEC-10);
Secciones T (households as employers) and U (extraterritorial organizations) — outside the
platform's economic scope, per their exclusion from national accounts.

### 1.3 Code-set rules (frozen-code proposal)

1. **Rule 0 — change window:** the catalog is in *proposal* state until Phase 0 owner sign-off
   (§12). Changes before the freeze are recorded in the revision history (v1.0 → v1.1 changes:
   `food_service_distribution` widened to `wholesale_distribution`; generic `services` kept as
   fallback; 21 new codes). **After the freeze, rules 1–5 apply without exception.**
2. Codes are **lower_snake_case**, stable, never renamed; renames = new code + deprecation.
3. The catalog is **versioned** (`catalog_version`); a tenant is stamped with the version it
   was created under, so future additions never silently change an existing tenant.
4. Adding a vertical = controlled change (this document's revision history + owner sign-off,
   §13), not a code constant edit in one module.
5. Each tenant maps to **one primary vertical** (DEC-4: secondaries allowed) and its SRI
   economic activity(ies) are recorded per §1.1 with ⏳-verified codes (DEC-9).
6. The code list must remain **alignable** with Odoo's Ecuadorian vertical localization
   (`l10n_ec_*`) — exact mapping is open decision **DEC-1/DEC-2** (§11).

### 1.4 Fiscal notes & SRI document types per vertical

Every cell is **⏳ or 📋**. "Sector regulator" rows name *possible* Ecuadorian authorities
whose registration/permits a tenant of that vertical may need to hold — the platform may
record them as compliance evidence (DEC-12); **no obligation is asserted here**.

| Code | Fiscal notes — Ecuador (all ⏳ — finance confirmation) | Typical SRI document types (⏳/📋 — tax specialist confirms) | Sector regulator / registration notes (⏳ — never asserted as obligation) |
|---|---|---|---|
| `agriculture` | Primary-production activity; IVA treatment of farm-gate sales & input purchases ⏳; withholding regime on input purchases / sales to withholding agents ⏳; electronic accounting ⏳ | 01 factura (seam ✅ live) · 06 guía de remisión (seam ✅) · 07 retención ⏳ · liquidación de compra for smallholder intake 📋 ⏳ | AGROCALIDAD (agro quality/health) ⏳; MAG registrations ⏳; ARCSA if processed-food outputs ⏳ |
| `livestock` | Animal product sales; treatment of live-animal sales vs. meat/dairy products ⏳; input (feed/vet) purchases & withholdings ⏳ | 01 · 06 (animal movement) ⏳ · 07 ⏳ · 04/05 ⏳ | AGROCALIDAD/MAG animal health registrations ⏳; slaughter/transport permits ⏳ |
| `aquaculture_fishing` | Primary production; export share of shrimp/canned fish changes document mix ⏳; frozen-product handling ⏳ | 01 · 06 · export documents 📋 ⏳ · 07 ⏳ | MAG/ARCSA sanitary registries ⏳; fishing permits (authorities ⏳) |
| `mining_quarrying` | Extraction vs. sale-of-goods treatment ⏳; royalty/tribute concepts exist in the sector — **scope ⏳, never assumed**; electronic accounting ⏳ | 01 · 06 (tonnage dispatch) ⏳ · 07 ⏳ | MEM / mining regulator ⏳; environmental licensing ⏳; concession records |
| `oil_gas` | Hydrocarbon-specific taxation exists in Ecuador — **entirely ⏳ (specialist scope)**; export documentation ⏳ | 01 · export & transport documents 📋 ⏳ · 07 ⏳ | MEM / hydrocarbons authority ⏳; ANP concepts ⏳; environmental ⏳ |
| `agri_processing` | Processing may change IVA treatment vs. primary product ⏳; own-farm → own-plant flows (same or related RUC) ⏳; export docs ⏳ | 01 · 04/05 (quality adjustments) ⏳ · 06 · 07 ⏳ | ARCSA/AGROCALIDAD sanitary operating permits ⏳ |
| `food_beverage_manufacturing` | Manufactured-goods IVA ⏳; ICE on specific beverages/tobacco-like goods is a *possible* regime — **scope & rates ⏳**; batch/lot recall economics ⏳ | 01 · 04/05 · 06 · 07 ⏳ | ARCSA sanitary registry (product & operating) ⏳; labeling rules ⏳ |
| `manufacturing_general` | Goods IVA ⏳; import of raw materials & tariff concepts ⏳; free-zone / drawback regimes 📋 ⏳ | 01 · 04/05 · 06 · 07 ⏳ · import docs 📋 ⏳ | Sector-specific (INVIMA-equivalent = ARCSA for pharma/med-devices ⏳; environmental ⏳) |
| `energy_utilities` | Regulated-tariff services; billing periodicity & IVA treatment of utilities ⏳; government-supplied public-sector invoicing rules ⏳ | 01 (utility bill equivalent 📋 ⏳) · 04/05 · 07 ⏳ | Sector regulator (energy/water) ⏳; concession records |
| `construction` | Construction contracts have historically carried special tax treatment in Ecuador — **confirm scope ⏳ (do not assume)**; progress billing vs. contract valuation ⏳; retentions on construction payments ⏳ | 01 · 07 (retentions) ⏳ · 04/05 ⏳ | Municipal works permits ⏳; contractor registrations ⏳ |
| `food_retail` | Retail IVA ⏳; consumer-document rules (when factura vs. consumer receipt) 📋 ⏳; weighed-item rounding on receipts ⏳ | 01 · 04/05 · 06 (inbound) · 07 ⏳ · consumer receipt variant 📋 ⏳ | ARCSA/AGROCALIDAD handling rules for perishables ⏳ |
| `retail_general` | Goods IVA ⏳; warranty/return fiscal treatment ⏳; electronics/serials reporting 📋 ⏳ | 01 · 04/05 (returns) · 06 · 07 ⏳ | Product-specific (ARCSA for cosmetics/health-adjacent goods ⏳) |
| `automotive` | Vehicle sales vs. labor/parts split on documents ⏳; special vehicle-related levies 📋 ⏳ (existence/scope ⏳) | 01 (parts/service) · 01 vehicle sale 📋 ⏳ · 04/05 · 07 ⏳ | ANT vehicle registrations ⏳; workshop operating permits ⏳ |
| `wholesale_distribution` | Wholesale IVA & withholding-agent status ⏳; goods-in-transit document obligations ⏳; credit notes for returns/claims ⏳ | 01 · 06 (dispatch — seam ✅) · 04 (returns) · 07 ⏳ | Transport/warehousing permits ⏳; sanitary handling where food ⏳ |
| `direct_to_consumer` | Distance-sale receipt rules ⏳; delivery-time fiscal document emission point ⏳; marketplace-as-agent vs. principal question 📋 ⏳ | 01 · 04/05 (returns) · 06 ⏳ | Consumer-protection rules ⏳; e-commerce registration concepts ⏳ |
| `transport_logistics` | Transport services are named in SRI general-regime materials (services rendered) — **treatment & rates ⏳**; waybill vs. invoice relationship ⏳ | 01 (freight service) · 06 (goods movement) · 07 ⏳ | ANT operating cards/permits ⏳; dangerous-goods rules ⏳ |
| `passenger_transport` | Passenger-ticket document treatment ⏳ (taxi exclusions appear in regime texts — confirm ⏳); multi-ticket sales ⏳ | ticket/transport receipts 📋 ⏳ · 01 ⏳ · 07 ⏳ | ANT route/operating permits ⏳ |
| `restaurant` | IVA on food & beverage sales ⏳; **ICE** may apply to restaurant/tourism services — scope & rates ⏳; tips & service charges ⏳; electronic accounting ⏳ | 01 (POS sale — seam ✅) · 04/05 ⏳ · 06 (inbound) · 07 ⏳ | Municipal operating patent ⏳; ARCSA food-handling permits ⏳ |
| `hotel` | **ICE / tourism levies** on lodging — applicability, base & rates ⏳; accommodation vs. bundled services ⏳; multi-establishment (estab/ptoEmi) ⏳ | 01 · 04/05 · 07 ⏳ · guest-folio ↔ fiscal mapping 📋 ⏳ | Tourism authority registration ⏳; municipal patent ⏳ |
| `tourism_services` | Agency/intermediation vs. principal billing (net vs. gross) 📋 ⏳; package-tour taxation ⏳ | 01 · 04/05 · 07 ⏳ · supplier vouchers 📋 ⏳ | Tourism authority registry ⏳ |
| `professional_services` | Professional services & mandates appear in SRI general-regime materials — **withholding treatment ⏳**; retención en la fuente on services is a classic regime — **confirm, do not assume** | 01 · 07 ⏳ · professional receipts 📋 ⏳ | Professional guild/registration bodies ⏳ |
| `education` | Tuition & educational-service treatment ⏳ (possible exempt/special categories — **scope ⏳**); related-sale (books/uniforms) split ⏳ | 01 / educational receipts 📋 ⏳ · 04/05 ⏳ · 07 ⏳ | MEN/SENESCYT registrations ⏳ |
| `health` | Health-service treatment ⏳ (possible special categories — **scope ⏳**); dispensing of medicines vs. professional fee ⏳ | 01 / health-service receipts 📋 ⏳ · 04/05 ⏳ · 07 ⏳ | MSP (health) registrations ⏳; ARCSA medicine/medical-device registry ⏳; veterinary body ⏳ |
| `technology` | SaaS/IT service treatment ⏳; digital-service rules (incl. any foreign-provider concepts) 📋 ⏳; software licensing ⏳ | 01 · 07 ⏳ · 04/05 ⏳ | Telecom/ARCONTEL-type registrations where telecom ⏳; data protection (SFT-09) |
| `financial_insurance` | Financial/insurance services carry sector-specific taxation — **entirely ⏳ (specialist scope)**; commission vs. principal revenue ⏳ | 01 · sector-specific receipts 📋 ⏳ · 07 ⏳ | Superintendencia de Bancos / SEPS-type supervision ⏳; **operational-software boundary = DEC-14** |
| `real_estate` | Rental income treatment ⏳; brokerage commissions ⏳; condo quota (alícuota) invoicing ⏳; sale-of-property document concepts 📋 ⏳ | 01 (rents/services) · 07 ⏳ · property-sale docs 📋 ⏳ | Condominium (PH) law records ⏳; municipal valuations ⏳ |
| `entertainment` | Ticket/facility-rental treatment ⏳; **ICE on entertainment/spectacles** is a *possible* regime — **scope & rates ⏳**; membership billing ⏳ | 01 / tickets 📋 ⏳ · 04/05 (refunds) ⏳ · 07 ⏳ | Municipal event permits ⏳; gaming authority where applicable ⏳ |
| `services` | Service invoicing & withholdings ⏳ (see `professional_services`); small-taxpayer concepts (e.g. simplified regimes) exist in Ecuador — **applicability ⏳** | 01 · 07 ⏳ · other receipts 📋 ⏳ | Activity-specific ⏳ |

### 1.5 Fiscal-accuracy disclaimer (normative)

Every fiscal cell above is **⏳ or 📋** — **no tax rate, base, exemption, threshold, regime or
registration obligation is stated as fact anywhere in this document.** The only SRI mechanics
asserted as real are those already live in the Odoo seam (factura 01 → **clave de acceso**,
guía de remisión 06, retención 07 — see `docs/integration/ODOO_FINANCE_POS_CONTRACT.md`):
those are *system behavior*, not *tax advice*. A qualified Ecuadorian tax specialist and the
platform's finance owner must confirm each ⏳ cell before it becomes configuration (DEC-3),
and must verify every ⏳ CIIU/SRI activity code (DEC-9).

### 1.6 Tenant model: one tenant, 1..N verticals (multi-vertical by design)

**The model (v1.2 upgrade):** a tenant = one company (RUC) operating **one primary vertical
plus any number of secondary verticals, simultaneously, in one tenant**. Example (owner's):
a company runs a **full farm (`agriculture`) AND a restaurant (`restaurant`)** — both module
sets are active at once, and **one user can work across both** (harvest in the morning,
cashier in the evening). The system is *these verticals' software* at the same time, not one
vertical's software with add-ons.

| Concept | Rule |
|---|---|
| Tenant identity | One company = one RUC = one tenant. SRI activities (primary/secondary) map to the activated verticals (DEC-9) |
| Vertical activation | 1 primary + 0..N secondaries from the catalog (§1.2). Activation/deactivation after creation = **audited settings change**, never a re-provisioning |
| Module sets | The tenant's active modules = **union** of the activated verticals' module sets (§4). Shared engines (§3) are never duplicated — one POS engine, one chain, one registry |
| Cross-vertical users | A user belongs to the **tenant**, not to a vertical; authorization = **(vertical scope × role × module)**. E.g. `worker` in `agriculture` + `cashier-preset` in `restaurant`; each action is checked against its vertical's scope (DEC-21) |
| Master data | **Shared by default** within a tenant: one People registry, one Customer/Supplier registry, one Product registry — the farm's vegetables *are* the restaurant's ingredients. Vertical-specific records (menu items, rooms, stages) reference the shared registry (DEC-22) |
| Event chain | **One hash chain per tenant**; every event carries its vertical as a dimension. Cross-vertical flows (own farm → own kitchen) are internal transfers *inside* the chain — no market transaction needed |
| POS profiles | Multiple POS profiles can be enabled per tenant (§9); terminals/outlets are assigned per profile (farm-gate terminal, cashier, KDS) |
| Reporting | Per-vertical views plus consolidated tenant views (financial truth consolidated in Odoo — one RUC) |
| Settings | Tenant-level settings (jurisdiction, finance, users) + per-vertical settings (venues, packs, thresholds); all audited |
| Wizard order (Phase 2) | RUC verification → **primary vertical** → secondaries → module derivation (union) → per-vertical role templates → users & credential delivery (DEC-6) |
| Soma Market | Multi-vertical tenants can be **seller and buyer at once**; self-trade between own verticals = internal transfer, not a market transaction (§5.1) |

**Consequences:** (a) verticals are activation flags over shared engines, so N verticals in
one tenant cost no extra infrastructure; (b) cross-vertical traceability is native — the
farm-to-restaurant flow of *one's own* produce is just events in one chain; (c) permission
design must be vertical-scoped from day one (DEC-21); (d) the SRI primary/secondary activity
declaration maps naturally onto primary/secondary verticals (DEC-9).

**Cross-references:** wizard & provisioning (DEC-6) · primary/secondary rules (DEC-4) ·
cross-vertical users (DEC-21) · shared vs separate master data (DEC-22) · market self-trade
rule (§5.1).

---

## 2. GENERIC capability matrix (every tenant, all verticals)

These capabilities are **vertical-independent**: every tenant receives them the moment it is
provisioned, regardless of the §1 code selected. Vertical selection (§4) only *adds* modules
on top of this layer.

| Capability | Applies to all? | Today | Notes |
|---|---|---|---|
| Identity & RBAC + SYS ADMIN multi-company | ✅ all | ✅ / ⏳ | Roles owner/manager/worker with permission gates (`can_manage`/`can_log`) ✅; platform-admin owner bypass ✅. **SYS ADMIN multi-company console** (grouping tenants by economic group, cross-tenant user directory) ⏳ — Phase 2 |
| User provisioning + credential delivery | ✅ all | ⏳ | Per-tenant user creation, invitation/credential delivery (email/portal), role assignment, deactivation. Today users are managed as farm memberships (✅ partial); self-service provisioning wizard ⏳ Phase 2 |
| Master-data registry | ✅ all | ✅ | Organizations (RUC via **live SRI lookup** ✅), people, sites/facilities, resources, sensors, typed area map — with full CRUD + soft-delete + audit (SFT-23, SFT-28 WS2). Vertical master data (menu items, rooms, lanes, machines, courses) extends this registry, never forks it |
| AI assistant (read + act, permission-bound, audited) | ✅ all | 🔨 | `apps/ai` seam + Agent Zero concept (ADR-SFT-006) exist; every assistant action runs under the calling user's RBAC and lands in the audit log. Read answers over tenant data 🔨; **act** operations ⏳ with per-action permission binding |
| Audit log | ✅ all | ✅ | Who/what/when/before/after/reason on mutations; tenant-scoped. Vertical modules inherit it — no module may write outside it |
| Document / evidence store (MinIO, WORM object-lock) | ✅ all | ⏳ | Certificates, COAs, RIDE/factura PDFs, contracts, permits, photos as immutable evidence. Stack is **locked** in the architecture & resilience document; deployment + retention policy ⏳. Hash-of-file recorded in the event log 🔨 (evidence binding) |
| Event backbone (Kafka) + hash-chained event log + blockchain anchoring | ✅ all | ✅ / ⏳ | Hash-chained traceability events (per-tenant chain) ✅ tested. Kafka as ordered tenant-keyed backbone ⏳ (production topology; dev runs direct persistence). Fabric/FoodTraze Merkle anchoring ⏳ (spec'd in the architecture & resilience document; local FoodTraze network exists) |
| Odoo finance seam (company/RUC truth; invoice → clave de acceso) | ✅ all | ✅ / 🔨 | Company/fiscal truth = Odoo (D1/D10). Live RUC/SRI lookup ✅; bridge ingest ✅; **write path** (create/post invoice → clave de acceso) 🔨; POS hand-off ⛔ pending R-SFT-POS-06 (§9) |
| Notifications / email | ✅ all | ⏳ | Transactional notifications (user invited, threshold breached, stage due, order ready, invoice authorized). Channel config + templates per tenant ⏳ |
| Settings (tenant-scoped, audited, module-toggling) | ✅ all | 🔨 | Settings panel + jurisdiction + SFT-native vs Odoo-sourced toggles 🔨 (SEC-3/SEC-4). Extends to vertical module toggles in Phase 2 |
| API / portal | ✅ all | ✅ / 🔨 | Django REST API + console portal ✅; public/tenant portal & external-API keys 🔨 (SFT-07). All endpoints tenant-scoped by RUC ✅ |
| TypeScript mobile (PWA) | ✅ all | 🔨 | `soma-ts/` web PWA client for field/worker use ✅ structure / 🔨 parity with console (Flutter removed — DEC-L24; iOS/Android exports later from the same TS base). Vertical POS clients are separate surfaces (§9), sharing the same API and domain engines |

**Generic-layer rules:**
- No vertical module (§4) may duplicate a generic capability — it **extends** it (e.g. a menu
  item, a hotel room, a machine and a course are all master-data records, not parallel catalogs).
- Every generic capability is **tenant-scoped by RUC**; SYS ADMIN multi-company is a *grouping
  view*, never a data-leak across tenants (SEC-2).
- The event/hash/evidence trio is the platform's integrity backbone: any module that records
  a safety-, legally- or financially-relevant fact **must** emit into the chain (SFT-06, SFT-29).

---

## 3. Cross-vertical reuse table (generic engines vs vertical plugins)

This table is the architectural proof that **28 verticals are sustainable**: a vertical is a
**configuration package** — module set + vocabularies + packs + POS profiles + report set —
bound onto **shared engines**, never a fork. "Model" column: **G** = generic (industry-blind),
**G+P** = generic engine + vertical plugin (data/presets, not code).

| # | Shared engine (generic) | Reused unchanged by | Vertical-specific extension (the plugin) | Model |
|---|---|---|---|---|
| R1 | Identity, RBAC & tenant scoping (RUC) + audit | All 28 | Role presets (cashier, chef, nurse, dispatcher, pilot, foreman…) mapping onto owner/manager/worker | G+P |
| R2 | Master-data registry (CRUD, soft-delete, audit) | All 28 | Vertical record types: menu item, room, machine, course, policy, well, property unit… | G+P |
| R3 | Event backbone + hash chain + anchoring | All 28 | Vertical event vocabularies (stage records, production runs, clinical encounters, dispatches) — **one chain per tenant** | G+P |
| R4 | Evidence store (MinIO WORM + hash binding) | All 28 | Evidence types: COA, RIDE/factura, permit, POD, contract, diploma, work order | G+P |
| R5 | Odoo finance seam (company/RUC truth → invoice → clave de acceso) | All 28 | Document mix & fiscal configuration per vertical (DEC-3); never new tax logic in SMT | G+config |
| R6 | POS domain engine (FIFO allocation, atomic sales, payments) | agriculture, restaurant, hotel, food_retail, retail_general, automotive, wholesale_distribution, direct_to_consumer, entertainment | POS profiles & surfaces (§9): KDS, lanes, farm-gate, floor terminal, workshop counter, mobile | G+P |
| R7 | Process-pack & stage-schedule engine (ordered stage catalogs, control parameters) | agriculture, livestock, aquaculture_fishing, agri_processing, food_beverage_manufacturing, manufacturing_general, cannabis vertical | Packs are **data** (`*_` stage keys, timing rules) — e.g. banana/coffee/cacao `ban_*`/`cof_*`/`cac_*`, hemp `hmp_*`, cannabis `can_*` | G+P |
| R8 | Lab / analyte (LIMS) engine (panels, analyte rows, COA, chain-of-custody) | agriculture, food_beverage_manufacturing, aquaculture_fishing, health, cannabis, mining (assays) | Panel packs (e.g. 12-analyte food panel), limits & pass/fail per jurisdiction ⏳ | G+P |
| R9 | GIS / map engine (typed areas, geometry, geodesic area) | agriculture, livestock, aquaculture_fishing, mining_quarrying, oil_gas, construction, real_estate, energy_utilities | Area-type catalogs (pond, block, concession, well pad, site, unit) + colour/icon sets | G+P |
| R10 | Sensor & Voyant seam (registry, metric catalog, thresholds/alerts) | agriculture, aquaculture_fishing, cold-chain verticals, energy_utilities, health, food_beverage_manufacturing | Metric packs (soil, water quality, tank temperature, cold room, metering) | G+P |
| R11 | HR / workforce engine (people, contracts, hours, destajo, compliance packs) | All labour-bearing verticals (all except pure holding/asset plays) | Engagement presets: piece-rate (harvest), shift (retail/hospitality), per-visit (health/services), per-delivery (transport) | G+P |
| R12 | Scheduling & booking engine (calendars, reservations, appointments) | restaurant, hotel, tourism_services, education, health, entertainment, professional_services, automotive (bay scheduling) | Resource types & rules: tables, rooms, tutors, seats, ORs, service bays, guides | G+P |
| R13 | Billing / time & expense engine (time & materials, milestones) | professional_services, technology, construction, services, automotive (labour times), health (per-procedure) | Rate cards, contract types, retentions (construction ⏳), subscription plans | G+P |
| R14 | Notification engine (templates, channels) | All 28 | Vertical trigger catalog (order ready, stage due, expiry alert, appointment reminder, retention certificate due) | G+config |
| R15 | AI assistant (permission-bound read + act, audited) | All 28 | Vertical vocabularies & skills ("add a harvest", "open a table", "start a work order") | G+P |
| R16 | Settings & module toggles (tenant-scoped, audited) | All 28 | Vertical module sets derived from the catalog code (Phase 2 wizard) | G+derivation |
| R17 | **Marketplace engine (Soma Market, §5)** — listings, matching, inter-tenant orders, trust | Supply: agriculture, livestock, aquaculture_fishing, agri_processing · Demand: restaurant, hotel, food_retail, wholesale_distribution, direct_to_consumer, food_beverage_manufacturing | Listing attributes per product group; ranking weights per buyer (§5.3); market role presets (`market.sell`/`market.buy`/`market.logistics`) | G+P |

**Consequences (architectural commitments):**
1. A new vertical is delivered as **data + presets + screens**, not a new backend — the engines
   above are frozen interfaces (aligned with the architecture & resilience document's layering).
2. Multi-vertical tenants (DEC-4) are cheap: extra plugin packs on the same engines, same chain.
3. Vertical packs are shareable across codes where the operations match (DEC-11): restaurant
   ↔ hotel outlets ↔ entertainment F&B; food_retail ↔ retail_general ↔ direct_to_consumer;
   agri_processing ↔ food_beverage_manufacturing ↔ manufacturing_general (production core).
4. Any proposed vertical-specific *engine* is a design smell and must be justified in an ADR.

---

## 4. Specialized vertical matrices (one section per catalog code)

Section template (identical for all 28 verticals): **Definition & scope** · **Modules**
(Today · Priority · Notes) · **Defining workflows** · **POS applicability** · **Integrations** ·
**Compliance & traceability requirements** · **Odoo-side alignment** · **Dependencies on
generic platform**. Priority: P1 = required for vertical launch · P2 = first follow-up ·
P3 = later. Status markers per legend; unimplemented verticals are honestly ⏳/📋 with the
shared engines they reuse marked where relevant.

**Market linkage (v1.2):** supply verticals (`agriculture` §4.1, `livestock` §4.2,
`aquaculture_fishing` §4.3, `agri_processing` §4.6) sell network produce through **Soma
Market (§5)**; demand verticals (`restaurant` §4.18, `hotel` §4.19, `food_retail` §4.11,
`wholesale_distribution` §4.14, `direct_to_consumer` §4.15, `food_beverage_manufacturing`
§4.7) **purchase inventory from the active farms** through the same market — ranking by
proximity/quality/price (§5.3), with the lot chain crossing tenants (§5.5). Multi-vertical
tenants (§1.6) may be on both sides at once.

### 4.1 `agriculture` — Agriculture & horticulture (Phase 1)

**Definition & scope.** Farm/crop production on registered land: land/map registry, crop
seasons driven by process packs, field operations, harvest, farm-gate sale; includes the
cannabis vertical (§10) under license gates and forestry as a sub-case (A02 ⏳).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Land & map registry (sectors, parcels, typed areas) | ✅ | P1 | Typed colour-coded Leaflet map, geometry draw/edit, geodesic hectares, AreaType catalogue (10 types), full CRUD + audit (SFT-28 WS2) |
| Crop packs & stage schedules — banana / coffee / cacao / generic | ✅ | P1 | Data-driven process packs (banana 16 / coffee 21 / cacao 17 stages + `generic_pack()`), dated stage schedules, control parameters; every stage writes real CTE events (SFT-29, FR-SFT-140…147). SRI anchors A0122.01 / A0127.01 ✅ (§1.1) |
| Cannabis vertical — hemp / medicinal / adult-use segments | 📋 | P2 | `hmp_*` / `can_*` chains researched (cannabis chains research 2026-12-08); **AM 003-2025 seven-license catalog + capability gates — §10**; THC thresholds configurable |
| Harvest (records, yield, lot creation) | ✅ | P1 | Harvest stages in packs; harvest → lot → FIFO inventory (POS engine allocates from lots ✅) |
| Inputs & JADAM / organic input practice | ⏳ | P2 | Input application events (`input_application` CTE class ✅ schema); input catalogue, dose records, JADAM/organic practice presets ⏳ |
| Irrigation | ⏳ | P2 | FAO Penman-Monteith ETo + soil-moisture balance analytics (AGRO-3); irrigation-event capture ⏳ |
| Pest & disease | ⏳ | P2 | Scouting observations + rules/threshold risk engine (AGRO-2/AGRO-7); spray-window weather (AGRO-1) ⏳ |
| Labour / contracts | 🔨 | P1 | Workforce in SFT (employee / occasional / hourly), contracts, hours & destajo, Ecuador compliance pack (SFT-27, WS4) |
| Lab / LIMS (12-analyte contract) | ⏳ | P2 | Analyte rows + COA evidence binding designed (cannabis regulation & lab research: panels, ISO/IEC 17025 chain-of-custody); 12-analyte panel, sampling plan, gates ⏳ |
| Cold chain | 🔨 | P1 | Cooling CTE class ✅ (REQ-13); sensor ingest + Voyant windowed aggregates 🔨 |
| EUDR / traceability & geolocation evidence | ⏳ / 📋 | P2 | Plot geometry & origin geo-KDEs ✅; EUDR DDS format & scope `[VERIFY]` (CM-SFT-06) 📋 — **legal confirmation required** |
| Weather & agrometeorology | ⏳ | P2 | GDD, chilling hours, THI heat-stress, forecast (AGRO-1) |
| Crop rotation & season planning | ⏳ | P3 | Planning board over crops/sectors/seasons (AGRO-4) |
| Compliance report suite (GlobalG.A.P., organic, field notebook) | ⏳ | P2 | "Collect once, use many" (AGRO-5); pack control parameters feed it |
| Agronomy interop export (OCSM/GS1/JSON-LD) | ⏳ | P3 | AGRO-6; GS1 layer per `docs/21` |
| Recall / genealogy | ✅ | P1 | Lot genealogy & recall queries over the hash-chained event log (existing core) |
| Waste / destruction records | ⏳ | P2 | **Gap: no `destruction` CTE type exists yet (CAN-F3, gap-to-build)**; `reconciliation` event exists; crop waste records pending the new type |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-A1 | Land & season setup | Create organization (RUC via live SRI lookup) → sectors/parcels on typed map → crop system(s) (multi-crop, §10) → season |
| WF-A2 | Pack instantiation & stage recording | Instantiate pack on season → dated stage schedule → workers record stage observations vs control parameters → CTE event per record |
| WF-A3 | Input application | Select input (catalog) → dose/rate → target parcel → `input_application` event + actor role; organic/JADAM presets flag practice |
| WF-A4 | Harvest → lot | Harvest stage record → quantity/quality → new production lot (TLC assignment) → FIFO inventory |
| WF-A5 | Farm-gate sale | POS sale of lots (FIFO allocation ✅) → payment (cash/card/transfer/wallet) → Odoo `create_invoice`/`post_invoice` → **clave de acceso** on receipt 🔨/⛔ (R-SFT-POS-06) |
| WF-A6 | Lab sampling & COA | Sampling plan → chain-of-custody → lab results (analyte rows) → COA PDF to WORM → pass/fail gate on lot |
| WF-A7 | Recall / genealogy | Query lot → upstream inputs/parcels/stages + downstream sales → recall set + evidence export |
| WF-A8 | Gated cannabis cycle (§10) | License check at command layer → planting/cultivation events only under Lic. 2/3/4 → processing under Lic. 5 → acquisition/resale under Lic. 7 — **no transport license exists (gap note, §10)** |

**POS applicability.** Farm-gate POS (§9 column 1): sales of lots over the counter at the
farm, markets/fairs (offline mode relevant P2), comprobante capture for payment reconciliation.

**Integrations**

| Integration | Purpose | Status |
|---|---|---|
| Odoo `l10n_ec.agro.plot` / `agro.cycle` | Farm ↔ plot (1:N) and crop-cycle truth | ✅ contract live (`docs/integration/ODOO_FINANCE_POS_CONTRACT.md`) |
| Voyant (sensor system of record) | Weather/soil telemetry, thresholds & alerts | 🔨 (metric-key mapping; 4 codes blocked on Voyant operators) |
| SRI RUC lookup (via Odoo) | Organization identity validation | ✅ live |
| FoodTraze / Fabric anchoring | Tamper-evidence for the event chain | ⏳ (production topology) |
| GS1 layer | GTIN/lot trade-item identity | 🔨 (`docs/21`) |
| Soma Market (§5) | Seller listing of produce for the network; orders from demand verticals | ⏳ Phase 3.5 (MT-1…MT-9) |

**Compliance & traceability.** ISO 22000 §8.5/§8.9 & ISO 22005 (stage→CTE binding) ✅ design ·
FSMA-204 CTE/KDE sets applied **voluntarily** (banana/coffee/cacao outside FTL — SFT-29 note) ·
GlobalG.A.P. IFA records mapped to pack parameters ⏳ · EUDR `[VERIFY]` · ARCSA/AGROCALIDAD
obligations ⏳ · cannabis: AM 003-2025 licensing (§10) + lab panels ⏳.

**Odoo-side alignment.** Facility→`agro.plot`, Crop→`agro.cycle` (D10) · harvest → inventory
· input purchases → cost (§6.5 of the Odoo contract) · farm-gate sale → factura 01 + guía 06
where dispatched · retention 07 when applicable ⏳.

**Dependencies on generic platform:** master-data registry · hash-chained event log + WORM
evidence · Odoo finance seam · RBAC (`can_manage`/`can_log`) · settings (jurisdiction, packs,
HR) · sensor seam · AI assistant (field Q&A) 🔨.

### 4.2 `livestock` — Livestock & animal production (Phase 6)

**Definition & scope.** Cattle, dairy, meat, poultry, swine and apiculture: animals/groups as
first-class identities, breeding, feed, veterinary treatments with withdrawal periods, output
lots (milk, meat, eggs, honey), pasture land on the shared map.

| Module | Today | Priority | Notes |
|---|---|---|---|
| Herd / flock registry (individual & group identity) | ⏳ | P1 | Animal ID/tag, group lots, species/breed, birth/weights; identity model reuses master-data registry |
| Breeding & lineage | ⏳ | P2 | Mating/birth events, lineage graph (genealogy engine reuse), calving/lambing records |
| Feed & rations | ⏳ | P2 | Ration recipes (BOM engine reuse), feed lots, consumption per group, FCR |
| Veterinary health & treatments | ⏳ | P1 | Treatment events (drug, dose, animal/group), **withdrawal-period hold on output lots**, vet identity |
| Milk collection & cooling | ⏳ | P1 | Milking runs → milk-meter quantities → cooling-tank lot + temperature telemetry (sensor seam) |
| Output lots (milk/meat/eggs/honey) | ⏳ | P1 | Lot creation at collection/slaughter-lay/harvest; FIFO allocation reuse |
| Pasture & grazing land | ⏳ | P2 | Paddocks as typed map areas; rotation schedules (stage engine) |
| Slaughter / processing hand-off | ⏳ | P2 | Hand-off lots to `agri_processing`/`food_beverage_manufacturing` tenants or external plant; carcass/cooling chain |
| Welfare & inspection records | 📋 | P3 | Structured welfare observations; inspection evidence to WORM |
| Inventory & reconciliation | ⏳ | P2 | Head-count/milk-tank reconciliations via existing `reconciliation` event type |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-L1 | Animal/group registration | Tag ID, breed, birth/origin, placement in herd/paddock → identity + map link |
| WF-L2 | Breeding & birth | Mating/birth event → offspring identity + lineage → weight tracking |
| WF-L3 | Treatment & withdrawal hold | Treatment event → auto hold on output lots → release only after withdrawal period (audited) |
| WF-L4 | Milk run | Milking → meter quantity → cooling tank lot + temperature check → daily reconciliation |
| WF-L5 | Sale / dispatch | Lot allocation (FIFO) → weighing → guía 06 dispatch → Odoo invoice → clave de acceso |
| WF-L6 | Slaughter hand-off | Select animals → dispatch to plant → received weight vs live weight → genealogy continuity |

**POS applicability.** Farm-gate/dairy-shop POS reusing the POS engine (milk, eggs, honey by
weight — scale support ⏳, §9); cold-chain on dispatch.

**Integrations.** Odoo (inventory/invoice) · Voyant (tank/ambient temperature) · scales/milk
meters (device adapters ⏳) · sensor seam · GS1 lot identity.

**Compliance & traceability.** Animal health & movement records (MAG/AGROCALIDAD obligations
⏳) · food-safety traceability for raw milk/meat (ISO 22005 one-up/one-down) ⏳ · treatment &
withdrawal records as compliance evidence (WORM) · drug/vet-supply handling ⏳.

**Odoo-side alignment.** Animals/groups = SMT master data; product lots & inventory in Odoo
(D1) · sale documents via `create_invoice`/`post_invoice` · purchase of feed/vet inputs with
withholding treatment ⏳ (DEC-3).

**Dependencies on generic platform:** master-data registry (identities) · genealogy/trace
engine · event chain + evidence · POS engine · sensor seam · HR (workers, milkers) · settings.

### 4.3 `aquaculture_fishing` — Fishing & aquaculture (Phase 6)

**Definition & scope.** Wild catch (vessels, catch logs) and aquaculture (shrimp, tilapia,
trout): sites (ponds/cages), stocking, feed, water quality, treatments, harvest lots, chilling
and export dispatch. Ecuador shrimp export is a major use case (export docs 📋 ⏳).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Site registry (ponds, cages, vessels, hatcheries) | ⏳ | P1 | Sites as typed map areas; vessel registry (name, permit refs ⏳) |
| Stocking events | ⏳ | P1 | Seed/PL source lots (supplier, quantity, genetic line), density per pond/cage |
| Feed & FCR | ⏳ | P2 | Feed lots, feeding schedules, biomass sampling, feed-conversion ratio |
| Water quality monitoring | ⏳ | P1 | DO, pH, salinity, temperature — sensor seam + Voyant aggregates; threshold alerts |
| Health & treatments | ⏳ | P2 | Disease observations, treatments, withdrawal holds (engine reuse) |
| Harvest lots | ⏳ | P1 | Harvest events → production lots → ice/chilling immediately (cold-chain CTE) |
| Catch logs (vessels) | 📋 | P3 | E-logbook: trip, effort, catch by species, landing site — for wild catch only |
| Chilling & cold-chain dispatch | ⏳ | P1 | Ice slurry/temperature records; dispatch with guía 06 / export docs 📋 ⏳ |
| Processing hand-off | ⏳ | P2 | Hand-off to freezing/peeling plants (`food_beverage_manufacturing`) with lot continuity |
| Growth & survival sampling | ⏳ | P2 | Periodic sampling → biomass estimate → feeding adjustment |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-Q1 | Pond/site preparation & stocking | Prepare pond → water parameters → stocking event from seed lot → density record |
| WF-Q2 | Grow-out cycle | Feeding schedule + consumption → growth/survival sampling → biomass estimate → interventions |
| WF-Q3 | Water-quality monitoring | Sensor streams (Voyant) → thresholds/alerts → corrective actions recorded as events |
| WF-Q4 | Harvest → chilled lot | Harvest event → weight/grade → immediate chilling record → production lot |
| WF-Q5 | Dispatch / export | Lot allocation → packing → guía 06 (national) / export documents 📋 ⏳ → receiver acceptance (`receiving` CTE) |
| WF-Q6 | Trip landing (wild catch) | Vessel trip → catch log → landing → lot creation → chain-of-custody to buyer |

**POS applicability.** Farm-gate/plant-gate POS for direct sales (POS engine reuse); scales
for box weights; cold-chain mandatory on dispatch.

**Integrations.** Voyant (water quality — primary telemetry consumer) · Odoo (inventory,
export invoices) · scales (device adapter ⏳) · sensor seam · GS1 lot identity.

**Compliance & traceability.** Aquaculture/fishing permits & catch documentation (authority
⏳) · sanitary handling (ARCSA/AGROCALIDAD ⏳) · export catch/health certificates 📋 ⏳ ·
cold-chain evidence (WORM temperature reports) · ISO 22005 lot continuity harvest→buyer.

**Odoo-side alignment.** Lots & inventory in Odoo; sales/export invoices via the seam;
feed/input purchases & withholdings ⏳ (DEC-3); export document set 📋 ⏳.

**Dependencies on generic platform:** master-data registry · GIS map (sites) · sensor seam ·
event chain + evidence · POS engine · HR (crews) · settings (species, thresholds).

### 4.4 `mining_quarrying` — Mining & quarrying (Phase 10)

**Definition & scope.** Extraction of metallic/non-metallic minerals and quarry materials:
concessions/areas, extraction campaigns, tonnage lots, stockpile management, dispatch, and
environmental/safety monitoring records. Operational traceability (material origin & tonnage),
not food traceability (DEC-15).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Concession & extraction-area registry | ⏳ | P1 | Concession polygons on the typed map (GIS reuse); permit references & expiry (WORM evidence) |
| Extraction campaigns / work orders | ⏳ | P1 | Campaign plans per pit/face; daily extraction logs (equipment, hours, crew) |
| Tonnage lots & assays | ⏳ | P1 | Weighbridge lots; assay results via LIMS engine (grade, moisture, contaminants) |
| Stockpile & inventory | ⏳ | P1 | Stockpile locations, movements, reconciliation (existing `reconciliation` event) |
| Dispatch & transport | ⏳ | P1 | Waybill/tonnage dispatch → guía 06 concept ⏳ (transport document rules for minerals ⏳) |
| Equipment & maintenance | 📋 | P3 | Machine hours, maintenance events (manufacturing maintenance engine reuse) |
| Environmental monitoring | ⏳ | P2 | Water/dust/noise readings (sensor seam), inspection records to WORM |
| Safety & incidents | ⏳ | P2 | Shift safety records, incident events (audited), corrective actions |
| Worker certification tracking | ⏳ | P2 | Competency/induction certificates with expiry alerts (HR engine reuse) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-M1 | Campaign planning | Concession area → campaign → equipment/crew plan → budget link (project costing, construction engine reuse) |
| WF-M2 | Extraction logging | Daily log → tonnage → stockpile movement event |
| WF-M3 | Assay & grade control | Sample → LIMS panel → grade result → lot classification → re-route (blend/stockpile) |
| WF-M4 | Dispatch | Weighbridge in/out → tonnage lot → dispatch document ⏳ → receiver acceptance |
| WF-M5 | Reconciliation | Periodic stockpile vs ledger reconciliation events (existing type) |

**POS applicability.** None at the till (n/a) — weighbridge terminals instead (industrial
terminal profile, §9 column *manufacturing/industrial floor terminal*).

**Integrations.** Odoo (inventory, invoices) · weighbridges/scales (device adapters ⏳) ·
LIMS engine (assays) · GIS · environmental sensors (Voyant).

**Compliance & traceability.** Concession/permit records (mining authority ⏳) · environmental
licensing & monitoring obligations ⏳ · material-origin traceability for buyers/export ⏳ ·
safety records. Sector-specific royalties/tributes: **entirely ⏳ (specialist scope, §1.4)**.

**Odoo-side alignment.** Tonnage lots & inventory in Odoo; sales documents via the seam;
equipment cost & project costing ⏳ (construction/project engine reuse); fiscal treatment ⏳
(DEC-3).

**Dependencies on generic platform:** GIS map · master-data registry · LIMS engine · event
chain + evidence · HR (crews, certifications) · settings (commodity, units).

### 4.5 `oil_gas` — Petroleum & gas (Phase 10)

**Definition & scope.** Upstream (wells/blocks), midstream (pipelines, storage) and downstream
(fuel distribution) petroleum & gas operations: production runs, batch tracking, custody
transfer, export lots, safety/environmental records. Ecuador's hydrocarbon regime is highly
specific — **all fiscal/royalty statements here are ⏳ specialist scope**.

| Module | Today | Priority | Notes |
|---|---|---|---|
| Block / well registry | ⏳ | P1 | Blocks, wells, pads on the typed map; ownership/participation refs ⏳ |
| Production runs | ⏳ | P1 | Per-well/per-facility production measurement events (volume, BS&W, API gravity fields ⏳) |
| Pipeline batch tracking | ⏳ | P1 | Batch identity along pipeline segments (transport-chain events) |
| Custody transfer / metering | ⏳ | P1 | Meter readings, transfer tickets, difference accounting (`reconciliation` events) |
| Storage & inventory | ⏳ | P1 | Tank levels, movements, losses accounting |
| Export lots | 📋 | P2 | Export cargo lots & documents (📋 ⏳ — document set for hydrocarbons is specialist scope) |
| HSE & environmental | ⏳ | P2 | Flaring/emissions/spill events, inspections (WORM evidence) |
| Maintenance & turnarounds | 📋 | P3 | Asset maintenance events (manufacturing engine reuse) |
| Contractor & crew management | ⏳ | P2 | Contractor identities, competency certificates (HR engine reuse) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-O1 | Production allocation | Metered production per well → allocation to streams → production-run event |
| WF-O2 | Batch movement | Batch enters pipeline/segment → custody transfer points → receiver acceptance |
| WF-O3 | Custody transfer | Transfer ticket (meters, quality) → both parties' records → reconciliation event |
| WF-O4 | Export cargo | Cargo lot assembly → export documents 📋 ⏳ → vessel/receiver hand-off |
| WF-O5 | Incident / HSE | Incident event → investigation evidence (WORM) → corrective actions → closure audit |

**POS applicability.** Fuel retail at service stations is a **retail POS variant** (lane POS +
pumps/tanks integration 📋) — captured under §9 *retail lane* column with pump-integration
note; bulk delivery uses dispatch terminals.

**Integrations.** SCADA/historian systems (adapters 📋 — Voyant as telemetry sink where
applicable) · Odoo (inventory/invoices — treatment ⏳) · GIS · metering devices ⏳.

**Compliance & traceability.** Hydrocarbon authority registrations & reporting (MEM-type ⏳) ·
environmental obligations ⏳ · custody-transfer evidence (WORM) · origin/cargo traceability for
export ⏳. **Royalty/tribute mechanics: ⏳ specialist scope only.**

**Odoo-side alignment.** Product streams & inventory in Odoo where feasible; fiscal documents
via the seam with **vertical-specific Odoo configuration ⏳ (DEC-2)**; customs/export docs 📋.

**Dependencies on generic platform:** GIS map · master-data registry · event chain + evidence
(custody transfer = tamper-evident) · sensor/telemetry seam · HR · settings.

### 4.6 `agri_processing` — Agri-processing (primary transformation) (Phase 5)

**Definition & scope.** Transformation of own/purchased raw agricultural material at or near
source: cacao fermentery, coffee mill, hulling/drying, packing houses. Sits at the boundary
between farm and factory — the classification boundary question is **DEC-13**.

| Module | Today | Priority | Notes |
|---|---|---|---|
| Intake & transformations (mass balance) | ⏳ | P1 | `transformation` CTE class ✅ schema & pack mapping (e.g. `cac_pod_breaking`→`cac_fermentation`→`cac_drying`); transformation orders + **mass-balance accounting** (in-weight vs out-weight + loss) ⏳ |
| Quality gates | ⏳ | P1 | Cut test / moisture / grade gates (pack control parameters ✅; enforced gate workflow ⏳); lab link to LIMS |
| Packing (grading, packing, labeling) | 🔨 | P1 | Packing stages in packs ✅ (`ban_grading_cluster_packing`, `cac_bagging_storage`); packing-station scan flow + TLC assignment ⏳ |
| Lot genealogy (in → out) | ✅ | P1 | Recall/genealogy over the event chain (existing core); transformation links stitched to Odoo lot refs |
| Intake from smallholders | ⏳ | P2 | Purchase-intake lots (weighing, quality, price) — liquidación de compra concept 📋 ⏳ (DEC-3) |
| Waste & by-products | ⏳ | P2 | By-product lots (pulp, husk, low-grade), waste weights & disposal; **`destruction` CTE missing (CAN-F3 gap-to-build) ⏳** |
| Drying / fermentation control | ⏳ | P2 | Turnings/temperature/moisture records against pack parameters (stage engine) |
| Costing (cost per output lot) | ⏳ | P2 | Odoo-side valuation (D1); SFT provides in/out/loss quantities |
| Dispatch & export | ⏳ | P2 | Graded export lots → guía 06 / export docs 📋 ⏳ |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-P1 | Intake | Weigh raw material → sample/grade → intake lot → supplier record (farm or smallholder) |
| WF-P2 | Transformation order | Input lots (FIFO allocation engine) → process stages (pack) → output lot + loss record → mass balance check |
| WF-P3 | Quality gate | Gate at stage boundary → pass/hold/rework → LIMS result link → release |
| WF-P4 | Packing & labeling | Grade → pack → label (GS1/lot) → palletize → storage location |
| WF-P5 | Dispatch | Sales order → allocate output lots → guía 06 → receiver acceptance |
| WF-W1 | Waste / by-product | By-product lot or waste weight → disposal record — **destruction event type pending (CAN-F3) ⏳** |

**POS applicability.** Not at the till; **packing/floor terminals + label printers** (§9
*manufacturing/industrial floor terminal* column); farm-gate POS may co-exist for direct sales.

**Integrations.** Odoo (inventory/valuation) · LIMS engine (quality panels) · scales (device
adapters ⏳) · GS1 layer (labels) · sensor seam (drying/fermentation environment 🔨).

**Compliance & traceability.** Sanitary operating permits (ARCSA/AGROCALIDAD ⏳) ·
ISO 22005 transformation continuity (in-lots → out-lot) ✅ design · HACCP-plan evidence ⏳ ·
organic/fair-trade certificates as WORM evidence 📋 · export quality certificates ⏳.

**Odoo-side alignment.** Lots & BoM-like transformations mapped to Odoo manufacturing where
used ⏳ (DEC-2); inventory & valuation in Odoo; purchase documents for intake (withholding ⏳);
sale/export documents via the seam.

**Dependencies on generic platform:** pack/stage engine · POS/floor terminal profile · event
chain + evidence · LIMS · GS1 · master-data registry · Odoo seam · settings.

### 4.7 `food_beverage_manufacturing` — Food & beverage manufacturing (Phase 7)

**Definition & scope.** Industrial production of food & beverages: dairy plants, meat
processing, bakeries, beverage bottling, packaged goods. Formula/recipe-driven, batch-based,
shelf-life-critical, with formal quality release and recall capability.

| Module | Today | Priority | Notes |
|---|---|---|---|
| Formulas & recipes (BOM) | ⏳ | P1 | Versioned formulas over ingredient master data; yield, substitutions; BOM engine reuse |
| Production orders & scheduling | ⏳ | P1 | Order → line scheduling (stage engine) → capacity/crew assignment |
| Batch execution (floor terminals) | ⏳ | P1 | Floor terminal steps: weigh-up, mix, process, pack; scan-verified consumption (FIFO allocation engine) |
| Ingredient lot traceability (in → out) | ⏳ | P1 | Every batch links input lots → output lots (genealogy engine ✅ core) |
| Quality release & holds | ⏳ | P1 | In-process checks + LIMS panels → release/hold/rework; COA per batch |
| Shelf-life & expiry management | ⏳ | P1 | Expiry/FEFO engine reuse; best-before on output lots; ageing reports |
| Allergen & label compliance | 📋 | P2 | Allergen matrix (formula → label claims); label content packs ⏳ per jurisdiction |
| CIP / sanitation records | ⏳ | P2 | Cleaning-in-place events + verification (stage engine); compliance evidence |
| Recall management | ⏳ | P1 | Recall sets over genealogy (existing core); mock-recall drills ⏳ |
| Waste & rework | ⏳ | P2 | Waste weights/rework lots; **`destruction` CTE gap (CAN-F3) ⏳** |
| Maintenance & changeover | 📋 | P3 | Line maintenance events; changeover records |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-F1 | Plan production | Demand → production order → formula version → ingredient availability check (FIFO lots) |
| WF-F2 | Weigh-up & execute | Floor terminal: scan ingredient lots (consumption allocation) → process steps → in-process checks |
| WF-F3 | Pack & code | Packing line → batch code/lot (GS1) → pallet labels → storage |
| WF-F4 | Quality release | LIMS panel per batch → COA → release/hold → shipping eligibility |
| WF-F5 | Ship | Sales order → FEFO/allocation → dispatch (guía 06) → receiver acceptance |
| WF-F6 | Recall | Trace suspect lot → affected batches/customers → notify (notification engine) → evidence pack |

**POS applicability.** Factory-outlet retail via retail POS profile (optional); primary
surface is **production floor terminals + label printers** (§9).

**Integrations.** Odoo (manufacturing/stock/accounting — mapping ⏳ DEC-2) · LIMS engine ·
GS1 labels · scales/plc adapters 📋 · Voyant (cold rooms, process telemetry) · ERP planning ⏳.

**Compliance & traceability.** Sanitary registry & operating permits (ARCSA ⏳) · HACCP/ISO
22000 food-safety plan evidence ⏳ · labeling & allergen rules ⏳ · batch release records (WORM) ·
FSMA-204 style CTE capture where exporting to US markets 📋.

**Odoo-side alignment.** BoM & work orders in Odoo vs SMT stage engine — **boundary = DEC-2/
DEC-11**; lots & inventory in Odoo; cost/valuation Odoo-side; fiscal documents via the seam.

**Dependencies on generic platform:** stage/pack engine · LIMS · event chain + evidence ·
POS engine (outlet) · GS1 · sensor seam · HR (production shifts) · settings.

### 4.8 `manufacturing_general` — General manufacturing, non-food (Phase 7)

**Definition & scope.** Discrete & process manufacturing outside food: textiles, plastics,
metal fabrication, machinery, furniture, chemicals, pharma/medical-devices (sub-case with
heightened compliance ⏳). Emphasis: BOM/routings, work orders, quality, serials/batches,
maintenance — and **no food-safety traceability** (DEC-15: lot/batch/serial depth).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Items, BOM & routings | ⏳ | P1 | Multi-level BOM, operation routings, work centers; versioning |
| Work orders & scheduling | ⏳ | P1 | Release, dispatch to work centers, capacity views |
| Production floor terminals | ⏳ | P1 | Operator terminals: start/pause/complete operations, scan parts; label printing for batches/serials |
| Serial & batch tracking | ⏳ | P1 | Serials for discrete, batches for process; genealogy (engine reuse) |
| Quality & non-conformance | ⏳ | P1 | In-process/final QC, non-conformance events, corrective actions (LIMS engine reuse for lab data) |
| Inventory & WIP | ⏳ | P1 | Raw/semi-finished/finished states; FIFO allocation engine reuse |
| Maintenance (equipment) | ⏳ | P2 | Preventive schedules, breakdown events, spare parts |
| Costing & variance | ⏳ | P2 | Standard vs actual cost — Odoo valuation side ⏳ (D1) |
| Subcontracting | 📋 | P3 | External operations with lot hand-off |
| Warranty / returns | ⏳ | P2 | RMA events linked to serials; repair loop |
| Pharma / med-device sub-case | 📋 | P3 | Batch records, expiry, serialization, regulatory submissions — **ARCSA-type obligations ⏳ (never asserted)** |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-N1 | Plan & release | Demand → MRP explosion (BOM) → planned orders → released work orders |
| WF-N2 | Execute at terminal | Operator logs operation steps + component scans → WIP moves |
| WF-N3 | Quality & finish | Final QC → batch/serial labels → finished-goods receipt |
| WF-N4 | Ship | Order → allocate (serial/batch) → dispatch → invoice via seam |
| WF-N5 | Service loop | RMA/repair against serial → parts consumption → return shipment |

**POS applicability.** Production floor terminals + label printers (§9); counter sales at the
factory via retail POS profile where applicable; workshop/service counters (automotive overlap).

**Integrations.** Odoo (manufacturing/stock — boundary ⏳ DEC-2) · CAD/PLM exports 📋 ·
machine/PLC adapters 📋 · LIMS (materials testing) · GS1/serial labels.

**Compliance & traceability.** Lot/serial genealogy for recalls (non-food depth, DEC-15) ·
product-safety obligations by sector ⏳ · pharma/med-device: registration & batch-record
obligations ⏳ · environmental handling of chemicals ⏳ · WORM evidence for QC and shipments.

**Odoo-side alignment.** Odoo owns finance/inventory; SMT owns execution & trace; BoM parity
rules ⏳ (DEC-2/DEC-11); fiscal documents via the seam.

**Dependencies on generic platform:** stage engine · LIMS · event chain + evidence · POS
engine (counter/outlet) · HR (shifts) · settings · GS1.

### 4.9 `energy_utilities` — Energy & utilities (Phase 10)

**Definition & scope.** Generation and distribution of electricity, gas, steam, water supply,
sewerage and waste/sanitation services, including renewables (solar/wind/hydro assets):
assets & networks, metering, service points, consumption events, billing inputs, and
safety/environmental records. Regulated-tariff billing specifics are ⏳ (DEC-3).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Asset & network registry | ⏳ | P1 | Plants, substations, lines, pumps, tanks on the typed map (GIS reuse); asset hierarchy |
| Service points & customers | ⏳ | P1 | Metered service points linked to master-data customers; contract refs |
| Metering & consumption events | ⏳ | P1 | Meter reads (manual/smart), consumption events into the chain; Voyant as telemetry sink 🔨/⏳ |
| Work orders (field crews) | ⏳ | P2 | Connect/disconnect, repairs, inspections; mobile TypeScript PWA for crews |
| Outage & incident management | ⏳ | P2 | Outage events, restoration tracking, notification engine for customers |
| Billing inputs to Odoo | ⏳ | P1 | Periodic consumption → Odoo billing (utility document concept 📋 ⏳ DEC-3) |
| Renewables production tracking | 📋 | P3 | Generation events per asset (kWh), performance ratios |
| Environmental & regulatory reporting | ⏳ | P2 | Quality-of-service metrics, environmental readings (WORM evidence) |
| Safety & permits | ⏳ | P2 | Crew certifications, permit-to-work records (HR engine) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-E1 | Service-point setup | Customer → service point → meter install event → contract link |
| WF-E2 | Meter reading cycle | Scheduled reads (manual/telemetry) → validation → consumption events → period close |
| WF-E3 | Field work order | Dispatch crew (mobile) → execution records → sign-off → chain event |
| WF-E4 | Outage handling | Outage event → affected service points → notifications → restoration + report |
| WF-E5 | Billing hand-off | Period consumption → Odoo billing documents → clave de acceso (utility variant 📋 ⏳) |

**POS applicability.** None at the till (n/a) except cash-acceptance offices (retail POS
profile with payment-capture reuse); field terminals for crews.

**Integrations.** Voyant/telemetry (primary consumption source) · Odoo (billing) · GIS ·
metering devices/AMR adapters 📋 · notification engine (outage alerts).

**Compliance & traceability.** Sector regulator obligations ⏳ (quality of service, reporting) ·
tariff application ⏳ (never configured from this document) · meter/tamper evidence via chain ·
environmental records (WORM).

**Odoo-side alignment.** Consumption → Odoo billing flow (document type 📋 ⏳ DEC-3); assets
& inventory Odoo-side where applicable; fiscal configuration per DEC-2.

**Dependencies on generic platform:** GIS map · sensor/Voyant seam · event chain + evidence ·
master-data registry · notification engine · HR · settings.

### 4.10 `construction` — Construction (Phase 8)

**Definition & scope.** Building and civil works: projects with budgets & valuation,
subcontractors, site logs, materials, equipment, retention certificates and progress billing.
Ecuadorian construction has historically carried special tax treatment — **all specifics ⏳
(DEC-3), never assumed**.

| Module | Today | Priority | Notes |
|---|---|---|---|
| Projects & WBS (budgets) | ⏳ | P1 | Project → phases → cost items; budget vs actual (billing/time engine reuse) |
| Site & works log | ⏳ | P1 | Daily site logs (crew, equipment, weather, progress photos → WORM) |
| Materials & inventory | ⏳ | P1 | Site materials, transfers between sites (FIFO engine reuse), waste |
| Subcontractor management | ⏳ | P1 | Subcontractor master data, contracts, progress certification, retention tracking |
| Progress valuation & billing | ⏳ | P1 | Measured progress → valuation certificate → Odoo invoice (progress-billing variant ⏳) |
| Equipment & plant | ⏳ | P2 | Equipment hours, allocations, maintenance |
| Quality & inspections | ⏳ | P2 | Inspection checklists (stage engine), non-conformance, snag lists |
| HSE (site safety) | ⏳ | P2 | Inductions, permits-to-work, incident events (audited) |
| Retention certificates | ⏳ | P2 | Retention amounts, release schedule, certificates — **retention mechanics ⏳ (DEC-3)** |
| Cost-to-complete forecasting | 📋 | P3 | EAC/ETC views over valuation history |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-C1 | Project setup | Contract → WBS/budget → sites on map → crews & subcontractors |
| WF-C2 | Daily works | Site log + material consumption + equipment hours → chain events (mobile) |
| WF-C3 | Subcontract certification | Measure work → certify progress → approve → retention applied ⏳ → payable in Odoo |
| WF-C4 | Progress billing | Valuation → invoice via seam (progress variant ⏳) → clave de acceso |
| WF-C5 | Handover | Completion checks → snag close-out → evidence pack (WORM) |

**POS applicability.** None at the till (n/a); **site/material-issue terminals** and mobile
capture; material purchases via Odoo.

**Integrations.** Odoo (projects/accounting — mapping ⏳ DEC-2) · GIS (sites) ·
estimating/quantity-survey exports 📋 · notification engine (certificate due dates).

**Compliance & traceability.** Municipal works permits & contractor registrations ⏳ ·
structural/inspection records as legal evidence (WORM) · HSE records ⏳ · retention/withholding
documents ⏳ (DEC-3).

**Odoo-side alignment.** Project/account analytics Odoo-side ⏳; SMT holds execution & site
trace; invoices/retention documents via the seam; contract documents in WORM.

**Dependencies on generic platform:** billing/time engine · GIS · HR (crews, certifications) ·
event chain + evidence · notification engine · settings.

### 4.11 `food_retail` — Food retail (Phase 4)

**Definition & scope.** Grocery/supermarket/minimarket: lane POS (single then multi-lane),
weighed goods, expiry/FEFO, high-volume receipts, replenishment. Food-safety relevant
(perishables, recalls).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Retail POS — single lane | 🔨 | P1 | POS domain engine ✅ core (FIFO stock, sales, payments); lane cashier UX, drawer/shift ⏳ |
| Retail POS — multi-lane | ⏳ | P2 | Concurrent lanes, lane assignment, lane-level close & Z-report |
| Scale / weighed items | ⏳ | P1 | Scale integration (weight → price), weighed PLU, receipt rounding rules ⏳ (DEC-3 adjacent) |
| Inventory & replenishment | 🔨 | P1 | FIFO inventory ✅; min/max, reorder suggestions, purchase flow via Odoo ⏳ |
| Expiry / FEFO | ⏳ | P1 | Expiry dates on lots; FEFO picking with FIFO cost allocation; markdown-by-expiry ⏳ |
| Receiving & supplier docs | ⏳ | P2 | Inbound receiving against guía/factura; lot + expiry capture |
| Promotions & price lists | ⏳ | P2 | Per-store price lists, promos, bundles |
| Loyalty | 📋 | P3 | Points/cards — spec-only; privacy review (SFT-09) first |
| Recall & customer safety notices | ⏳ | P2 | Lot-based recall sets at store level (engine reuse) + POS block-list for recalled lots |
| Multi-store | ⏳ | P2 | Several stores per tenant (venue dimension, DEC-4) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-R1 | Receive goods | Scan guía/factura → capture lots/expiry → put-away (FEFO-aware locations) |
| WF-R2 | Sell at lane | Scan/weigh items → basket → payment (forma-de-pago ⛔ R-SFT-POS-06) → receipt (clave de acceso via Odoo) |
| WF-R3 | Replenish | Stock thresholds → suggestion → order via Odoo → receive |
| WF-R4 | Expiry management | Ageing report → markdown/donate/dispose — **disposal: `destruction` CTE gap (CAN-F3) ⏳** |
| WF-R5 | Recall at store | Recall set → block-list lots at POS → customer notice (notification engine) |

**POS applicability.** This vertical *is* POS-centric: lane POS (single/multi), scales, QR/
barcode scanning, offline mode P1-relevant, Z-reports (§9 columns *food-retail lane*).

**Integrations.** Odoo (invoices, purchase) · scales (device adapters ⏳) · GS1 (GTIN/PLU,
`docs/21`) · supplier EDI 📋 · **Soma Market sourcing (§5)** · notification engine.

**Compliance & traceability.** Perishable handling & temperature records where required ⏳ ·
lot/expiry capture enabling recall (ISO 22005 one-down) · consumer-document rules 📋 ⏳ ·
food-handler requirements ⏳.

**Odoo-side alignment.** POS → Odoo `pos.order`/`account.move` (ADR-SFT-007); products as
sold live in Odoo (`product.product`, `l10n_ec_pos`); payment-code fix ⛔ (R-SFT-POS-06);
consumer receipt variant 📋 ⏳.

**Dependencies on generic platform:** POS engine · master-data registry · event chain + GS1 ·
Odoo seam · settings · notification engine.

### 4.12 `retail_general` — General retail, non-food (Phase 7)

**Definition & scope.** Apparel, electronics, hardware, home goods and other non-food retail:
lane POS, product variants (size/color), serials/warranty, returns/RMA, multi-store. No
food-safety traceability (DEC-15: serial/variant depth).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Retail POS (lanes) | 🔨 | P1 | Shared POS engine ✅; variant picker, serial capture at sale ⏳ |
| Variant & attribute catalog | ⏳ | P1 | Size/color/style variants over master data; matrix entry |
| Serial & warranty tracking | ⏳ | P2 | Serial registration at sale, warranty periods, claims |
| Returns & RMA | ⏳ | P1 | Return flow → credit note (04) via Odoo ⏳; restock/dispose decision |
| Inventory & replenishment | 🔨 | P1 | FIFO ✅ core; transfer between stores ⏳ |
| Promotions & pricing | ⏳ | P2 | Price lists, promos, employee discounts |
| Click & collect / endless aisle | 📋 | P3 | Order online, pick up in store (D2C engine reuse) |
| Loyalty | 📋 | P3 | Spec-only (privacy review first) |
| Multi-store & transfers | ⏳ | P2 | Inter-store transfers with chain events |
| Supplier & import intake | ⏳ | P2 | Purchase orders, import document concepts 📋 ⏳ (DEC-3) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-G1 | Intake & tag | Receive → assign variants/serials → price → shelf |
| WF-G2 | Sell | Scan → variant/serial → payment → receipt (clave de acceso) |
| WF-G3 | Return | Receipt lookup → return → refund/exchange → credit note via Odoo ⏳ |
| WF-G4 | Warranty claim | Serial → claim event → repair/replacement loop (manufacturing/automotive service engine reuse) |
| WF-G5 | Inter-store transfer | Allocate → dispatch → receive → chain events |

**POS applicability.** Lane POS columns (§9): order taking ✅ engine, scanning, splits,
returns, serial capture; scales rare (n/a mostly).

**Integrations.** Odoo (invoices/credit notes) · GS1/serial labels · e-commerce feeds 📋 ·
notification engine.

**Compliance & traceability.** Consumer-protection & return rules ⏳ · warranty records ·
product-safety notices (recall sets by serial/batch) ⏳ · electronics import documentation 📋 ⏳.

**Odoo-side alignment.** Products/customers Odoo-side; POS → `pos.order`/`account.move`;
credit notes via `create_invoice` variants ⏳; payment codes ⛔ (R-SFT-POS-06).

**Dependencies on generic platform:** POS engine · master-data registry · event chain ·
Odoo seam · settings · notification engine.

### 4.13 `automotive` — Automotive & vehicle services (Phase 7)

**Definition & scope.** Vehicle sales (new/used), workshop/service bays and parts counters:
work orders, labor times, VIN/serial identity, parts inventory, service history. Automotive is
POS-bearing (parts counter & service invoicing) and project-like (work orders).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Vehicle registry (VIN identity) | ⏳ | P1 | Vehicle as master-data identity (VIN, plate, model); customer link |
| Work orders & service history | ⏳ | P1 | Open → diagnose → quote → execute → invoice → close; history per VIN (genealogy reuse) |
| Labor times & rate cards | ⏳ | P1 | Standard labor-time catalog (billing/time engine reuse) |
| Parts counter POS | 🔨 | P1 | POS engine ✅ core; parts look-up, serial/lot capture, counter sale |
| Parts inventory & ordering | ⏳ | P1 | FIFO inventory ✅; reorder, supplier orders via Odoo |
| Bay scheduling | ⏳ | P2 | Service bays/technicians as schedulable resources (booking engine reuse) |
| Technician certification | ⏳ | P2 | Skills/certificates with expiry (HR engine) |
| Warranty & recall campaigns | 📋 | P3 | Manufacturer recall campaigns → affected VINs → notify customers |
| Vehicle sales (dealership) | ⏳ | P2 | Sale documents for vehicles 📋 ⏳ (vehicle-sale fiscal specifics — DEC-3) |
| Inspections & estimates | ⏳ | P2 | Inspection checklists (stage engine), photo evidence (WORM) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-T1 | Service intake | VIN → customer request → inspection → estimate |
| WF-T2 | Work execution | Approve → parts allocation (FIFO) + labor capture → quality check |
| WF-T3 | Counter sale | Parts lookup → POS sale → receipt (clave de acceso) |
| WF-T4 | Invoice & close | Work order → invoice via seam (labor + parts split ⏳ DEC-3) → service history update |
| WF-T5 | Recall campaign | Campaign → affected VINs → notifications → repair events |

**POS applicability.** Parts-counter POS + workshop terminals (§9 *automotive workshop*
column); labor-time capture feeding invoicing.

**Integrations.** Odoo (invoicing, parts purchasing) · parts catalog feeds 📋 ·
GS1/serials · notification engine (service reminders).

**Compliance & traceability.** Workshop operating permits & ANT-type registrations ⏳ ·
vehicle-sale document specifics 📋 ⏳ · warranty/defect records (WORM) · roadworthiness
inspections ⏳.

**Odoo-side alignment.** Customers/vehicles as partners/products ⏳ mapping (DEC-2); work
order → invoice via seam; parts purchase withholdings ⏳ (DEC-3).

**Dependencies on generic platform:** POS engine · booking engine · billing/time engine ·
master-data registry · event chain + evidence · settings.

### 4.14 `wholesale_distribution` — Wholesale & distribution (Phase 5)

**Definition & scope.** Purchase, storage and delivery of goods (food & non-food) to
hospitality, retail and institutional customers: customer contracts & price lists, warehouse
operations, routes/delivery, cold chain, dispatch/receipt, claims/returns. Widens the v1.0
`food_service_distribution` code (§1.3 rule 0).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Customer contracts & price lists | ⏳ | P1 | Contract prices per customer/zone; delivery-note → invoice matching |
| Warehouse operations (locations, put-away, picking) | ⏳ | P1 | Locations & pick lists (FIFO allocation engine ✅ core) |
| Routes & delivery planning | ⏳ | P1 | Routes, stops, vehicle/driver assignment, delivery windows |
| Dispatch & receipt | ⏳ | P1 | Dispatch (guía 06 seam ✅ in Odoo contract) + receiver acceptance (`shipping`/`receiving` CTE classes ✅ schema); manifest/POD ⏳ |
| Cold-chain monitoring | 🔨 | P1 | Voyant seam (sensor system of record); temperature aggregates, excursion alerts 🔨 |
| Claims & returns | ⏳ | P2 | Quality/quantity/temperature claims → return flow → credit note (04) via Odoo ⏳ |
| Lot-level order allocation | 🔨 | P1 | Order → pick → dispatch allocation (FIFO engine) ⏳ flow |
| Expiry / FEFO (food flows) | ⏳ | P2 | FEFO picking for perishable customers; ageing reports |
| Multi-depot | ⏳ | P2 | Several warehouses per tenant (venue dimension) |
| Driver mobile & POD capture | ⏳ | P2 | TypeScript driver app (PWA → native export): stops, signature/photo POD → WORM |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-D1 | Contract & price setup | Customer → contract → price list → credit terms ref (Odoo) |
| WF-D2 | Order to pick | Sales order → allocate lots (FIFO/FEFO) → pick → stage for route |
| WF-D3 | Dispatch & deliver | Load (temperature check) → guía 06 → route delivery → POD capture → acceptance event |
| WF-D4 | Cold-chain exception | Temperature excursion → alert (notification) → disposition decision → claim/return |
| WF-D5 | Claim & return | Claim event → evidence (photos/POD) → return receipt → credit note via Odoo ⏳ |
| WF-D6 | Period reconciliation | Deliveries vs invoices vs stock — `reconciliation` events (existing type) |

**POS applicability.** Wholesale counter POS (over-the-counter cash-and-carry) reusing the
POS engine; driver-side collection payments (payment capture reuse); §9 *wholesale counter*
and *distribution/delivery* columns.

**Integrations.** Odoo (orders/invoices/credit notes) · Voyant (cold chain) · GS1 (SSCC
pallets 📋, GTIN) · route planning tools 📋 · **Soma Market (§5)** — fulfillment for market orders · notification engine.

**Compliance & traceability.** Goods-in-transit document obligations ⏳ (DEC-3) · sanitary
handling where food (temperature evidence WORM) ⏳ · ISO 22005 one-up/one-down continuity ·
claims evidence retention (SFT-09 privacy rules apply to POD signatures).

**Odoo-side alignment.** Orders/customers/products in Odoo; SMT = execution & trace (D1/D10);
guía 06 + factura 01 + retención 07 via seam ✅/🔨; credit notes for returns ⏳.

**Dependencies on generic platform:** POS engine · sensor seam · event chain + evidence ·
master-data registry · Odoo seam · HR (drivers/warehouse) · settings.

### 4.15 `direct_to_consumer` — Direct-to-consumer commerce (Phase 7)

**Definition & scope.** D2C brands and sellers: catalog & order capture (web/social/marketplace/
phone), home delivery, subscriptions, pop-up stores, returns. Platform-neutral order hub
feeding the same chain — first-party traceability (e.g. farm-to-home baskets) is a
differentiator when combined with `agriculture` (DEC-11 pack sharing).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Product catalog & variants | ⏳ | P1 | Catalog over master data; bundles/boxes composed (BOM reuse) |
| Order capture (multi-channel) | ⏳ | P1 | Orders from portal/social/phone/marketplace 📋 → unified order model |
| Subscription / recurring orders | ⏳ | P2 | Plans, cadence, pause/skip; billing via Odoo ⏳ |
| Delivery & dispatch | ⏳ | P1 | Own-route or courier hand-off (transport engine reuse); dispatch + POD |
| Payments (online & on delivery) | ⏳ | P1 | Online payment gateways 📋 (provider selection ⏳) + cash-on-delivery capture (POS payments reuse) |
| Returns & refunds | ⏳ | P2 | Return pickup → inspection → refund/credit note via Odoo ⏳ |
| Pop-up / market POS | 🔨 | P1 | POS engine ✅ core for market stalls/pop-ups; offline mode relevant |
| Customer identity & consent | ⏳ | P1 | Consumer records with consent flags (SFT-09 privacy) |
| Origin story / traceability view | 📋 | P2 | Consumer-facing lot provenance page (read-only chain view) |
| Marketplace integrations | 📋 | P3 | External marketplaces as channels (settlement ⏳) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-C1 | Catalog publish | Products/boxes → channel catalogs → prices |
| WF-C2 | Order intake | Channel order → unified order → stock allocation (FIFO) |
| WF-C3 | Fulfill & deliver | Pick/pack (labels) → dispatch → deliver → POD → acceptance event |
| WF-C4 | Payment | Online capture or cash-on-delivery (POS payment record) → Odoo invoice ⏳ |
| WF-C5 | Return | Return request → pickup/receipt → disposition → refund/credit note ⏳ |

**POS applicability.** Mobile/pop-up POS profile (§9 *D2C mobile* column): offline-tolerant
order capture, card/cash payments, digital receipts.

**Integrations.** Odoo (invoices) · payment gateways 📋 (selection & PCI scope ⏳ — never
handled in SMT; tokenize via provider) · courier APIs 📋 · **Soma Market sourcing (§5)** (farm-to-home baskets) · notification engine (order updates)
· GS1 labels.

**Compliance & traceability.** Consumer-protection & distance-sale rules ⏳ · e-commerce
registration concepts ⏳ · privacy/consent (SFT-09) · food basket provenance (ISO 22005 chain
view) where food.

**Odoo-side alignment.** Orders → `account.move` via seam; marketplace-as-agent vs principal
billing 📋 ⏳ (DEC-3); refunds/credit notes ⏳.

**Dependencies on generic platform:** POS engine · master-data registry · event chain · Odoo
seam · notification engine · settings · portal/API (§2).

### 4.16 `transport_logistics` — Transport & logistics, freight (Phase 8)

**Definition & scope.** Freight (road/water/air), 3PL warehousing, courier/last-mile: fleet &
drivers, routes, waybills, warehouse locations, cold chain, proof of delivery, claims.
Transport services appear in SRI general-regime materials — treatment ⏳ (DEC-3).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Fleet & asset registry | ⏳ | P1 | Vehicles/trailers/containers (master data), maintenance, permits ⏳ (ANT-type) |
| Driver & crew management | ⏳ | P1 | Licenses/certifications with expiry (HR engine) |
| Waybill / consignment | ⏳ | P1 | Consignment: shipper, consignee, goods lines (lots), handling units (SSCC 📋) |
| Route planning & execution | ⏳ | P1 | Routes, stops, ETAs (transport engine shared with `wholesale_distribution` — DEC-11) |
| Warehouse / 3PL locations | ⏳ | P2 | Client-owned vs 3PL stock visibility; location events |
| Cold-chain monitoring | 🔨 | P1 | Voyant seam; per-consignment temperature evidence (WORM) |
| POD & signature capture | ⏳ | P1 | Driver app: signature/photo/geolocation → WORM (privacy rules apply) |
| Claims & exceptions | ⏳ | P2 | Damage/delay/loss events → claims workflow → credit/refund ⏳ |
| Freight billing | ⏳ | P2 | Rate cards (weight/distance/class) → invoice via seam (freight-service doc ⏳) |
| Subcontracted carriers | ⏳ | P2 | Carrier identities, rate agreements, performance history |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-X1 | Book consignment | Order → consignment (goods/lots, handling) → capacity assignment |
| WF-X2 | Load & dispatch | Load check (temp/qty) → dispatch event → waybill/guía 06 ⏳ → in-transit chain events |
| WF-X3 | Deliver & POD | Arrival → unload/accept → POD capture → acceptance event (`receiving`) |
| WF-X4 | Cold-chain exception | Excursion alert → disposition → claim/insurance concept ⏳ |
| WF-X5 | Freight invoicing | Completed consignments → rating → invoice via seam |

**POS applicability.** Minimal: driver payment collection (POS payment capture reuse) and
depot counter sales (POS profile where cash-and-carry) — §9 *distribution/delivery* column.

**Integrations.** Voyant (cold chain) · GPS/telematics 📋 (Voyant seam) · Odoo (freight
invoices) · carrier/partner EDI 📋 · GS1 (SSCC/GTIN) · notification engine (ETA alerts).

**Compliance & traceability.** ANT-type operating permits & driver documents ⏳ ·
goods-in-transit documentation ⏳ (DEC-3) · dangerous-goods rules where applicable ⏳ ·
chain-of-custody evidence per consignment (WORM) · food cold-chain evidence where applicable.

**Odoo-side alignment.** Freight as service product → invoice via seam; subcontracted freight
purchases & withholdings ⏳ (DEC-3); waybill vs invoice relationship ⏳.

**Dependencies on generic platform:** sensor seam · event chain + evidence · master-data
registry · HR · Odoo seam · notification engine · settings.

### 4.17 `passenger_transport` — Passenger transport (Phase 8)

**Definition & scope.** Urban/interprovincial passenger transport, taxis, ride-hailing
fleets, tour buses: routes & schedules, vehicles & drivers, tickets/manifests, service
records. Ticket/fare document treatment ⏳ (DEC-3; taxi exclusions appear in regime texts —
confirm, never assume).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Fleet & driver registry | ⏳ | P1 | Vehicles (capacity, permits ⏳), drivers (licenses, certifications) |
| Routes, schedules & frequencies | ⏳ | P1 | Route definitions, timetables, stops (map reuse) |
| Ticketing & manifests | ⏳ | P1 | Ticket sales (counter/POS profile ⏳), passenger manifests for tours/charters |
| Dispatch & trip records | ⏳ | P1 | Trip events: departure/arrival, occupancy, incidents |
| Fare & pricing rules | ⏳ | P2 | Fare tables, zones, concessions ⏳ (regulatory fare concepts ⏳) |
| Maintenance & safety checks | ⏳ | P2 | Pre-trip checks (stage engine), maintenance events |
| Charter & tour bus jobs | ⏳ | P2 | Charter contracts (links to `tourism_services`, DEC-11) |
| Driver settlement | ⏳ | P2 | Earnings/settlement per driver (HR/payroll engine reuse, SFT-27) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-V1 | Schedule setup | Route → timetable → vehicle/driver assignment |
| WF-V2 | Sell tickets | Counter/online sale (POS profile) → manifest → seat assignment |
| WF-V3 | Trip execution | Departure/arrival events → occupancy → incidents (if any) → close |
| WF-V4 | Charter job | Contract → itinerary → invoices via seam |
| WF-V5 | Driver settlement | Trip totals → settlement/payroll hand-off (Odoo payroll optional per D3) |

**POS applicability.** Ticket-counter POS (§9 *retail lane* column with ticketing variant
📋); on-board/mobile ticketing 📋 (D2C mobile column).

**Integrations.** Odoo (ticket revenue invoicing ⏳ document concepts) · GPS/telematics 📋 ·
ticketing platforms 📋 · notification engine (schedule alerts).

**Compliance & traceability.** ANT-type route/operating permits & driver documents ⏳ ·
passenger manifest obligations (tourism/charter) ⏳ · safety-check records (WORM) · fare
regulation where applicable ⏳.

**Odoo-side alignment.** Ticket/fare revenue → Odoo (document type 📋 ⏳ DEC-3); payroll/
settlement optional via Odoo (D3); fiscal configuration ⏳ (DEC-2).

**Dependencies on generic platform:** master-data registry · booking/scheduling engine · POS
engine (counter) · event chain + evidence · HR · settings.

### 4.18 `restaurant` — Restaurant & food service (Phase 3)

**Definition & scope.** On-premise preparation and sale of food & beverage: **kitchen POS
(KDS)** and **cashier/user POS** as distinct industry surfaces (the owner's headline example),
tableside ordering, tables & reservations, menu/recipe engineering (BOM → food cost),
ingredient-level farm-to-plate traceability, allergen/nutrition compliance, tips/service
charges, multi-venue.

| Module | Today | Priority | Notes |
|---|---|---|---|
| **Kitchen POS (KDS — kitchen display / expediting)** | ⏳ | P1 | Distinct kitchen surface: order queue by station, bump/ready states, prep timers, all-day counts. Phase 3 core. Emits kitchen-state events into the tenant chain |
| **Cashier / user POS** | 🔨 | P1 | POS domain engine ✅ core: FIFO lot allocation, atomic sales, payments (cash/card/transfer/wallet + comprobante capture). SRI hand-off 🔨/⛔ (R-SFT-POS-06, §9). Cashier UX & shift/close ⏳ |
| Tableside / mobile ordering | ⏳ | P2 | TypeScript floor-ordering client → same order model as KDS + cashier |
| Table & reservation management | ⏳ | P2 | Tables, sections, covers, reservations, wait list (booking engine reuse) |
| Menu / recipe engineering (BOM → food cost) | ⏳ | P1 | Menu items composed from ingredient BOMs over master data; theoretical food cost, yield & waste — **BOM makes ingredient-level traceability possible** |
| Ingredient-level traceability (farm-to-plate) | ⏳ | P2 | Dish → recipe → ingredient lots (from `agriculture`/`agri_processing`/`wholesale_distribution` tenants via lot references). The platform's core differentiator |
| Allergen & nutrition compliance | 📋 | P2 | Allergen flags per ingredient → dish-level declaration; nutrition panels. Exact regulatory content `[VERIFY]` — never asserted |
| Tips & service charges | ⏳ | P1 | Tip capture & distribution rules, service-charge line; fiscal treatment ⏳ (DEC-3). Payments engine has no tip concept yet |
| ICE / tourism tax notes | ⏳ | — | §1.4 row `restaurant` + DEC-3 — **no rates assumed** |
| Multi-venue (several restaurants per tenant) | ⏳ | P2 | Venue = establishment dimension (estab/ptoEmi handling ⏳ DEC-3); shared vs per-venue menu |
| Kitchen inventory (86 / availability) | ⏳ | P2 | Unavailable items drive KDS + cashier + online menu consistently |
| Delivery & takeaway orders | ⏳ | P2 | Own delivery (transport engine reuse) + marketplace integrations 📋 (D2C order hub reuse, DEC-11) |
| Shift close & Z-report | ⏳ | P1 | Cashier shifts, drawer counts, Z-report per venue |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-K1 | Menu engineering | Ingredients (master data) → recipes (BOM) → menu items → price & food-cost view |
| WF-K2 | Order taking | Tableside/mobile/cashier → unified order → routed to KDS stations |
| WF-K3 | Kitchen execution | KDS queue → prep → bump/ready → runner/expediter → served |
| WF-K4 | Pay & fiscal hand-off | Close check (split/tips) → payment records → Odoo `create_invoice`/`post_invoice` → clave de acceso on receipt 🔨/⛔ |
| WF-K5 | Farm-to-plate trace | Query dish → recipe → ingredient lots → source farms/shipments → evidence (the chain across tenants, lot references) |
| WF-K6 | Shift close | Drawer count → Z-report → variance record → day close |

**POS applicability.** Two POS profiles by design: **kitchen POS (KDS + expeditor)** and
**cashier/user POS**; tableside mobile profile; §9 columns *restaurant* (and *hotel outlet* for
in-house F&B).

**Integrations.** Odoo (POS/invoice seam — ADR-SFT-007) · GS1 (ingredient lot identity) ·
delivery marketplaces 📋 · notification engine (order ready, reservation reminders) ·
supplier ordering via **Soma Market (§5)** — buy from active farms ranked by proximity/quality/price.

**Compliance & traceability.** Food-handler & municipal operating requirements ⏳ ·
allergen declaration obligations ⏳ `[VERIFY]` · HACCP-style handling records ⏳ · dish→lot
traceability (ISO 22005 continuity to consumer) ⏳ as voluntary standard · tips/service-charge
treatment ⏳ (DEC-3).

**Odoo-side alignment.** Every closed check → invoice/clave de acceso (POS fiscal hand-off =
**DEC-5**, ⛔ risk R-SFT-POS-06); products-as-sold in Odoo; tip/service-charge accounting
lines ⏳ (DEC-3); venue ↔ establishment mapping ⏳ (DEC-2).

**Dependencies on generic platform:** Odoo finance seam · POS engine · booking engine · event
chain (dish/lot links are food-safety relevant) · master data (staff, stations) · RBAC
(cashier ≠ cook ≠ manager) · settings (venue, tax, tip policy) · TypeScript PWA (tableside) ·
notifications.

### 4.19 `hotel` — Hotel & lodging (Phase 4)

**Definition & scope.** Hotels, hostels, resorts, extended stay: properties/rooms, rates &
reservations, guest folios integrating F&B/outlet POS, housekeeping, ICE/tourism tax notes ⏳,
multi-property. Channel manager is 📋 future only.

| Module | Today | Priority | Notes |
|---|---|---|---|
| Properties & rooms | ⏳ | P1 | Property, room types, rooms, rates, occupancy state machine |
| Reservations & channel intake | ⏳ | P1 | Direct bookings + channel intake (channel manager = 📋 P3, no integration promised) |
| Guest folio & posting | ⏳ | P1 | Folio with room + outlet postings (outlet POS posts to folio); checkout → fiscal document |
| Housekeeping | ⏳ | P2 | Room status board, task assignment, inspection (stage engine) |
| POS for outlets | ⏳ | P1 | Restaurant/retail modules **reused, not forked** (§9 *hotel outlet* column); charges post to folio |
| ICE / tourism tax | ⏳ | — | §1.4 row `hotel` + DEC-3 — **applicability & rates must be confirmed; never assumed** |
| Multi-property | ⏳ | P2 | Several properties per tenant with shared/per-property settings |
| Guest identity & stay records | ⏳ | P2 | Guest registry; privacy/minimization per SFT-09; document retention ⏳ |
| Rates & packages | ⏳ | P2 | Rate plans, seasonal pricing, packages (links to `tourism_services`, DEC-11) |
| Maintenance & assets | 📋 | P3 | Room/asset maintenance events (manufacturing engine reuse) |
| Group & event bookings | ⏳ | P3 | Group blocks, function spaces (links `entertainment`/`restaurant` event modules) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-H1 | Reservation | Inquiry → availability (booking engine) → rate → confirm (notification) → guest record |
| WF-H2 | Check-in | Arrival → room assign → folio open → keys/IDs per policy ⏳ |
| WF-H3 | Stay postings | Outlet POS charges → folio posting; room service = restaurant module ⏳ |
| WF-H4 | Check-out & fiscal | Folio settle → payment(s) → fiscal document via seam (folio↔document mapping 📋 ⏳) → clave de acceso |
| WF-H5 | Housekeeping loop | Departure → clean/inspect → ready state → inventory of sellable rooms |

**POS applicability.** Outlet POS profiles reused (restaurant KDS/cashier, retail lane for
gift shops) with **folio-charge payment type** ⏳ (§9 *hotel outlet* column); front-desk
payment capture.

**Integrations.** Odoo (folio → invoice seam; establishment mapping ⏳ DEC-2) · channel
manager 📋 (future) · door-lock systems 📋 · notification engine (confirmations, reminders) ·
booking engine (shared) · **Soma Market (§5)** (F&B outlet sourcing via the restaurant modules).

**Compliance & traceability.** Tourism authority registration & municipal patent ⏳ ·
guest-registry legal obligations ⏳ (never asserted) · ICE/tourism levies ⏳ (DEC-3) · food
safety in F&B outlets (inherited from `restaurant` compliance rows) · financial/privacy
controls on guest data (SFT-09).

**Odoo-side alignment.** Folio → `account.move` mapping ⏳ (DEC-5 variant: multiple folios per
stay, deposits/prepayments ⏳); outlets already covered by POS seam; tax configuration per
DEC-2/DEC-3.

**Dependencies on generic platform:** booking engine · POS engine · Odoo seam · master-data
registry (property/room = resources) · RBAC (front desk / housekeeping / outlet roles) ·
settings · notifications · evidence store (guest documents where required — retention ⏳).

### 4.20 `tourism_services` — Tourism services (Phase 6)

**Definition & scope.** Tour operators, travel agencies, guides and experience/activity
operators: itineraries & packages, bookings, supplier services, passenger manifests, seasonal
capacity. Intermediation vs principal billing question 📋 ⏳ (DEC-3).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Itineraries & packages | ⏳ | P1 | Package = composed services (BOM reuse: transport + hotel + activities); versioned pricing |
| Bookings & departures | ⏳ | P1 | Booking → departure instances (date/capacity) → manifests (booking engine reuse) |
| Supplier services | ⏳ | P1 | Supplier master data, contracted rates, service vouchers, settlements |
| Guide & resource scheduling | ⏳ | P2 | Guides/vehicles as schedulable resources (booking engine) |
| Passenger manifests & documents | ⏳ | P2 | Manifest data for tours/charters (privacy rules apply); document checklists ⏳ |
| Payments & installments | ⏳ | P1 | Deposits/balances → POS payment capture + Odoo invoicing ⏳ |
| Seasonal capacity & allotments | ⏳ | P2 | Allotments with hotels/transport (cross-tenant references where partners on platform) |
| Activity/experience POS | ⏳ | P2 | On-site ticketing POS profile (entertainment overlap, DEC-11) |
| Reviews & service quality | 📋 | P3 | Post-experience feedback records |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-Y1 | Package design | Components (stays/transport/activities) → package → price → publish |
| WF-Y2 | Booking | Customer → dates/party → deposit → confirmation (notification) |
| WF-Y3 | Departure | Manifest → supplier vouchers → guide execution → incident notes |
| WF-Y4 | Settlement | Supplier invoices vs customer balance → Odoo documents ⏳ (intermediation vs principal 📋 ⏳) |
| WF-Y5 | Post-trip | Feedback → claims (transport/claims engine reuse) → close |

**POS applicability.** Counter/agency POS for walk-in sales (POS payment capture + invoice
via seam); on-site activity ticketing (POS profile); §9 columns *D2C mobile* / *retail lane*.

**Integrations.** Odoo (invoicing/settlement) · booking engine · notification engine ·
supplier portals 📋 · channel/OTA feeds 📋 (no commitment).

**Compliance & traceability.** Tourism authority registry/permits ⏳ · passenger manifest
obligations ⏳ · consumer terms & cancellation rules ⏳ · supplier contract evidence (WORM).

**Odoo-side alignment.** Service invoicing via seam; deposit/balance treatment ⏳ (DEC-3);
intermediation accounting (net vs gross) 📋 ⏳.

**Dependencies on generic platform:** booking engine · POS engine · Odoo seam · master-data
registry · notification engine · settings · evidence store.

### 4.21 `professional_services` — Professional & technical services (Phase 9)

**Definition & scope.** Legal, accounting, consulting, engineering, architecture and technical
studies: matters/projects, time & materials, deliverables, professional obligations.
Professional services & mandates appear in SRI general-regime materials; withholding
treatment ⏳ (DEC-3 — confirm, never assume).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Matters / projects | ⏳ | P1 | Matter = engagement unit (client, scope, team); status lifecycle |
| Time tracking | 🔨 | P1 | Hours capture per person/matter (WS4 HR engine ✅ building); timers & timesheets |
| Expenses & disbursements | ⏳ | P2 | Expense capture → billable vs absorbed (billing engine) |
| Rate cards & billing modes | ⏳ | P1 | Hourly/fixed/contingency-style arrangements 📋 (fiscal treatment of each ⏳ DEC-3) |
| Retainers & advances | ⏳ | P2 | Retainer balances → applied to invoices ⏳ |
| Deliverables & document management | ⏳ | P1 | Deliverable versions to WORM; client sharing (portal, §2) |
| Conflict & deadline tracking | 📋 | P3 | Statutory deadlines (legal sub-case), alerts (notification engine) |
| Client portal | ⏳ | P2 | Read-only matter status/documents (API/portal capability) |
| Sub-profession packs (legal/accounting/engineering) | 📋 | P3 | Vocabularies: case/filing (legal), accounts (accounting), studies (engineering) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-S1 | Engage | Client → engagement letter (WORM) → matter/project → team & rates |
| WF-S2 | Work & track | Time/expenses → matter ledger → WIP view |
| WF-S3 | Bill | Billing run → invoice via seam (withholdings ⏳ DEC-3) → clave de acceso |
| WF-S4 | Deliver | Deliverable → version → client acceptance event |
| WF-S5 | Close | Final bill → archive matter → retention policy (SFT-09) |

**POS applicability.** None at the till (n/a); **time & billing** surface (§9 *services/field
billing* column) — timers, quick-time entry on mobile.

**Integrations.** Odoo (invoices, withholdings ⏳) · calendar systems 📋 · e-signature 📋 ·
notification engine (deadline alerts).

**Compliance & traceability.** Professional guild registrations ⏳ · client confidentiality
(SFT-09 strong requirement) · deliverable evidence (WORM) · retention periods ⏳.

**Odoo-side alignment.** Services invoicing via seam (01 + retención 07 when applicable ⏳);
time→payroll optional (D3); fiscal configuration ⏳ (DEC-2).

**Dependencies on generic platform:** billing/time engine · event chain + evidence · master-data
registry · RBAC (partner/associate/staff) · portal · settings.

### 4.22 `education` — Education & training (Phase 9)

**Definition & scope.** Schools, academies, universities, tutoring and corporate training:
enrollments, courses & cohorts, attendance, grading, tuition billing, and
certificates/diplomas as evidence. MEN/SENESCYT registrations ⏳ (DEC-12).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Academic catalog (courses, programs) | ⏳ | P1 | Course/program master data; prerequisites; versioning |
| Enrollments & cohorts | ⏳ | P1 | Student = person master data; enrollment lifecycle; cohort grouping |
| Scheduling & attendance | ⏳ | P1 | Timetables (booking engine reuse); attendance capture (mobile) |
| Grading & progress | ⏳ | P1 | Assessments, grade books, progression rules |
| Tuition & billing | ⏳ | P1 | Fee schedules, installments → invoices via seam (educational document concept 📋 ⏳ DEC-3) |
| Certificates & diplomas | ⏳ | P2 | Certificate issuance → WORM evidence + verifiable references ⏳ |
| Teachers/staff & contracts | 🔨 | P1 | HR engine (SFT-27): contracts, hours, compliance pack |
| Learning content delivery | 📋 | P3 | LMS-style content (out of core scope — links/integrations 📋) |
| Parent/guardian portal | ⏳ | P2 | Guardian-linked records (minors: privacy rules — SFT-09 strong) |
| Institutional reporting | ⏳ | P2 | Attendance/performance reports to authorities ⏳ (format ⏳) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-U1 | Program setup | Program → courses → cohorts → teachers → timetable |
| WF-U2 | Enrollment | Applicant → enrollment → fee schedule → invoice/installments ⏳ |
| WF-U3 | Term execution | Attendance → assessments → grade book → progress events |
| WF-U4 | Certification | Completion checks → certificate (WORM) → alumni record |
| WF-U5 | Reporting | Period data → institutional reports (formats ⏳) |

**POS applicability.** Cashier/counter POS for walk-in fee payments (POS payment capture +
invoice via seam); bookstore/uniform sales = retail POS profile variant; §9 *services/field
billing* + *retail lane*.

**Integrations.** Odoo (tuition invoicing) · calendar/LMS 📋 · notification engine (absence
alerts) · portal (guardians) · ID card printers 📋.

**Compliance & traceability.** MEN/SENESCYT registrations & reporting ⏳ · minors' data
protection (SFT-09 strong requirement) · certificate authenticity (WORM evidence) · grading
records retention ⏳.

**Odoo-side alignment.** Tuition/service invoicing via seam; possible special educational
treatment ⏳ (**never assumed** — DEC-3); HR/payroll tie-in optional (D3).

**Dependencies on generic platform:** booking engine · billing/time engine · HR engine ·
master-data registry · event chain + evidence · portal · settings · notifications.

### 4.23 `health` — Health & human services (Phase 9)

**Definition & scope.** Clinics, hospitals, dental, physiotherapy, laboratories, veterinary
clinics, pharmacies (dispensing sub-case) and social care: patients, appointments, clinical
records, prescriptions, batch/serial drug traceability. MSP/ARCSA-type obligations ⏳
(DEC-12) — **never asserted as fact**.

| Module | Today | Priority | Notes |
|---|---|---|---|
| Patient registry | ⏳ | P1 | Patient = person master data with strict privacy scope (SFT-09 strong; clinical confidentiality) |
| Appointments & scheduling | ⏳ | P1 | Practitioners/rooms/equipment as resources (booking engine reuse) |
| Clinical records (encounters) | ⏳ | P1 | Encounters as chain events with access control; document attachments (WORM) |
| Prescriptions & dispensing | ⏳ | P2 | Prescription records; dispensing against drug lots (pharmacy sub-case) |
| Drug / device batch & serial traceability | ⏳ | P2 | Batch/serial genealogy engine reuse; expiry/FEFO; recall sets |
| Lab orders & results | ⏳ | P2 | Lab engine reuse (panels/analytes/COA); result delivery to clinicians |
| Billing & insurance claims | ⏳ | P1 | Fee schedules → invoices via seam; insurer claim documents 📋 ⏳ |
| Practitioner credentials | ⏳ | P1 | Licenses/registrations with expiry (HR engine) |
| Telemedicine encounters | 📋 | P3 | Remote encounter records (privacy-heavy) |
| Veterinary sub-case | ⏳ | P2 | Animal patients (livestock identities reuse), herd health links |
| Facility & equipment records | ⏳ | P2 | Equipment maintenance/calibration (manufacturing engine reuse) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-W1 | Register patient | Intake → consent (SFT-09) → patient record |
| WF-W2 | Encounter | Appointment → encounter (notes, orders) → clinical record event (access-controlled) |
| WF-W3 | Prescribe & dispense | Prescription → dispense drug batch → lot/serial recorded → patient link |
| WF-W4 | Lab loop | Order → sample (chain-of-custody) → result (analyte rows) → clinician review |
| WF-W5 | Bill & claim | Fee schedule → invoice via seam → insurer claim pack 📋 ⏳ |

**POS applicability.** Pharmacy counter POS (retail lane variant with batch/expiry capture);
clinic front-desk payment capture (services/field billing column); scales/medical devices via
adapters 📋.

**Integrations.** Odoo (invoicing) · LIS/EHR systems 📋 (integration, not replacement) ·
LIMS engine · notification engine (appointments) · insurers 📋 ⏳.

**Compliance & traceability.** MSP-type facility & practitioner registrations ⏳ · ARCSA-type
drug/device registry & batch traceability ⏳ · clinical confidentiality (SFT-09, strong) ·
drug recall sets (batch genealogy) · records retention ⏳.

**Odoo-side alignment.** Health-service invoicing via seam (document concepts 📋 ⏳ DEC-3);
pharmacy product lots in Odoo; insurer settlements ⏳.

**Dependencies on generic platform:** booking engine · LIMS · event chain + evidence · POS
engine (pharmacy) · master-data registry · RBAC + **enhanced access control for clinical
data** · settings · notifications.

### 4.24 `technology` — Technology & information services (Phase 9)

**Definition & scope.** Software, IT services, SaaS, data centers, digital agencies, media &
telecom services: subscriptions, projects, tickets/SLAs, usage metering, asset/config records.
Digital-service and telecom rules ⏳ (DEC-3); telecom registrations ⏳ where applicable.

| Module | Today | Priority | Notes |
|---|---|---|---|
| Subscriptions & plans | ⏳ | P1 | Plans, seats/usage, renewals; billing runs → Odoo (SaaS invoicing ⏳ treatment) |
| Projects & time | 🔨 | P1 | Project/matter engine reuse (professional_services pack shared — DEC-11) |
| Tickets & SLA | ⏳ | P1 | Ticket lifecycle, SLA clocks, escalation (notification engine) |
| Usage metering | ⏳ | P2 | Metered events (API calls, GB, hours) → rated to invoices |
| Assets & configuration (CMDB-lite) | ⏳ | P2 | Client assets/serials (master data + serial engine) |
| Managed services / monitoring links | 🔨 | P2 | Voyant/sensor seam patterns; status events for managed infrastructure |
| Support contracts | ⏳ | P2 | Contract terms (billing engine), coverage windows |
| Client portal | ⏳ | P2 | Ticket/status portal (API/portal capability) |
| Software license tracking | 📋 | P3 | License entitlements (serial engine) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-J1 | Onboard client | Contract/plan → assets/config → support contacts |
| WF-J2 | Ticket & resolve | Intake → triage (SLA clock) → resolution events → closure evidence |
| WF-J3 | Usage & bill | Metering → rating → invoice via seam (SaaS/digital treatment ⏳) |
| WF-J4 | Project delivery | Milestones → time capture → progress billing ⏳ |
| WF-J5 | Renewal | Renewal window → notification → plan change events |

**POS applicability.** None at the till (n/a); **time & billing** surface (§9 *services/field
billing* column); usage billing is batch, not POS.

**Integrations.** Odoo (subscription invoicing — mapping ⏳ DEC-2) · monitoring systems
(Voyant seam patterns) · e-signature 📋 · notification engine · portal/API (§2).

**Compliance & traceability.** Data protection (SFT-09 — strong; client data processing) ·
digital-service taxation ⏳ (incl. any foreign-provider concepts 📋 ⏳) · SLA evidence (WORM) ·
telecom registrations ⏳ where telecom.

**Odoo-side alignment.** Recurring invoicing via Odoo (subscription document mapping ⏳);
usage-rated lines ⏳; fiscal configuration ⏳ (DEC-2).

**Dependencies on generic platform:** billing/time engine · event chain + evidence ·
master-data registry · notification engine · portal/API · settings · RBAC.

### 4.25 `financial_insurance` — Financial & insurance services (Phase 10)

**Definition & scope.** Insurance brokers/agents, cooperative and bank **agents**, remittance
& payment agents, fintech operators: policies, collections, commissions, client records.
**Boundary (DEC-14): the platform provides operational software only** — it never holds funds,
never performs licensed financial activity, and never computes regulated financial products;
core banking/insurance systems remain external.

| Module | Today | Priority | Notes |
|---|---|---|---|
| Client registry (KYC records as evidence) | ⏳ | P1 | Client master data + KYC document attachments (WORM; strict privacy SFT-09) |
| Policies / products catalog | ⏳ | P1 | Insurance products/coverage catalog (master data); versioned terms |
| Policy lifecycle | ⏳ | P1 | Quote → issue → endorsements → renewals → claims hand-off |
| Collections & payment capture | ⏳ | P1 | Premium collections via POS payment capture + Odoo receipting ⏳ (document concepts 📋 ⏳) |
| Commissions & settlements | ⏳ | P2 | Commission rules → agent settlement → Odoo accounting ⏳ |
| Claims assistance | ⏳ | P2 | Claim intake → documentation pack (WORM) → insurer hand-off (external system) |
| Remittance/payment agency ops | ⏳ | P2 | Transaction records + identity capture — **regulated flow stays with licensed provider 📋 (DEC-14)** |
| Regulatory reporting support | ⏳ | P2 | Data exports for supervisory reporting ⏳ (formats never assumed) |
| Collections at agency counters | ⏳ | P2 | POS payment capture at counters (§9 services column) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-FIN1 | Client onboarding | Identity capture → KYC documents (WORM) → client record (privacy-scoped) |
| WF-FIN2 | Policy issue | Product → terms → premium → issue event → documents to client (portal) |
| WF-FIN3 | Collect | Premium due → collection (POS payment capture) → Odoo receipt/invoice ⏳ |
| WF-FIN4 | Claim assistance | Incident → claim pack → insurer submission (external) → status tracking |
| WF-FIN5 | Commission settle | Period sales → commission calculation ⏳ (rules configured, never hard-coded) → settlement in Odoo |

**POS applicability.** Agency counter payment capture only (§9 *services/field billing*
column); no product POS.

**Integrations.** Odoo (receipts/accounting) · insurer portals 📋 (external) ·
notification engine (renewal reminders) · e-signature 📋 · supervisory data exports 📋 ⏳.

**Compliance & traceability.** Supervisory-authority obligations for the *tenant* ⏳ (platform
is software supplier, not regulated entity — DEC-14) · KYC/AML data handling rules ⏳ (never
asserted; strict minimization per SFT-09) · policy/claim evidence (WORM) · financial-sector
taxation entirely ⏳ (specialist scope).

**Odoo-side alignment.** Collections/commissions in Odoo accounting ⏳; document concepts 📋
⏳ (DEC-3); product catalog mapping ⏳ (DEC-2).

**Dependencies on generic platform:** master-data registry · event chain + evidence · POS
engine (payment capture) · Odoo seam · RBAC + privacy controls · notification engine · settings.

### 4.26 `real_estate` — Real estate (Phase 8)

**Definition & scope.** Property development, sales/rental brokerage, property administration
and condominium (PH) administration: units & leases, quotas (alícuotas), owner billing,
maintenance. Rental/brokerage/sale fiscal concepts ⏳ (DEC-3).

| Module | Today | Priority | Notes |
|---|---|---|---|
| Property & unit registry | ⏳ | P1 | Buildings/units as master data + map (GIS reuse); unit attributes, areas |
| Listings & brokerage | ⏳ | P2 | Listings, viewings (booking engine), offers, commission agreements |
| Sales management | ⏳ | P2 | Reservation → contract → deed hand-off (external notary) — sale documents 📋 ⏳ |
| Leases & tenants | ⏳ | P1 | Lease terms, renewals, deposits, tenant records (privacy) |
| Rent & fee billing | ⏳ | P1 | Periodic rent/quota billing → invoices via seam (document concepts ⏳) |
| Condominium (PH) administration | ⏳ | P1 | Owners, alícuotas, assembly minutes (WORM), budgets |
| Maintenance & work orders | ⏳ | P2 | Work orders (construction/engineering engine reuse), vendor management |
| Owner statements & reporting | ⏳ | P2 | Per-owner income/expense statements (billing engine) |
| Utility charge-back | ⏳ | P2 | Metered utilities re-billed to tenants (utility engine reuse) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-RE1 | Onboard property | Building/units → owners/tenants → billing setup (rents/quotas) |
| WF-RE2 | Lease cycle | Lease → deposit → periodic billing → invoice via seam → payment capture |
| WF-RE3 | PH administration | Budget → quota billing → collections → assembly decisions (WORM) → owner statements |
| WF-RE4 | Maintenance | Request → work order → execution → vendor bill (Odoo) |
| WF-RE5 | Sale/lease brokerage | Lead → viewing → offer → commission event → documents 📋 ⏳ |

**POS applicability.** Counter payment capture for quota/rent payments (services column);
no retail POS.

**Integrations.** Odoo (billing/accounting) · GIS/map (properties) · property portals 📋 ·
notification engine (payment reminders) · utility metering (Voyant seam).

**Compliance & traceability.** PH (condominium) law records & assembly evidence ⏳ ·
lease/rental legal requirements ⏳ · municipal property valuations ⏳ · financial records
retention (WORM); privacy on owner/tenant data (SFT-09).

**Odoo-side alignment.** Recurring rent/quota billing via Odoo (document concepts ⏳ DEC-3);
vendor bills for maintenance; brokerage commissions ⏳.

**Dependencies on generic platform:** billing/time engine · GIS · master-data registry · event
chain + evidence · notification engine · Odoo seam · settings.

### 4.27 `entertainment` — Entertainment, recreation & culture (Phase 10)

**Definition & scope.** Cinemas, events, nightlife, gyms/sports clubs, parks and cultural
venues: tickets & capacity, memberships, events, concession POS. ICE on
entertainment/spectacles is a *possible* regime — **scope & rates ⏳ (DEC-3)**.

| Module | Today | Priority | Notes |
|---|---|---|---|
| Venue & capacity registry | ⏳ | P1 | Venues/spaces/zones as master data + map; capacity rules |
| Ticketing (reserved & general admission) | ⏳ | P1 | Ticket types, seat maps where applicable, sales via POS profile |
| Events & scheduling | ⏳ | P1 | Event instances (booking engine reuse), staffing, set-up notes |
| Memberships & subscriptions | ⏳ | P2 | Membership plans, check-in access, renewals (billing engine) |
| Concession POS (F&B, merchandise) | 🔨 | P1 | POS engine ✅ core reused (restaurant/retail packs shared — DEC-11) |
| Access control & scanning | ⏳ | P2 | QR/barcode scanning at entry (scan capability, §9) |
| Refunds & exchanges | ⏳ | P2 | Refund → credit note via Odoo ⏳; exchange rules |
| Performer/vendor settlements | 📋 | P3 | Box-office splits & settlements ⏳ (tax treatment ⏳) |
| Promotions & dynamic pricing | 📋 | P3 | Promo codes, dynamic pricing rules |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-EN1 | Set up event | Venue → date/capacity → ticket types → prices (tax config ⏳ DEC-3) |
| WF-EN2 | Sell tickets | POS/online sale → ticket issue (QR) → payment → invoice/receipt via seam ⏳ |
| WF-EN3 | Admit | Scan at entry → capacity tracking → incident notes |
| WF-EN4 | Concession | F&B/merch sale (POS profiles) → same fiscal hand-off (DEC-5) |
| WF-EN5 | Refund/adjust | Refund request → approval → credit note via Odoo ⏳ |

**POS applicability.** Ticketing POS + concession POS (§9 *retail lane* / *restaurant* columns
with ticketing variant 📋); mobile scanning; multi-venue support (DEC-4).

**Integrations.** Odoo (ticket/concession invoicing) · ticketing platforms 📋 ·
notification engine (event reminders) · access-control scanners 📋.

**Compliance & traceability.** Municipal event permits & capacity rules ⏳ · gaming authority
where applicable ⏳ (never assumed) · crowd-safety records · ICE/entertainment taxation ⏳
(DEC-3) · F&B food safety (inherited from `restaurant`).

**Odoo-side alignment.** Ticket & concession documents via seam (ticket document concept 📋
⏳ DEC-3); box-office settlements ⏳; establishment/venue mapping ⏳ (DEC-2).

**Dependencies on generic platform:** POS engine · booking engine · master-data registry ·
event chain + evidence · Odoo seam · notification engine · settings.

### 4.28 `services` — Other services, generic fallback (Phase 9)

**Definition & scope.** Any service activity not covered above: personal care, repair &
maintenance, laundry, cleaning, beauty, funeral, domestic staffing and similar (CIIU
Sección S-type activities ⏳). Deliberately minimal: contracts, time & piece work, invoicing
via Odoo — the fallback that guarantees the catalog covers *every* RUC activity.

| Module | Today | Priority | Notes |
|---|---|---|---|
| Contracts / service agreements | 🔨 | P1 | Contract lifecycle generalized from HR/workforce module (SFT-27) |
| Invoicing via Odoo | ✅ / 🔨 | P1 | `create_invoice` + `post_invoice` seam live in the Odoo contract ✅; service-line invoicing 🔨 |
| Time & piece work | 🔨 | P1 | Hours & destajo (piece-rate) capture (WS4) feeding billing/payroll |
| Appointments / visits (light) | ⏳ | P2 | Simple scheduling (booking engine reuse) for visit-based services |
| Minimal reporting | ⏳ | P2 | Hours, billed vs unbilled, contract status |
| Point-of-sale (counter services) | ⏳ | P2 | POS profile where services include retail (beauty/repair counters) |
| Customer records | ⏳ | P1 | Master-data customers + service history (event chain) |

**Defining workflows**

| ID | Workflow | Steps / behavior |
|---|---|---|
| WF-OS1 | Engage | Customer → contract/agreement → service plan |
| WF-OS2 | Deliver | Appointments/visits → time & piece capture → service events |
| WF-OS3 | Bill | Billing run → invoice via seam (withholdings on services ⏳ DEC-3) → clave de acceso |
| WF-OS4 | Close | Service close → satisfaction note → retention policy |

**POS applicability.** Counter POS for walk-in services/products (POS engine reuse);
**time & billing** surface for field services (§9 *services/field billing* column).

**Integrations.** Odoo (invoicing, optional payroll D3) · notification engine (appointment
reminders) · payment capture (POS engine).

**Compliance & traceability.** Activity-specific permits ⏳ · consumer rules ⏳ · service
evidence (WORM photos/signatures) · withholdings on services ⏳ (DEC-3 — never assumed).

**Odoo-side alignment.** Service invoicing via seam (01 + retención 07 when applicable ⏳);
payroll tie-in optional (D3); small-taxpayer regime concepts ⏳ (applicability ⏳ DEC-3).

**Dependencies on generic platform:** billing/time engine · POS engine (counter) · booking
engine (light) · HR engine · master-data registry · event chain + evidence · Odoo seam · settings.

---

## 5. Soma Market — the inter-farm B2B marketplace (network capability, v1.2)

> **Why this section exists.** The platform is not a collection of isolated tenants — it is a
> **network**: farms ↔ restaurants/hotels/retail ↔ distributors ↔ logistics. When a demand
> vertical is activated (`restaurant`, `hotel` F&B, `food_retail`, `wholesale_distribution`,
> `direct_to_consumer`, `food_beverage_manufacturing`), it can **purchase inventory from the
> active farms on the platform through the Soma Market** — the owner's example: 30 farms are
> active; a restaurant client needs vegetables; it buys from the network catalog ranked by
> **proximity, quality and price**. The lot's traceability chain then **crosses tenants**
> (farm events → buyer events — true farm-to-plate), which is precisely the trust story no
> single-tenant system can tell.

**Substrate.** The market runs entirely on the generic engines (§2/§3) and the locked
technology architecture — **Kafka events** (every market event is a tenant event),
**MinIO evidence** (certificates, COAs, dispatch/POD documents as WORM objects),
**Fabric anchoring** (market transactions are tamper-evident), and **Odoo as the fiscal
truth of every market transaction**. See `docs/30_ARCHITECTURE_AND_RESILIENCE.md`
(architecture & resilience document). **No new infrastructure is introduced by the market.**

### 5.1 Actors & roles

| Actor | Who | RBAC mapping | May do |
|---|---|---|---|
| **Market seller** | Owner/manager of a supply-side tenant (`agriculture`, `livestock`, `aquaculture_fishing`, `agri_processing` — plus manufacturing tenants selling surplus ⏳) | `can_manage`-level permission inside the seller tenant, scoped to `market.sell` | List products, set price/availability, quote, accept orders, dispatch, invoice via Odoo |
| **Market buyer** | Purchaser/manager of a demand-side tenant (`restaurant`, `hotel`, `food_retail`, `wholesale_distribution`, `direct_to_consumer`, `food_beverage_manufacturing`) | `can_manage`-level inside the buyer tenant, scoped to `market.buy` | Search, request/quote, order, receive into inventory, raise claims |
| **Logistics provider** | `transport_logistics` tenant or the seller/buyer themselves | `market.logistics` (optional) | Accept transport jobs, dispatch, POD capture |
| **Platform operator** | SYS ADMIN (platform staff) | SYS ADMIN role | Market settings, listing rules, fee/commission configuration ⏳ (DEC-16), moderation, dispute arbitration policy ⏳ (DEC-19) |

Cross-vertical note: within one multi-vertical tenant (§1.6), the **same user** may hold
`market.sell` on the farm side and `market.buy` on the restaurant side — self-trade between
one's own verticals is recorded as an **internal transfer**, not a market transaction (no
self-invoicing); the market is for *inter-company* trade (DEC-21/DEC-22).

### 5.2 Network product catalog (listing model)

Every listing is anchored to **real platform data** — lots, farm geometry, certifications and
lab results already stored per tenant. A listing without provenance cannot be published.

| Attribute | Meaning | Source of truth |
|---|---|---|
| Product identity | Crop/product name + unit (kg, box, unit, bunch…) | Seller master data (shared registry, DEC-22) |
| Grade / quality class | Grade scheme per product (e.g. Extra/First/Second, size counts) | Seller, with scheme registry (📋) |
| Price & basis | Price per unit/kg/box, currency, validity window, volume tiers ⏳ | Seller-set (DEC-18) |
| Availability & harvest windows | Predicted harvest dates, weekly volumes, seasonality | Seller's crop stage schedules (§4.1 packs) — **real schedule data** |
| Provenance | Farm (organization), sector/parcel, map link (GIS), cultivation method | Seller's land registry (§4.1) |
| Certifications | Organic, GlobalG.A.P., others; cannabis/hemp **only where legal** with license refs (§10.2) | WORM evidence store; verification status |
| Lab results | MRL/pesticide panels, quality metrics; COA references (LAB contract, 12-analyte panel) | LIMS engine (§3 R8); COA in MinIO |
| Lots offered | Lot refs actually available (FIFO allocation on order) | Seller inventory / POS engine |
| Lead time & minimum order | Harvest-to-delivery lead time, MOQ | Seller |
| Logistics options | Pickup at farm / seller delivery / third-party | Seller + logistics providers |
| Rating summary | Rolling seller rating (§5.8) | Market trust layer |

### 5.3 Sourcing & matching (ranking concept — specification, not code)

**Candidate filter (hard constraints):** product match · availability window overlaps the
buyer's need date · MOQ satisfiable · delivery feasible to the buyer's site · seller in good
standing (not suspended) · certifications required by the buyer (e.g. organic-only search).

**Ranking score (soft criteria — configurable weights per buyer):**

```
Score = wD · D + wQ · Q + wP · P        with wD + wQ + wP = 1
```

| Term | Measure | Direction | Notes |
|---|---|---|---|
| **D — proximity** | Normalized great-circle distance between buyer site and farm site: `d = haversine(buyer.Facility.geometry, farm.Facility.geometry)`; `D = 1 − (d / d_max)` clamped to [0,1] | Closer = higher | Uses the **real coordinates already in the platform** (Facility lat/lon geometry, geodesic engine) |
| **Q — quality** | Weighted composite: grade class + lab pass/COA freshness + certification strength + rolling rating | Higher = higher | Component weights configurable ⏳ |
| **P — price** | Normalized against the candidate set: `P = (p_max − p) / (p_max − p_min)` for the *landed* price (unit price + logistics fee ⏳ DEC-17) | Lower = higher | Per comparable unit basis |

**Tie-breakers (in order):** shorter lead time → higher rolling rating → fewer past claims.
**Defaults:** weight defaults and `d_max` are ⏳ **owner decision (DEC-16/DEC-18)** — recorded
as buyer-level settings, never hard-coded. The ranking is **explainable**: each result shows
its D/Q/P components so buyers can re-sort by any single criterion (e.g. "cheapest first",
"nearest first", "best quality first").

### 5.4 Purchase flow (end-to-end)

| ID | Step | Behavior | Chain events |
|---|---|---|---|
| MT-W1 | Discover & search | Buyer searches the network catalog (§5.2) with filters + ranking (§5.3) | market.search (optional audit) |
| MT-W2 | Request / quote (optional) | Buyer requests volume/price → seller quotes (validity window) → buyer accepts | market.rfq, market.quote |
| MT-W3 | Order | Buyer orders: product, lots (or "any conforming lot"), volume, date, logistics option, delivery site | **market.order** (both tenants) |
| MT-W4 | Farm fulfillment | Seller harvests/packs against the order (stage records already in its chain), allocates lots (FIFO engine), grades & packs | harvest/pack events + market.fulfill |
| MT-W5 | Dispatch & logistics | Pickup or delivery: dispatch event (guía 06 via Odoo ⏳), cold chain monitored (Voyant seam), POD captured (WORM) | **market.dispatch**, shipping/receiving classes |
| MT-W6 | Receipt into buyer inventory | Buyer receives: quantity/quality check vs order → lots enter buyer inventory **available to POS/menu/lanes immediately** | **market.receipt** + receiving |
| MT-W7 | Fiscal settlement | Seller issues factura 01 / guía 06 / retención 07 via Odoo; buyer records purchase + withholdings ⏳ (DEC-3). **Money never moves inside SMT** — Odoo owns the fiscal truth of every market transaction | market.settlement (references clave de acceso) |
| MT-W8 | Post-trade | Ratings (both directions), claims if any (§5.8), reconciliation of ordered vs received vs invoiced | market.rating, market.claim, `reconciliation` |

### 5.5 Cross-tenant traceability (the differentiator)

- **Chain continuation:** each tenant keeps its own hash chain, but the market stitches them:
  `market.dispatch` in the seller chain and `market.receipt` in the buyer chain carry the
  **same market transaction ID and lot references**, so the lot's CTE chain reads continuously
  from farm events (planting → harvest → pack) into buyer events (receipt → storage → dish or
  shelf → sale). This is **farm-to-plate across companies** — the capability single-tenant
  traceability systems cannot provide.
- **Recall blast radius:** a recall query on a lot returns **both** tenants' records: the
  seller's upstream (inputs, parcels, stages) and every buyer/downstream (market orders,
  receipts, dishes sold, retail lines). Notifications fan out to all counterparties
  (notification engine). Evidence (COAs, PODs, invoices) is pulled from the WORM store.
- **Integrity:** market events are ordinary hash-chained events per tenant **and** the market
  transaction pair is anchored (Fabric Merkle roots per the architecture & resilience
  document) — neither side can silently rewrite the trade.
- **Visibility is scoped (DEC-20):** buyers see seller provenance (farm, region/distance,
  certifications, lab results, ratings); sellers see buyer identity and order history only;
  full financials stay in each tenant's Odoo. Recall situations override scoping (safety
  first — full trace disclosure, audited).

### 5.6 Trust & quality layer

| Mechanism | Behavior | Status |
|---|---|---|
| Verified certifications | Certificates uploaded to WORM; verification status (self-declared / platform-verified ⏳ policy) shown on listings | 📋 spec |
| Verified lab results | COA references from the LIMS engine (12-analyte contract where applicable); pass/fail visible; stale COAs flagged | 📋 spec |
| Ratings (bilateral) | Buyer rates product/fulfillment; seller rates buyer reliability; rolling averages feed the Q term and tie-breakers (§5.3) | ⏳ |
| Claims & disputes | Quality/quantity/temperature claims → evidence (photos, POD, COA) → seller response → operator arbitration policy ⏳ (DEC-19) → refund/credit note via Odoo ⏳ | ⏳ |
| Recall linkage | Claims can escalate to recall sets (cross-tenant, §5.5) | ⏳ |
| Market transaction anchoring | Trade event pairs anchored on Fabric (architecture & resilience document) | ⏳ |

### 5.7 Logistics options

| Option | Flow | Modules used |
|---|---|---|
| Buyer pickup | Buyer collects at farm gate → acceptance event; may use buyer's own vehicle (no freight doc concepts ⏳) | POS/farm-gate + receiving |
| Seller delivery | Seller dispatches (own route) → POD | `wholesale_distribution`/`transport_logistics` modules (§4.14/§4.16) |
| Third-party logistics | Logistics tenant accepts job → dispatch → POD → billable freight ⏳ | `transport_logistics` (§4.16) |
| Cold chain | Temperature monitored end-to-end for perishables; excursion → disposition (reject/claim) | Voyant seam 🔨 + evidence WORM |

### 5.8 Market modules matrix

| Module | Today | Priority | Notes |
|---|---|---|---|
| Network product catalog & listings | ⏳ | P1 | §5.2 attribute set; listing lifecycle (draft/active/paused/sold-out) |
| Listing & seller tools | ⏳ | P1 | Publish from harvest inventory; price/availability windows; bulk listing |
| Search & matching (ranking) | ⏳ | P1 | §5.3 filters + configurable D/Q/P weights; explainable results |
| Request/quote (RFQ) | ⏳ | P2 | Optional negotiation step with validity windows |
| Ordering | ⏳ | P1 | Market orders with lot/FIFO allocation; counterparty records in both tenants |
| Fulfillment & logistics integration | ⏳ | P1 | Pickup/delivery, dispatch/receipt, POD; cold-chain monitoring 🔨 |
| Cross-tenant traceability stitching | ⏳ | P1 | Market transaction IDs linking both chains; recall blast radius (§5.5) |
| Odoo inter-company fiscal flow | ⏳ | P1 | 01/06/07 by seller, purchase + retentions ⏳ by buyer (§5.4 MT-W7) |
| Ratings & certifications | ⏳ | P2 | Bilateral ratings; verified certs/COAs (§5.6) |
| Disputes & claims | ⏳ | P2 | Claims workflow → arbitration policy ⏳ (DEC-19) → Odoo credit flow ⏳ |
| Market settings & operator console | ⏳ | P2 | SYS ADMIN: listing rules, fees/commission ⏳ (DEC-16), moderation, suspension |
| Market analytics | 📋 | P3 | Network supply/demand views, price trends (aggregate, privacy-safe) |

### 5.9 Dependencies on generic platform

- **Master-data registry + GIS** — provenance and proximity are only credible because farms,
  parcels and geometry are real registered data (§2, §3 R2/R9).
- **POS/inventory engine** — lots, FIFO allocation, receipt into buyer stock feeding POS/menu/lanes.
- **Event chain + WORM evidence + Fabric anchoring** — cross-tenant trust (architecture &
  resilience document: `docs/30_ARCHITECTURE_AND_RESILIENCE.md`).
- **Odoo finance seam** — every market trade's fiscal truth (factura/guía/retención ⏳).
- **Notification engine** — order status, dispatch/ETA, claims, recall fan-out.
- **RBAC + settings** — `market.sell` / `market.buy` / `market.logistics` scopes (§5.1);
  per-buyer ranking weights; operator settings.
- **LIMS engine** — verified quality (COAs) for the Q term.

### 5.10 Market tracking IDs (roadmap Phase 3.5)

| ID | Work package | Deliverable | Status |
|---|---|---|---|
| MT-1 | Network product catalog & listing model | §5.2 attribute set + listing lifecycle | ⏳ |
| MT-2 | Listing & seller tools (publish from harvest inventory) | Seller console screens + listing API | ⏳ |
| MT-3 | Search & matching (proximity/quality/price ranking) | §5.3 engine + explainable results UI | ⏳ |
| MT-4 | RFQ & ordering | Request/quote → market order → lot allocation | ⏳ |
| MT-5 | Fulfillment & logistics (pickup/delivery, cold chain) | Dispatch/receipt + POD + Voyant monitoring | ⏳ |
| MT-6 | Cross-tenant traceability stitching + recall blast radius | Market transaction IDs, chain join, recall fan-out | ⏳ |
| MT-7 | Odoo inter-company fiscal flow | 01/06/07 seller-side + purchase/retentions ⏳ buyer-side | ⏳ (DEC-3) |
| MT-8 | Trust layer (ratings, certifications, claims) | §5.6 mechanisms | ⏳ |
| MT-9 | Market settings & operator console | Fees/commission ⏳ (DEC-16), moderation, analytics 📋 | ⏳ |

---

## 6. SOMA NETWORK — membership & monetization model (owner's product architecture)

> **Who pays — the single most important rule of this section.** The **member/user pays** the
> subscription and the commission — **NOT Soma**. Soma provides all the services and the whole
> platform; the network's members (farms / sellers / buyers / drivers) pay to participate. No
> wording anywhere in this document may be read as Soma absorbing participation fees.

### 6.1 Concept & membership model

Any farmer or product seller — e.g. the farm managed by Adrian, **CADENA PEÑA** — **joins the
SOMA NETWORK** and thereby becomes part of the platform's commerce network, on the basis of
their industry vertical (§1). Joining is **monetized**: the member selects a plan (§6.3) and
pays to participate. What membership grants:

| Granted | Detail | Module ref |
|---|---|---|
| Market listing & catalog presence | Products discoverable in the network catalog | §5.2 (MT-1/MT-2) |
| Buyer discovery | Ranked placement by proximity / quality / price | §5.3 (MT-3) |
| Traceability anchoring | Lots & events in the hash chain + Fabric anchoring | §2/§3 · `docs/30` |
| Certifications display | Verified certs & COAs on listings | §5.6 (MT-8) |
| Assistant (Yachaq AI) | 24/7 agronomic & commercial assistance | WP5 AI assistant |
| POS & vertical modules | Per the tenant's activated verticals (§1.6) | §4 |

### 6.2 Membership lifecycle

`application → onboarding (RUC + vertical verification) → plan selection → active member →
renewals → suspension / churn`

| Stage | Behavior | Tracking |
|---|---|---|
| Application & onboarding | RUC + vertical verification (same wizard flow as tenant creation: RUC → industry → vertical details → users) | MEM-4 |
| Plan selection | Member picks plan tier + billing mode (§6.3) | MEM-1 |
| Active member | May sell/buy in Soma Market, list, be discovered | MEM-3 |
| Renewals | Annual default period ⏳; renewal invoicing via Odoo (§6.5) | MEM-4 |
| Suspension / churn | Non-payment, policy breach ⏳; market participation gated off | MEM-3/MEM-4 |

### 6.3 Plan & fee architecture — PlanConfig (DEC-16 RESOLVED)

**DEC-16 resolved (2026-12-08, owner): the membership/commission model is HYBRID and
configurable PER MEMBER.** The platform (or plan) chooses for each farm/member either a
**fixed fee** (e.g. USD 500/year) **or a percentage commission on that member's sales**. Both
modes are supported by the **same plan engine**; switching modes per member is allowed
(data-driven, versioned, audited). **Commission floors remain the only hard-set values**;
rates are otherwise AI-calibrated toward financial equilibrium (§6.6).

**PlanConfig — the per-member plan record (spec, data-driven; never hard-coded):**

| Field | Type | Rules |
|---|---|---|
| `billing_mode` | enum: `fixed` \| `percent_of_sales` | Per member (DEC-16); switch allowed — every switch is a versioned, audited change |
| `fixed_amount` | money / period | E.g. USD 500 / year ⏳ (example — owner-set per plan/region) |
| `percent_rate` | percentage of **that member's** sales | Engine-calibrated within policy bounds (§6.6); **floor-protected** |
| `percent_rate_floor` | percentage floor | **Hard-set — the only fixed economic value**; changed only by platform governance, never by the engine |
| `plan_tier` | Basic / Pro / Network ⏳ (example tiers) | Tier gates market features (MEM-3); per-vertical and per-plan configuration |
| `effective_from` / `version` | date / int | Every applied plan/rate carries version + effective date → historical transactions stay auditable |

**Additional plan dimensions (all data-driven, ⏳ owner/finance):** commission caps, trial
periods, regional/vertical pricing overrides, promo codes, subscription period (annual
default). Example fee tables (e.g. 2–5% commission ⏳) are **EXAMPLES/⏳**, not policy.

### 6.4 Soma as supplier to the network (platform-as-vendor)

Soma the company is **itself a vendor/seller** in the marketplace, supplying farmers what they
need to start and operate:

- **Seeds** — linked to the NET seed-bank registry (local seeds per region, origin + year).
- **Inputs such as JADAM** — the input catalog already models input systems
  (`jadam` / `permaculture` / `organic` / `miner
al`, `InputMaterial`); these are purchasable products in the Market.
- **Tools & supplies.**
- **Onboarding kits 📋** — when a new farm joins ("when they start"), Soma supplies starter
  seeds/inputs as a starter kit (spec-only pending DEC).

Implications: Soma-as-supplier is a **first-class seller node** in Soma Market (own RUC,
facturas via Odoo like any seller, §6.5); input materials + seed-registry items are purchasable
products bought by farms (the supply side of the market — distinct from the food-flow side
restaurants buy). **Governance:** Soma earns membership+commission **and** supplies inputs —
the double-role raises a conflict-of-interest question on **fair shelf placement in market
rankings**, tracked as **DEC-28** (platform-as-vendor governance).

### 6.5 Fiscal reality (Odoo owns the money)

The **platform is itself a company with a RUC** that issues **facturas for membership fees and
commissions** to member companies. Commission invoices **trigger on market settlements** (§5.4
MT-W7); all through the frozen Odoo document contract (01 factura / 06 guía / 07 retención ⏳
etc.). **Money never moves inside Soma** — invoicing and payments happen in Odoo. IVA treatment
of membership/commission income ⏳ **finance verification** (DEC-3; via the Odoo agent thread).

### 6.6 Dynamic economic engine (AI-calibrated)

1. **No hard-coded economic values — except commission FLOORS.** The only fixed parameters are
   the protected minimums (floors) for commissions (and worker pay floors, §6.7). Everything
   else varies.
2. **Commission rates and revenue-allocation percentages are DYNAMIC**, calculated by AI from
   real market data (volumes, prices, costs of cultivation/transport/packing/quality/logistics,
   seasonality, demand). The example split (purchase $100 → 15% SOMA platform / 85% chain →
   cultivation ~30%, transport ~20%, packing ~15%, quality ~10%, logistics ~10%) is an
   **ILLUSTRATIVE SNAPSHOT, not a fixed policy**.
3. **Objective: financial equilibrium.** The engine continuously adjusts rates toward a
   sustainable balance — fair to farmers/workers (who must receive real value), sustainable for
   the platform (membership + commission revenue), competitive for buyers. Equilibrium
   objectives (target margin bands, floor protection, volatility limits, change-rate limits so
   prices don't jump) are **configurable policy parameters ⏳ owner/finance review**.
4. **One economic engine — computed once, synced everywhere.** The same computed rates appear
   in market listings, contracts, invoicing (Odoo), the public transparency ledger and the
   assistant's answers — never divergent values in two places. Rates are **computed once,
   versioned, and published**; every applied rate carries its **version + effective date** so
   historical transactions stay auditable.
5. **Governance & transparency.** Rate changes follow the network's transparency rules
   (proposed publicly before acceptance; multi-person approval for important changes), every
   change is audit-logged + anchored (Fabric); AI recommendations are **explainable** (inputs →
   recommendation → decision); **floors are changeable only by platform governance decision,
   never by the engine**.

### 6.7 Network growth model & worked example

**Growth model:** ANY farmer/seller joins per vertical → each vertical's onboarding is the
wizard flow (RUC → industry → vertical details → users) **plus a membership plan**. One tenant
can be multi-vertical (§1.6) and holds **ONE membership covering its verticals** (or per-
vertical fees — sub-decision ⏳, tracked in MEM-1).

**Worked example (owner's):** **CADENA PEÑA** (RUC 1713488185001, `agriculture`,
cacao/coffee/banana) joins the network. Per the resolved DEC-16 model, the platform (or plan)
assigns this member **one** billing mode: **either** a fixed **USD 500 / year** **or** an
**X% commission on that member's market sales** (X = engine-calibrated within floor bounds,
§6.6). The member pays whichever mode applies; Soma supplies optional onboarding seeds/inputs
(§6.4) and issues facturas via Odoo (§6.5).

### 6.8 Marketplace linkage & commission accrual

- **Membership gates market participation** (DEC-16 resolution): listing, selling and discovery
  require active membership (MEM-3).
- **Commission accrues on the purchase flow** (§5.4): on settlement (MT-W7) the applicable
  PlanConfig mode determines the charge — `fixed` (no per-sale charge) or `percent_of_sales`
  (X% of that member's settled sales). Billing events → Odoo invoicing (MEM-2).

### 6.9 Membership, billing & economic-engine tracking IDs

| ID | Work package | Deliverable | Status |
|---|---|---|---|
| MEM-1 | Membership model & PlanConfig (plan/fee configuration) | §6.3 PlanConfig engine: `{billing_mode: fixed \| percent_of_sales, fixed_amount, percent_rate with floor}` per member; per-vertical/per-plan config; versioned/audited mode switches | ⏳ |
| MEM-2 | Billing events → Odoo invoicing seam | Membership + commission facturas on settlement | ⏳ |
| MEM-3 | Plan gating of market features | Membership gate on listing/buying/discovery | ⏳ |
| MEM-4 | Renewals, suspension & churn | Lifecycle state machine + admin | ⏳ |
| MEM-5 | Admin screens for plans (SYS ADMIN) | Plan/member management console | ⏳ |
| BILL-1 | Dynamic rate engine | AI-calibrated commission & allocation rates (§6.6) | ⏳ |
| BILL-2 | Equilibrium policy parameters | Margin bands, volatility/change-rate limits | ⏳ |
| BILL-3 | Rate versioning & publishing seam | One rate source → listings/contracts/Odoo/ledger/assistant | ⏳ |
| BILL-4 | AI recommendation pipeline | Market data + Voyant cost signals → explainable recs | ⏳ |
| BILL-5 | Floor governance | Floors change only by governance decision | ⏳ |

### 6.10 Economic-engine legs: restaurants & logistics + network equilibrium

The dynamic economic engine (§6.6) is **one calibrated equation across the whole chain** —
from farm gate to plate — with each participating leg as a member whose economics are engine-
priced. All rates remain AI-calibrated within floors (§6.6); the splits below are structure,
not fixed values.

**Restaurants leg (demand-side members).**
- **Membership:** restaurant members pay per plan (§6.3) — the member pays, never Soma.
- **Spot purchasing:** priced by the dynamic engine (§6.6) — no fixed price.
- **Sponsorship (deliberate FIXED-price exception):** a sponsored restaurant contract may
  hold a **fixed price even if fuel or the dollar changes** — a controlled exception to
  dynamic pricing, with governance parameters (max deviation, duration, sponsor approval)
  **⏳ owner/finance** (DEC-29).
- **POS/menu economics are engine inputs:** food cost, plate price and margin feed the
  calibration — the farm-gate→plate equation is **one calibrated model**, not two.

**Logistics leg (drivers & logistics companies as members).**
- **Drivers and logistics companies join as members** — a "cargo taxi" for the network.
- **Dynamic pay** from distance, load, **cold-chain** (Voyant telemetry), fuel and
  seasonality — engine-priced (§6.6).
- **Worker pay FLOORS protect minimum pay** — "who works, receives." Floors are the only
  hard-set values and change only by governance (§6.6 point 5 / BILL-5).
- **Delivery performance feeds trust scores** (§5.6 / MT-8).
- **Driver payouts** settle through Odoo (§6.5).
- **Delivery fee is a revenue-split component** — logistics takes its calibrated share.
- **Two variants:** company fleets vs independent drivers.

**Network equilibrium equation.** One calibrated balance across every chain:

`farm gate · packing · quality · transport · logistics · platform cut · buyer price`

applied uniformly to **food, inputs, seeds and services** so no leg is starved and no buyer is
priced out.

**LOG tracking rows (logistics & engine legs):**

| ID | Work package | Deliverable | Status |
|---|---|---|---|
| LOG-1 | Dynamic delivery-fee engine | Distance/load/cold-chain/fuel/seasonality pricing (§6.6) | ⏳ |
| LOG-2 | Driver payout floors | Minimum-pay protection ("who works, receives") | ⏳ |
| LOG-3 | Sponsorship fixed-price governance | Fixed-price exception + deviation/period params ⏳ (DEC-29) | ⏳ |
| LOG-4 | Restaurant member plans | Demand-side plan pricing + POS/menu economics as engine inputs | ⏳ |
| LOG-5 | Fleet vs independent driver payouts | Company vs independent settlement via Odoo (§6.5) | ⏳ |

---

## 7. SOMA network model (source of truth: soma.lat)

> This section transcribes the **SOMA network model** as published at **soma.lat** — the
> platform's product source of truth. Only the **verified concepts** below are recorded; nothing
> is added beyond them. Each concept is mapped to the platform modules that implement it and to
> a tracked **NET** row.

**1. Two-crop model.** Each farm runs a **medicinal cannabis financial engine** alongside
**food crops** — cannabis funds the network while food feeds it. Agronomy follows
permaculture: **rotation, rainwater, living soil**. → Modules: crop packs (§4.1 / SFT-29),
cannabis license gates (§10), sustainability engine. **NET-1.**

**2. Participants.** Farms · workers · buyers · drivers · platform. **"Te registras una sola
vez"** — one single registration for the whole network (multi-role by design, §1.6 / DEC-21).
Work is taken by **proximity, oficio (trade), and confianza ganada (earned trust)**; workers
are paid **per hour, per box, or per task**. → Modules: identity (CORE-1), work marketplace
(SomaWork / NET-3), trust scores (§5.6). **NET-2.**

**3. Radical money transparency.** Every payment is **written, visible and unchangeable**; an
**anonymized public ledger** shows flows. Prices are **proposed publicly before acceptance**;
**important payments require multi-person approval** (DEC-26); **only real work is paid**. The
$100 → 15% SOMA / 85% chain (~30/20/15/10/10) split is an **illustrative snapshot only** — the
dynamic engine computes real values (§6.6). → Modules: transparency ledger (CORE-10 / public
view DEC-27), Fabric anchoring (docs/30). **NET-3.**

**4. Farm sponsorship.** Annual contract, **fixed price**, guaranteed supply, ~30% purchasing
replacement, **3-month trial**, menu-story provenance. → Modules: sponsorship (LOG-3 / DEC-29),
traceability provenance (§5.2). **NET-4.**

**5. Home buyers.** Weekly baskets for **2 / 4 / 6 persons**, plus à-la-carte, with **24–48h
delivery**. → Modules: baskets/subscriptions (SomaMarketplace), logistics (SomaLogistics). **NET-5.**

**6. Affiliated POS ("etiqueta naranja").** Affiliated stores carry the **orange label**,
SOMA menus, **mobile markets** and resellers. → Modules: SomaRetailPOS / SomaRestaurantManager
affiliation, market (§5). **NET-6.**

**7. Food stamps ("sellos de comida").** **1 stamp = 1 product**, redeemable **anywhere
affiliated**, **valid forever**. Legal/fiscal status **⏳ finance verification** (DEC-25). →
Modules: food-stamp currency module, POS redemption. **NET-7.**

**8. Seed bank.** **Every farm** holds a seed bank of **local seeds per region** (Costa /
Amazonía / Andes), recording **origin + year**, **shared** across the network. → Modules:
SomaSeedBank, seed registry (CORE-4 / NET), Soma-as-supplier (§6.4). **NET-8.**

**9. SOMA Assistant = Yachaq AI.** 24/7 assistant at **yachaq.ai**: **photo diagnosis**,
nutrient recommendations, **nearest-input sourcing**, mentor, **WhatsApp** entry. Related:
**SomaTech LAT (somatech.dev)**, **CannaChain (cannachain.co)**. → Modules: AI agent API (§8.5),
Yachaq AI admin (CORE-13). **NET-9.**

**10. Constitutional promises.** Of all / for all · knowledge free forever · land is for
growing · nothing wasted · diversity · who works, receives. These are the network's
non-negotiable invariants and are encoded as governance floors (§6.6) and engine objectives.
**NET-10.**

**NET tracking rows:**

| ID | soma.lat concept | Implementing modules | Status |
|---|---|---|---|
| NET-1 | Two-crop model (cannabis engine + food crops; permaculture) | Crop packs (§4.1/SFT-29), license gates (§10), sustainability | 📋 → ⏳ |
| NET-2 | Participants + single registration ("te registras una sola vez") | CORE-1 identity, SomaWork, trust scores (§5.6) | 📋 → ⏳ |
| NET-3 | Radical money transparency + anonymized public ledger | Transparency ledger (CORE-10), Fabric (docs/30), DEC-26/DEC-27 | 📋 → ⏳ |
| NET-4 | Farm sponsorship (fixed price, guaranteed supply, trial) | SomaMarketplace sponsorship, traceability (§5.2), DEC-29 | 📋 → ⏳ |
| NET-5 | Home buyers (weekly baskets 2/4/6, à-la-carte, 24–48h) | SomaMarketplace baskets, SomaLogistics | 📋 → ⏳ |
| NET-6 | Affiliated POS ("etiqueta naranja", SOMA menus, mobile markets) | SomaRetailPOS / SomaRestaurantManager affiliation | 📋 → ⏳ |
| NET-7 | Food stamps ("sellos de comida"; 1 stamp = 1 product, forever) | Food-stamp currency module, POS redemption, DEC-25 | 📋 → ⏳ |
| NET-8 | Seed bank (local seeds per region, origin + year, shared) | SomaSeedBank, seed registry (CORE-4), §6.4 supplier | 📋 → ⏳ |
| NET-9 | SOMA Assistant = Yachaq AI (photo diagnosis, WhatsApp) | AI agent API (§8.5), Yachaq admin (CORE-13) | 📋 → ⏳ |
| NET-10 | Constitutional promises (of all/for all; who works, receives) | Governance floors (§6.6), engine objectives | ✅ spec |

> **SOMA MARKET linkage & DEC updates (v1.4):** the market section (§5) is governed by these
> model points — **revenue-allocation governance (DEC-24)**, **food-stamp legal/fiscal status
> (DEC-25)**, **payment multi-approval thresholds (DEC-26)**, **public anonymous-transparency
> view scope (DEC-27)**, and **sponsorship-contract model (DEC-29)**. The **single-registration**
> principle updates §1.6 and **DEC-21**.

---

## 8. SomaNetworkCore & specialized modular systems (generic administration core)

> **Naming architecture.** The platform is one kernel plus many vertical products. The **generic
> administration core** is the product-agnostic platform kernel, named **`SomaNetworkCore`**. Each
> vertical is a **named modular product** — a bundle of the same codebase's modules (docs/30:
> feature activation, **no microservice sprawl**). This section is the scope basis for the
> execution board (`docs/35`).

### 8.1 Naming architecture & product naming table (28 verticals)

**Kernel:** `SomaNetworkCore` — the shared platform kernel (identity, membership/billing,
master data, documents/evidence, traceability kernel, market administration, operations, and the
extension points below). **Zero vertical logic lives in the kernel** — only generic extension
points: **generic POS kernel, contracts, billing, catalog**.

**Vertical products = module bundles**, composed by **industry → verticals → plan → modules**
(§8.7). Every product is the **same codebase** with feature activation (docs/30) — not separate
services.

| Product name | Vertical code (`catalog`) | Module IDs (bundle) |
|---|---|---|
| **SomaFoodTracking** ✅ (current repo) | `agriculture` | FARM, CROP-PACKS (`ban_*`/`cof_*`/`cac_*`), HARVEST, GENEALOGY, HR-127..130, LAB, CANNABIS-GATE |
| **SomaLivestock** 📋 | `livestock` | LIVESTOCK-HERD, FEED, ANIMAL-HEALTH, TRACE, HR |
| **SomaAqua** 📋 | `aquaculture_fishing` | AQUA-POND, FEED, STOCKING, HARVEST, TRACE, HR |
| **SomaExtract** 📋 | `mining_quarrying` | EXTRACTION, STOCKPILE, ROYALTY-LOGS, HSE, HR |
| **SomaPetro** 📋 | `oil_gas` | UPSTREAM-LOGS, CUSTODY-METERING, HSE, HR |
| **SomaProcess** 📋 | `agri_processing` | PROCESS-LINE, LOT-GENEALOGY, QUALITY, BOM, WAREHOUSE |
| **SomaFoodManufacturing** 📋 | `food_beverage_manufacturing` | MRP, BOM, BATCH/SERIAL, QUALITY, LOT-GENEALOGY, FDA/EUDR |
| **SomaManufacturing** ✅ (named) | `manufacturing_general` | MRP, BOM, WORK-ORDERS, QUALITY, MAINTENANCE, HR |
| **SomaUtilities** 📋 | `energy_utilities` | METERING, ASSET-REGISTRY, BILLING-SUPPORT, HSE |
| **SomaBuild** 📋 | `construction` | PROJECT-COSTS, CERTIFICATIONS, RETENTIONS, HSE, HR |
| **SomaRetailPOS** ✅ (named) | `food_retail` | LANE-POS, SCALES, FEFO/EXPIRY, MULTI-LANE, SHIFT/Z-REPORT |
| **SomaRetail** 📋 | `retail_general` | LANE-POS, RETURNS, PROMOTIONS, INVENTORY |
| **SomaAuto** 📋 | `automotive` | WORKSHOP-JOBS, PARTS, SERVICE-HISTORY, HR |
| **SomaWholesale** 📋 | `wholesale_distribution` | WAREHOUSE, PICK/PACK, ROUTE-DELIVERY, COLD-CHAIN, INVOICING |
| **SomaDirect** 📋 | `direct_to_consumer` | BASKETS (2/4/6), À-LA-CARTE, 24–48h DELIVERY, SUBSCRIPTIONS |
| **SomaLogistics** ✅ (named) | `transport_logistics` | FLEET, ROUTING, COLD-CHAIN (Voyant), POD (WORM), DRIVER-PAYOUT |
| **SomaTransit** 📋 | `passenger_transport` | TICKETING, ROUTES, FLEET, HR |
| **SomaRestaurantManager** ✅ (named) | `restaurant` | KDS, CASHIER-POS, MENU/BOM (food cost), TABLES, RESERVATIONS, SPLIT-BILLS |
| **SomaHotelManager** ✅ (named) | `hotel` | ROOMS, RESERVATIONS, FOLIO, HOUSEKEEPING, OUTLET-POS |
| **SomaTourism** 📋 | `tourism_services` | BOOKINGS, ITINERARIES, COMMISSIONS, HR |
| **SomaPro** 📋 | `professional_services` | ENGAGEMENTS, TIME-SHEETS, BILLING-SUPPORT, HR |
| **SomaEdu** 📋 | `education` | ENROLLMENT, ATTENDANCE, CERTIFICATES, HR |
| **SomaHealth** 📋 | `health` | PATIENT-RECORDS (🔒 privacy), APPOINTMENTS, HR |
| **SomaDigital** 📋 | `technology` | PROJECTS, SUBSCRIPTIONS, TICKETS, HR |
| **SomaFinance** 📋 | `financial_insurance` | OPERATIONAL-ONLY (DEC-14: no funds/regulated computation), KYC-DATA (SFT-09) |
| **SomaEstate** 📋 | `real_estate` | LISTINGS, LEASES, MAINTENANCE, HR |
| **SomaVenue** 📋 | `entertainment` | TICKETING, CONCESSION-POS, EVENTS, HR |
| **SomaServices** 📋 | `services` | GENERIC fallback bundle (shared packs §3) |

**Cross-vertical network products (not a single catalog code):**

| Product name | Scope | Module IDs |
|---|---|---|
| **SomaMarketplace** ✅ (named) | Buyer-facing market (Soma Market §5) | MT-1..MT-9, SPONSORSHIP (NET-4), BASKETS (NET-5) |
| **SomaSeedBank** ✅ (named) | Seed registry (NET-8) | SEED-REGISTRY (CORE-4), ORIGIN/YEAR, SHARING |
| **SomaWork** ✅ (named) | Work marketplace (NET-2, HR-127..130) | WORK-OFFERS, PROXIMITY/OFICIO/CONFIANZA, PAYOUTS |
| **SomaNetworkCore** ✅ (named) | The kernel (§8.2) | CORE-1..CORE-15 |

> Names marked ✅ are **fixed by the owner**; 📋 names are **proposed** and await owner
> confirmation (DEC-23 tracks naming + codebase topology as one decision).

**Four architecture rules (normative):**
1. **Products are module bundles** composed by **industry → verticals → plan → modules** (§8.7).
2. **Zero vertical logic in SomaNetworkCore** — only extension points (generic POS kernel,
   contracts, billing, catalog).
3. **One economic engine, one event log, one marketplace, one assistant** — shared across all
   products (§6.6, docs/30 Kafka, §5, §8.5).
4. **Same codebase, feature activation** (docs/30) — "modularized" means module toggles, **not
   microservice sprawl**.

### 8.2 SomaNetworkCore kernel — core module inventory (CORE-1..CORE-15)

The generic administration core every tenant receives regardless of vertical. Each module below
carries the **deep spec fields** (§8.9): purpose · entities/fields · API/actions · permissions
(SpiceDB relations §8.3) · events (Kafka) · evidence (MinIO) · Odoo touchpoints ·
prediction/AI touchpoints · acceptance criteria · tracked IDs.

| ID | Core module | Purpose (deep summary) | Verticals | Status |
|---|---|---|---|---|
| CORE-1 | Identity & access | Multi-role **one registration** ("te registras una sola vez", NET-2), users, roles, SYS ADMIN, tenant/RUC binding | all | 🔨 |
| CORE-2 | Membership & billing admin | PlanConfig (§6.3), floors governance, dynamic-engine versioning/publishing (BILL-3), MEM-1..MEM-5 | all | ⏳ |
| CORE-3 | Master-data admin | Shared People/Customer/Product registry (DEC-22), InputMaterial systems (`jadam`/`permaculture`/`organic`/`mineral`), seed registry (NET-8), frozen code lists (CIIU, metric keys, LAB analytes, stage keys) | all | ⏳ |
| CORE-4 | Documents & evidence | MinIO WORM + templates; certifications, COAs, contracts, POD | all | 🔨 |
| CORE-5 | Traceability kernel | Hash chain, CTE events, Fabric anchoring, verify-chain, recall blast radius (§3 R-genes) | all | 🔨 |
| CORE-6 | Market administration | Matching config, platform-as-vendor (DEC-28), transparency view (DEC-27) | all | ⏳ |
| CORE-7 | Notifications | Email/WhatsApp/push; job and event alerts | all | ⏳ |
| CORE-8 | Job monitoring | Async workers, queues, retries, DLQ | all | ⏳ |
| CORE-9 | Audit | Immutable audit log; acting-for; every write attributable | all | 🔨 |
| CORE-10 | Settings & feature flags | Per-tenant module toggles (§8.7), plan gating (MEM-3) | all | ⏳ |
| CORE-11 | API & portal | REST + portal (apps/portal), public marketplace/portal surfaces | all | 🔨 |
| CORE-12 | AI assistant admin (Yachaq AI) | Tool registry (§8.5), grounding (MinIO vectors), rate limits, model config | all | ⏳ |
| CORE-13 | Reporting | Dashboards, exports, per-vertical reports | all | ⏳ |
| CORE-14 | Export & e-accounting | Electronic accounting export, Odoo sync (§6.5) | all | ⏳ |
| CORE-15 | **SpiceDB authorization layer** | Relationship-based access control across all modules (§8.3) | all | 🔨 (from Voyant seam) |

### 8.3 SpiceDB authorization layer (CORE-15) — relationship schema & permissions

The authorization layer is a **first-class core module**, mirroring the Voyant stack
(`schema.zed`, `SpiceDBClient.check_permission`, `spicedb_rbac.py`,
`deploy_spicedb_schema.py`; docs/30 seam). SomaFoodTracking **consumes** this seam.

**Relationship schema (definitions & resource kinds).** Namespaced by **tenant/RUC** as the
hard isolation boundary:

- **Principals:** `user` (a person, one registration), `service` (API/AI agent), `group`.
- **Tenant/RUC namespace:** every resource lives under `tenant:<RUC>`; **no cross-tenant access
  without explicit grant** (DEC-7). The RUC boundary is a **namespace rule** — checks are always
  evaluated within one tenant namespace.
- **Scopes:** `vertical` (catalog code), `module` (CORE-*/vertical module).
- **Resource kinds:** `farm`, `parcel`, `lot`, `harvest`, `order`, `invoice`, `listing`,
  `device`, `sensor`, `work_offer`, `contract`, `evidence`, `report`.
- **Relations on a resource:** `owner` (org admin), `manager`, `worker`, `buyer`, `driver`,
  `viewer`, `platform_admin` (SYS ADMIN).

**RBAC mapping (multi-role).** A user may hold several roles across scopes — e.g. the same
person is `worker` on one farm, `buyer` in their restaurant tenant, `driver` in logistics
(DEC-21). Effective permission = **vertical scope × role × module**.

**Implementable permissions matrix (role × resource × action):**

| Role | farm | parcel | lot | harvest | order | invoice | listing | device | work_offer |
|---|---|---|---|---|---|---|---|---|---|
| owner | CRUD | CRUD | CRUD | CRUD | CRUD | approve | CRUD | CRUD | CRUD |
| manager | RW | RW | RW | RW | RW | read | RW | RW | RW |
| worker | read | read | RW (log) | RW (log) | read | — | read | read | apply |
| buyer | read (public) | — | read (trace) | — | RW (buy) | read (own) | read | — | — |
| driver | read (route) | — | read (delivery) | — | RW (deliver) | — | — | read (assigned) | accept |
| viewer | read | read | read | read | read | — | read | read | read |
| platform_admin | CRUD | CRUD | CRUD | CRUD | CRUD | CRUD | CRUD | CRUD | CRUD |

**Check vs expand.**
- **`check_permission`** — point check at the **API boundary** and the **AI tool boundary**
  (§8.5): *may principal P do action A on resource R?* This is the hot path.
- **`expand`** — enumerate the permission tree for **admin consoles and audits** (who can access
  this lot?), used for review and revocation, not for per-request gating.

**Consistency (ZedTokens).** After any relationship write, subsequent reads use the returned
**ZedToken** for **read-your-writes consistency** (`fully_consistent=True` on critical checks),
so a permission grant is visible immediately to the next check.

**Where checks happen.** Every API handler and every AI tool call performs a SpiceDB check
**as the asking user** — the AI assistant **never exceeds the human's rights** (§8.5).

### 8.4 Prediction modules on Voyant (PRED-1..PRED-7)

Predictions consume the **Voyant sensor-data system of record** (docs/30 seam). Data sources are
the confirmed Voyant surfaces: **`voyant.sensor.aggregates`**, **`voyant.windowed_aggregation.v1`**
(`voyant_windowed_aggregation`), and rollup APIs (`GET /v1/ingestion/readings/{sync,latest,stats,rollup}`).
Model class is stated **honestly** per module — where a model is not yet validated it is **⏳**.

| ID | Prediction | Inputs | Outputs | Data source | Model class | Consumers |
|---|---|---|---|---|---|---|
| PRED-1 | Yield | Stage schedules (§4.1 packs), NDVI/biomass, weather, historical yield | Expected yield per parcel/lot + confidence | `voyant.sensor.aggregates`, farm events | Statistical (regression) ⏳→ ML | Farm screens, market engine (§6.6), assistant |
| PRED-2 | Harvest window | Crop stage, degree-days, moisture trend | Predicted harvest dates + weekly volumes | `voyant.windowed_aggregation.v1`, stage schedules | Statistical (thermal-time) ✅ rule-based | Market listings (§5.2), baskets (NET-5) |
| PRED-3 | Irrigation need | Soil-moisture trend + **ETo** (evapotranspiration), forecast | Water need per parcel + schedule | `voyant.sensor.aggregates`, rollup API | Physical model (water balance) ⏳ | Farm screens, assistant, sustainability |
| PRED-4 | Pest & disease risk | Weather, scouting records, degree-days | Risk index per plot/crop | `voyant.windowed_aggregation.v1`, scouting | Degree-day rules ✅ → ML risk ⏳ | Farm screens, assistant (photo diagnosis §8.5) |
| PRED-5 | Quality | Cacao moisture/fermentation, temp/humidity, lab history | Quality grade + defect risk per lot | `voyant.sensor.aggregates`, LAB (CORE-3) | Statistical ⏳ | Market (§5.6), COA (CORE-4) |
| PRED-6 | Demand / price | Market orders, seasonality, listings, external price signals ⏳ | Demand forecast + price bands | Soma Market (§5), engine (§6.6) | ML (forecasting) ⏳ | **Dynamic economic engine (§6.6)**, market |
| PRED-7 | Delivery time | Distance, load, cold-chain telemetry, traffic ⏳ | ETA per shipment | `voyant.sensor.aggregates`, logistics | Statistical ⏳ | SomaLogistics, buyers, trust (§5.6) |

### 8.5 AI agent API (CORE-12) — tool contract & tool registry

The AI assistant (**Yachaq AI**, NET-9) is a **first-class core module** exposing **tool-calling
over `SomaNetworkCore`**. Entry points: streaming chat in-app and **WhatsApp** (soma.lat).

**Tool contract (normative):**
- **Authorization:** every tool runs a **SpiceDB check as the asking user** (§8.3) — the assistant
  **never exceeds the human's rights**. Service principals are separate `service` entries.
- **Audit:** full audit with **acting-for** attribution (`acting_for: <user>`, tool, args hash,
  result, ZedToken) into CORE-9 (+ Fabric anchor).
- **Streaming:** chat streams tokens; tool calls are transparent (name + args shown).
- **Idempotency:** every mutating tool accepts an **idempotency key**; replays return the original
  result. Reads are naturally idempotent.
- **Rate limits:** per-user and per-tenant limits (CORE-12), with stricter caps on mutating tools.
- **Grounding/RAG:** knowledge tools retrieve from **MinIO vectors** (guides, manuals, crop packs)
  to ground answers; citations returned.
- **Photo diagnosis:** `diagnose_plant(image)` → disease/pest diagnosis + **nearest-input
  sourcing** (market, §6.4) + nutrient recommendation (PRED-4).
- **Registration convention:** a module agent **registers tools** via the tool registry decorator
  (`@register_tool`), declaring `name · module · permission relation · side_effects · idempotency
  · audit class`. Registered tools appear in the table below — this is how module workstreams add
  capability without touching the assistant core.

**AI tool registry (`tool name · module · permissions · side effects · idempotency key · audit`):**

| Tool name | Module | Permission (SpiceDB) | Side effects | Idempotency key | Audit |
|---|---|---|---|---|---|
| `register_harvest` | SomaFoodTracking (HARVEST) | `harvest.rw` on lot | Creates harvest + CTE | `harvest_id` | acting-for |
| `create_order` | SomaMarketplace (MT-4) | `order.create` | Market order + lot allocation | `order_id` | acting-for |
| `search_market` | SomaMarketplace (MT-3) | `listing.read` | none (read) | n/a | acting-for |
| `emit_invoice` | Odoo bridge (§6.5) | `invoice.approve` | Odoo factura 01 + clave de acceso | `invoice_id` | acting-for + fabric |
| `query_traceability` | CORE-5 | `lot.read` | none (read) | n/a | acting-for |
| `verify_chain` | CORE-5 | `lot.read` | none (read) | n/a | acting-for |
| `predict_yield` | PRED-1 | `report.read` | none (read) | n/a | acting-for |
| `get_prediction` | PRED-2..PRED-7 | `report.read` | none (read) | n/a | acting-for |
| `offer_work` / `apply_work` | SomaWork (NET-3) | `work_offer.rw` | Work offer/application | `offer_id` | acting-for |
| `diagnose_plant` | CORE-12 (photo) | `report.read` + `listing.read` | none (read) | n/a | acting-for |
| `knowledge_search` | CORE-12 (RAG) | `report.read` | none (read) | n/a | acting-for |
| `create_sponsorship` | SomaMarketplace (NET-4) | `contract.create` | Sponsorship contract | `contract_id` | acting-for + fabric |
| `redeem_food_stamp` | Food-stamp (NET-7) | `stamp.redeem` | Stamp redemption | `redemption_id` | acting-for |

### 8.6 Specialized module registry (vertical bundles)

Composition target of §8.1/§8.7. `depends-on` lists module IDs (CORE-* or other bundle modules).

| Module ID | Name | Vertical(s) | Depends-on | Status |
|---|---|---|---|---|
| FARM | Farm & land/parcel management | agriculture (+ all agri) | CORE-1, CORE-3 | ✅ |
| CROP-PACKS | Crop/process packs (`ban_*`/`cof_*`/`cac_*`, `hmp_*`/`can_*`) | agriculture | FARM, CORE-3 | 🔨 |
| HARVEST | Harvest & lot creation | agriculture | FARM, CORE-5 | ✅ |
| GENEALOGY | Lot genealogy (parent/child) | agriculture, processing | CORE-5 | ✅ |
| CANNABIS-GATE | Cannabis license gates (Lic.1–7, §10) | agriculture (cannabis) | CORE-1, CORE-5 | 📋 → ⏳ |
| HR-LABOUR | HR & piece-rate (FR-SFT-127..130) | all | CORE-1, CORE-3 | 🔨 |
| LAB | LIMS 12-analyte + COA | agriculture, processing | CORE-4, CORE-3 | ⏳ |
| KDS | Kitchen display | restaurant | POS-CORE | ⏳ |
| CASHIER-POS | Cashier POS (shifts, close, tips) | restaurant, retail | POS-CORE | ⏳ |
| MENU-BOM | Menu/recipe engineering (food cost) | restaurant | CASHIER-POS, GENEALOGY | ⏳ |
| POS-CORE | Generic POS kernel (extension point) | POS-bearing verticals | CORE-1, CORE-5 | 🔨 / ⛔ (R-SFT-POS-06) |
| LANE-POS | Lane POS + multi-lane/Z-reports | food_retail, retail_general | POS-CORE | ⏳ |
| SCALES | Weighed items + FEFO/expiry | food_retail | LANE-POS | ⏳ |
| HOTEL-CORE | Rooms, reservations, folio, housekeeping | hotel | CORE-1, POS-CORE | ⏳ |
| WAREHOUSE | Warehouse, pick/pack, routes | wholesale, distribution | CORE-3 | ⏳ |
| COLD-CHAIN | Cold-chain monitoring (Voyant) | logistics, wholesale | CORE-5 | 🔨 / ⛔ (TEL-3) |
| MRP | MRP / BoM / work-orders | manufacturing | CORE-3, CORE-5 | ⏳ |
| QUALITY | Quality & lot genealogy | processing, manufacturing | CORE-4 | ⏳ |
| SPONSORSHIP | Farm sponsorship (NET-4, DEC-29) | marketplace | CORE-6, CORE-5 | ⏳ |
| BASKETS | Baskets/subscriptions (NET-5) | direct_to_consumer | CORE-6 | ⏳ |
| FOOD-STAMP | Food-stamp currency (NET-7, DEC-25) | marketplace, POS | POS-CORE, CORE-6 | 📋 → ⏳ |
| WORK-MKT | Work marketplace (NET-2/NET-3) | all | CORE-1, HR-LABOUR | 📋 → ⏳ |
| SEED-REGISTRY | Seed bank registry (NET-8) | agriculture | CORE-3 | 📋 → ⏳ |

### 8.7 Composition rules (industry → verticals → plan → modules)

1. **Industry → verticals:** a tenant's industry (§1) selects one **primary** vertical + 0..N
   **secondaries** (DEC-4, §1.6).
2. **Verticals → plan:** the membership plan (§6.3) gates feature tiers (MEM-3).
3. **Plan → modules:** module set = **union** of the verticals' bundles (§8.6) ∩ plan, resolved
   with dependency resolution (`depends-on` pulled in transitively).
4. **Module versioning:** each activated module is version-pinned; a tenant is stamped with the
   module set + versions it was provisioned with (reproducible).
5. **"Modularized" = same codebase feature activation** (docs/30) — toggles, **not microservice
   sprawl**.

### 8.8 Generic → specialized extension pattern

`SomaNetworkCore` exposes **extension points** that vertical modules implement — the kernel stays
generic; verticals add behavior without forking:

| Extension point (kernel) | Vertical hook | Example |
|---|---|---|
| Generic POS kernel | POS profile (lane / cashier / kds / outlet) | SomaRestaurantManager KDS over POS-CORE |
| Contracts | Contract type (sale / sponsorship / lease / work) | Sponsorship (NET-4) |
| Billing | Billing mode (PlanConfig §6.3) + engine rates | Membership + commission (§6.8) |
| Catalog | Product/category schema + vertical attributes | Crop packs (§4.1) |
| Traceability | CTE event types (frozen stage keys) | `ban_*`/`can_*` stage chains |

### 8.9 Deep module specification fields (spec template)

Every workstream/module spec (this document + `docs/35`) uses these fields — the basis for
implementation clarity:

1. **Purpose** — what the module does.
2. **Entities / fields** — data model + key fields.
3. **API / actions** — endpoints or commands.
4. **Permissions** — SpiceDB relations (§8.3).
5. **Events** — Kafka emitted/consumed (docs/30).
6. **Evidence** — MinIO objects (WORM).
7. **Odoo touchpoints** — fiscal/money seam (§6.5).
8. **Prediction/AI touchpoints** — PRED-* / AI tools (§8.4/§8.5).
9. **Acceptance criteria** — testable definition of done.
10. **Tracked IDs** — MT-/MEM-/BILL-/LOG-/NET-/PRED-/CORE-/ADM- references.

> **ADM- aliases:** the core-module workstream IDs historically tracked as `ADM-1..ADM-n` are
> **aliases of CORE-1..CORE-15**; both remain valid references (docs/35 maps them).

### 8.10 DEC-23 — codebase topology (owner decision)

**Decision (⏳ owner):** extract `SomaNetworkCore` as its **own package** from Phase 2 (shared
kernel importable by all vertical products) **vs** keeping monorepo internal packages.
**Recommendation: extract** — *retrofitting a kernel later is how platforms die.* Whichever is
chosen, the four architecture rules (§8.1) hold; the decision is about import boundaries and
release versioning, not about the one-codebase rule (docs/30).

---

## 9. POS specialization matrix (owner's example: industry-based POS modules)

The **POS domain engine is today's core** and is industry-neutral: FIFO lot allocation ✅,
sales recording with atomic stock ✅, payments (cash/card/transfer/wallet + comprobante
capture) ✅ (`apps/pos`, 15 tests green). What varies per vertical is the **POS surface and
its capability set** — the owner's point exactly: a restaurant has a *kitchen POS* and a
*user/cashier POS*; a hotel has *outlet POS*; retail has *lane POS*; a farm has *farm-gate
POS*; a factory has *floor terminals + label printers*; services bill *time*.

**Fiscal compliance risk (applies to every column):** the Odoo `pos.config` payment-code
table does not match the SRI payment catalogue — wrong `<formaPago>` risk — tracked as
**R-SFT-POS-06 ⛔ (Odoo-side fix pending, with MiMoCode)**. Until fixed, **no POS column may
be marked ✅ for SRI payment-code compliance**. Legal receipts (RIDE fields: authorization
number/date, RUC, estab/ptoEmi) are a second Odoo-side open item (SFT-24). SMT never computes
taxes or builds SRI XML itself (D1/D10): Odoo owns the fiscal document.

| POS capability | Farm-gate POS | Restaurant | Hotel outlet | Food-retail lane | General-retail lane | Automotive workshop/counter | Wholesale counter | Manufacturing / industrial floor terminal | Distribution / delivery | D2C mobile / pop-up | Services / field billing |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Order taking (item entry) | ✅ item/lot entry — sales done | ⏳ vertical order model (courses, seats, KDS routing) | ⏳ reuse restaurant model + folio charge | 🔨 item/PLU entry on POS sales ✅ | 🔨 variant picker ⏳ | ⏳ parts + labor lines | ⏳ counter sale + customer account | n/a (production orders, not customer orders) | ⏳ cash-and-carry / COD collection | ⏳ catalog order capture | ⏳ service/fee entry |
| Production / floor terminal + label printing | n/a | n/a | n/a | ⏳ price/PLU label printing | ⏳ hangtags/labels | ⏳ work-order terminal | ⏳ pallet/SSCC labels 📋 | ⏳ **core surface for mfg verticals** (scan-verified execution, batch/serial labels) | ⏳ load/handling labels | ⏳ pack labels | n/a |
| Kitchen display (KDS) | n/a | ⏳ **P1 — Phase 3 core** | ⏳ where outlet has kitchen | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| Expediter (pass station) | n/a | ⏳ second kitchen surface (bump, route to runners) | ⏳ per outlet | n/a | n/a | n/a | n/a | n/a (quality gates instead) | n/a | n/a | n/a |
| Payments & SRI forma-de-pago | ⏳ engine ✅; SRI codes ⛔ R-SFT-POS-06 | ⏳ same + tip lines ⏳ | ⏳ same + folio/room charge ⏳ | ⏳ same + cash/card/QR lanes | ⏳ same | ⏳ same (invoice to work order) | ⏳ same + account/credit customers | n/a (consumption postings) | ⏳ COD collection | ⏳ online gateway 📋 + cash on delivery | ⏳ fee collection |
| Offline mode | ⏳ relevant (fairs/markets) | ⏳ P2 (store-and-forward; fiscal doc deferred) | ⏳ | ⏳ P1 for lanes | ⏳ | ⏳ | ⏳ | ⏳ floor terminals must survive network loss | ⏳ driver app offline-tolerant | ⏳ P1 (pop-ups) | ⏳ field timers offline |
| Fiscal printer / legal receipt (RIDE fields) | ⛔ Odoo-side RIDE fields pending | ⛔ same | ⛔ same | ⛔ same | ⛔ same | ⛔ same | ⛔ same | n/a | ⛔ on collection receipts | ⛔ same | ⛔ same |
| Scales / weighed items | ⏳ bulk produce | n/a (pre-portioned) | n/a | ⏳ P1 scale integration | n/a | ⏳ parts by weight rare | ⏳ bulk counter goods | ⏳ weigh-feed stations | ⏳ load weights | n/a | n/a |
| QR / barcode / serial scan | ⏳ scan lot codes at sale | ⏳ scan ingredient/lot labels | ⏳ | ⏳ P1 (GTIN/PLU, GS1 layer) | ⏳ P1 serials at sale | ⏳ VIN/parts scan | ⏳ SSCC/GTIN 📋 | ⏳ core: component/lot/serial scan | ⏳ handling-unit scan | ⏳ order QR | ⏳ asset/serial scan |
| Split bills | n/a | ⏳ P1 | ⏳ P1 (folio/cards) | n/a (single basket) | n/a | ⏳ split invoice/policy pay | ⏳ split delivery billing | n/a | n/a | ⏳ split payment ⏳ | ⏳ partial payments |
| Tips / service charges | n/a | ⏳ P1 (no tip concept in payments engine yet) | ⏳ service charge ⏳ (fiscal treatment DEC-3) | n/a | n/a | n/a | n/a | n/a | n/a | n/a | ⏳ service charges ⏳ |
| Delivery integrations | n/a | ⏳ P3 (marketplaces) | ⏳ room service = internal | ⏳ P3 | ⏳ P3 | n/a | ⏳ own fleet + 3PL | n/a | ⏳ core (routes/POD) | ⏳ couriers 📋 | n/a |
| Table / course management | n/a | ⏳ P2 (tables, courses, fire timing) | ⏳ via restaurant module | n/a | n/a | n/a (bay scheduling instead) | n/a | n/a | n/a | n/a | n/a |
| Multi-lane / multi-venue | n/a (single point) | ⏳ multi-venue ⏳ (DEC-4) | ⏳ multi-outlet | ⏳ multi-lane ⏳ | ⏳ multi-store | ⏳ multi-bay/shop | ⏳ multi-depot | ⏳ multi-line/plant | ⏳ multi-depot | ⏳ multi-channel | ⏳ multi-site |
| Lot / serial traceability on receipt | ✅ FIFO lots recorded per line | ⏳ dish → ingredient lots | ⏳ | ⏳ lot/GTIN on lines | ⏳ serials on lines | ⏳ part numbers + VIN on work order | ⏳ lots on delivery lines | ✅ batch/serial recorded at execution | ⏳ consignment lot lines | ⏳ lot provenance page 📋 | n/a |
| Shift / close / Z-report | ⏳ P2 | ⏳ P1 | ⏳ | ⏳ P1 | ⏳ P1 | ⏳ counter close | ⏳ counter close | n/a (shift = production shift, HR) | ⏳ driver settlement | ⏳ payout reconciliation | ⏳ billing-run close |
| Time capture → billing | n/a | n/a | n/a | n/a | n/a | ⏳ labor times (rate cards) | n/a | n/a | ⏳ driver hours (payroll) | n/a | ⏳ **core surface** (timers → invoice) |
| Work-order / service capture (VIN, jobs) | n/a | n/a | n/a | n/a | n/a | ⏳ core (work orders) | n/a | ⏳ production orders | ⏳ consignment events | n/a | ⏳ service visits |
| Ticketing & capacity control | n/a | ⏳ covers/wait list | ⏳ rooms/keys | n/a | n/a | n/a | n/a | n/a | n/a | ⏳ event tickets 📋 | ⏳ appointments |

Legend recap: ✅ done · 🔨 building · ⏳ planned · 📋 spec-only · ⛔ blocked · n/a not applicable.

**Matrix rules:**
1. One domain engine, **POS profiles per vertical** — capability flags, not forked code. The
   Phase 2 wizard enables the profiles matching the catalog code (§1); tenants can add more
   (DEC-4).
2. Every fiscal column inherits the same Odoo seam and the same ⛔ risk — **one** fix unblocks
   all columns (R-SFT-POS-06), which is why it gates Phase 3 and every later POS vertical.
3. Traceability at the till wherever lots/serials exist: farm-gate and retail sales decrement
   FIFO lots and record allocations ✅ today; dish→lot mapping arrives with recipe engineering
   (§4.18); batch/serial capture at floor terminals is the manufacturing verticals' core.
4. Industrial floor terminals and time-billing surfaces are **not** customer-facing POS — same
   engine family, different profile (no fiscal document at execution time).

---

## 10. Multi-crop & license rules (`agriculture`)

**10.1 Multi-crop (all agriculture tenants).** A company may select **multiple crop systems**
(e.g. banana + coffee + cacao + a generic crop) at tenant creation **and add or remove crop
systems later** — editable after creation. Each selected crop:

- gets its **process pack** (SFT-29) instantiated as dated **stage schedules** per season;
- keeps its own stage catalog (`ban_*` / `cof_*` / `cac_*` / generic keys — frozen keys,
  never renamed);
- writes into the **same** tenant event chain — one chain per company; crops are dimensions
  on the events, not separate ledgers.

**Non-cannabis crops require no permissions**: any crop other than cannabis/hemp runs with the
standard RBAC (`can_manage`/`can_log`) and **no license concept at all**. License gating is
strictly a cannabis-vertical feature. SRI anchors for the main packs: A0122.01 (bananos/
plátanos) ✅ · A0127.01 (café) ✅ · cacao ⏳ (§1.1).

**10.2 Cannabis: license-type selection drives capability gates.** When a crop system is
cannabis (industrial hemp or non-psychoactive/medicinal segments), the company must select one
or more **license types** that **gate capabilities** in the command layer. The license catalog
is **exact and verified** — Ecuador, **AM 003-2025, seven license types**:

| License (AM 003-2025) | Name (verified) | Unlocks (capability gates) | Blocked without it |
|---|---|---|---|
| Lic. 1 | Import and commercialization of propagation material | Import/commercialization events for seeds/propagation material; supplier intake of propagation material | Propagation-material import & sale events blocked |
| Lic. 2 | Sowing and production of propagation material (**min. 5,000 m²**) | Nursery/propagation cycles (`hmp_*`/`can_*` propagation stages); seed-production lots | Sowing-for-seed and propagation-production events blocked |
| Lic. 3 | Cultivation of non-psychoactive cannabis/hemp (**greenhouse ≥ 1,000 m² / open sky ≥ 1 ha**) | Cultivation stages on registered area (non-psychoactive segment) | Planting/cultivation events blocked (owner's example) |
| Lic. 4 | Industrial hemp cultivation (**min. 5 ha**) | Cultivation stages for industrial hemp (fiber/grain/CBD profiles, `hmp_*` packs) | Industrial-hemp cultivation events blocked |
| Lic. 5 | Processing / derivatives (form FOR06) | Processing/derivative stages (extraction, drying, transformation — `can_*` post-harvest) | Processing & derivative-production events blocked |
| Lic. 6 | Breeding, germplasm banks, research | Breeding/germplasm/research records (cultivar registry, SomaVDB seam) | Breeding, germplasm-bank and research events blocked |
| Lic. 7 | Acquisition of derivatives/biomass/flower for commercialization or export | Acquisition-for-resale events; commercialization & export sales of derivatives/biomass/flower | Acquisition-for-resale and export-sale events blocked |

**GAP — no transport license (honest correction):** there is **no transport license under
AM 003-2025**. Transport of cannabis/hemp material falls under other regulation — **⏳ for
legal verification**. Consequences for the platform:
- the gate matrix has **no "transport" license**; dispatch/manifest events (`can_transfer_sale`
  flow) are gated by the **sender's and receiver's** Lic. 3/4/5/7 as applicable, with the
  transport-regime references recorded as ⏳ pending legal confirmation;
- any earlier generic list (cultivation/planting, export, genetics, industrialization,
  commercialization, **transport**) is **superseded by the seven-type catalog above**.

Gate mechanics (rules, not UI hiding):

1. Gates are enforced at the **command/domain layer** (event write rejected with an explicit
   "license required (Lic. N)" reason), so API, console, mobile and AI-assistant actions are
   all covered — UI hides entry points as a courtesy, never as the control.
2. **THC thresholds are configurable parameters** (per jurisdiction/segment), never hard-coded.
   The anchor-jurisdiction definition and legal basis are recorded in the cannabis regulation &
   lab research (2026-12-08) and re-confirmed at freeze (DEC-3 family).
3. Segments — **hemp** (fiber/grain/CBD, `hmp_*` packs) and **non-psychoactive/medicinal/**
   **adult-use** (controlled-environment `can_*` pack, GACP-governed) — select which chains are
   active; minimum-area conditions of Lic. 2/3/4 are recorded as license attributes and checked
   against registered plot area (GIS).
4. License selection is **editable after creation** (companies obtain/lose licenses over time):
   changes are audited, take effect immediately for new events, and never retro-delete history —
   an event legal when recorded stays in the chain; the gate blocks new writes.
5. Every gated event writes to the hash chain with the **license reference** that unlocked it —
   auditors reconstruct "which license permitted this event".
6. **Destruction/waste of cannabis material** (non-compliant, above-threshold, excess): the CTE
   catalog has **no `destruction` event type yet** — tracked gap **CAN-F3 (gap-to-build) ⏳**;
   today's behavior falls back to `reconciliation` events and evidence attachments (witness
   records) until the type is added.

---

## 11. Cross-industry decisions register (open questions for owner & finance)

All rows **⏳** — each must be answered and recorded here (or in a follow-up ADR) before the
dependent phase (§12) starts.

| ID | Decision | Question to resolve | Owner | Blocks | Status |
|---|---|---|---|---|---|
| DEC-1 | Where industry decisions live | Frozen shared code list in SMT (§1) — how exactly does it align/map with Odoo's `l10n_ec_*` vertical behavior? Who owns the mapping table? | Platform Owner + Odoo team | Phase 2 wizard | ⏳ |
| DEC-2 | Odoo ↔ SFT vertical flag | How does Odoo learn a tenant's vertical (flag on company? module list?) so fiscal behavior and vertical localization follow the wizard choice? Also resolves BoM/work-order boundary (§4.7/§4.8) | Odoo team + architects | Phase 2/3 fiscal flows | ⏳ |
| DEC-3 | ICE & Ecuadorian tax specifics | Per §1.4 row: IVA treatment, **ICE scope (hotels/restaurants/tourism/entertainment/beverages — possible regimes, never assumed)**, withholding regimes, electronic accounting, tips/service charges, receipt variants, estab/ptoEmi, construction retentions, utility/educational/health/financial special treatments. **A qualified tax specialist signs each cell; nothing here is tax advice** | Finance Owner + external tax specialist | All fiscal columns (§1.4, §9) | ⏳ |
| DEC-4 | Primary vs. secondary vertical rules | The multi-vertical model is **specified** (§1.6: tenant → primary + 0..N secondaries, simultaneous module union, one chain). Open rules: any cap on secondaries? precedence when module sets overlap? does the SRI primary/secondary activity map 1:1 to primary/secondary verticals (DEC-9)? pricing/tariff impact of multiple verticals ⏳ | Platform Owner | Phase 2 wizard schema; §9 multi-venue rows | ⏳ |
| DEC-5 | POS ↔ Odoo fiscal hand-off | Confirm boundary: POS drives Odoo (`pos.order`/`account.move`, ADR-SFT-007); Odoo emits the SRI document (clave de acceso). Open specifics: offline sales queueing vs fiscal timing; folio/deposit flows (hotel); ticket/concession documents; RIDE reprint fields; **R-SFT-POS-06 payment-code fix (⛔ Odoo-side)** | Platform Owner + Odoo team | Phase 3 and all §9 fiscal cells | ⏳ (part ⛔) |
| DEC-6 | Tenant provisioning order | Exact order: company/RUC verification (live SRI lookup) → Odoo company sync → vertical selection → module set derivation → admin user + credential delivery → generic-capability smoke test. Reversibility & failure handling per step | Architects + SYS ADMIN design | Phase 2 | ⏳ |
| DEC-7 | SYS ADMIN multi-company semantics | Economic-group view over independent tenants? Shared users? Consolidated reporting? Hard rule: no cross-tenant data access without explicit grant | Platform Owner | Phase 2 | ⏳ |
| DEC-8 | Industry catalog governance | Freeze mechanics: who may add a code, versioning, deprecation policy, experimental vertical opt-ins (e.g. cannabis vertical before Phase 1 cannabis items) | Platform Owner | Phase 2 (catalog version stamp) | ⏳ |
| DEC-9 | SRI sector/activity-code verification & freeze | Verify every CIIU 4.0 activity code used (verified anchors: A0122.01, A0127.01, A0116.03 ✅; cacao and all others ⏳) against the SRI's current catalog; decide how tenant RUC activity(ies) bind to the SMT vertical code (primary/secondary) | Finance Owner + tax specialist | Phase 2 wizard (activity capture), all fiscal config | ⏳ |
| DEC-10 | Vertical implementation priority order & out-of-catalog sectors | Confirm the phase order (§12) or re-rank; decide whether Sección O (public administration) entities are ever in scope (T/U excluded) | Platform Owner | Phases 3–10 sequencing | ⏳ |
| DEC-11 | Pack/plugin sharing across verticals | Ratify the sharing map (§3 rule 3): restaurant ↔ hotel outlet ↔ entertainment F&B; food_retail ↔ retail_general ↔ direct_to_consumer; agri_processing ↔ food_beverage_manufacturing ↔ manufacturing_general; transport ↔ wholesale distribution; professional ↔ technology ↔ services. Which shared packs are frozen first? | Architects + Platform Owner | Phase 3+ module design | ⏳ |
| DEC-12 | Regulatory-registration capture per vertical | Which tenant registrations/permits the platform *records as evidence* (ARCSA, AGROCALIDAD, ANT-type, MSP-type, MEN/SENESCYT-type, sector regulators, municipal patents) vs leaves to the tenant? Evidence retention rules | Compliance Owner + legal | Each vertical's compliance module | ⏳ |
| DEC-13 | Farm-level transformation vs manufacturing boundary | Where does on-farm post-harvest end and `agri_processing`/`food_beverage_manufacturing` begin (activity classification, module ownership, cost treatment)? | Finance Owner + architects | Phase 5 (processing verticals) | ⏳ |
| DEC-14 | Financial/insurance vertical boundary | Confirm: operational software only — no funds, no licensed financial activity, no regulated product computation. KYC/AML data-handling rules for the platform (SFT-09) | Platform Owner + legal | Phase 10 (`financial_insurance`) | ⏳ |
| DEC-15 | Traceability depth per vertical | Confirm depth matrix: food verticals = lot + CTE (ISO 22005) · manufacturing = batch/serial · services = records/evidence. Also: schedule the `destruction` CTE type (gap CAN-F3) and its impact on waste flows in food/cannabis verticals | Architects + Compliance Owner | Phase 5+ (waste flows) | ⏳ |
| DEC-16 | Soma Market: fee & commission model | **✅ RESOLVED (2026-12-08, owner):** the membership/commission model is **HYBRID and configurable PER MEMBER** — the platform (or plan) chooses for each farm/member either a **FIXED FEE** (e.g. USD 500/year) **OR A PERCENTAGE COMMISSION ON THAT MEMBER'S SALES**. Both modes are supported by the same plan engine; switching modes per member is allowed (data-driven, versioned, audited). Commission floors remain the only hard-set values; rates are otherwise AI-calibrated toward financial equilibrium per the dynamic economic engine section (§6.6) | Platform Owner | Resolved — records in §6 (PlanConfig, MEM-1); unblocks MEM plan engine | ✅ RESOLVED (2026-12-08) |
| DEC-17 | Soma Market: payment terms & settlement | Terms are strictly between the parties (prepayment / net terms ⏳). Confirm money **never** moves inside SMT — no escrow, no payment-institution activity (consistent with DEC-14); landed-price definition (unit price + logistics fee) for ranking (§5.3) | Platform Owner + Finance | Phase 3.5 (MT-4/MT-7) | ⏳ |
| DEC-18 | Soma Market: price governance | Seller-set prices (proposed default) vs any platform guidance/floors/ceilings ⏳; price display tax-inclusive or exclusive ⏳; volume-tier rules ⏳ | Platform Owner + Finance | Phase 3.5 (MT-1/MT-3) | ⏳ |
| DEC-19 | Soma Market: quality dispute resolution | Claims workflow & evidence requirements (COA/POD/photos); operator arbitration role ⏳; refund vs credit-note flow (Odoo ⏳, DEC-3); escalation from claim to recall | Compliance Owner + legal | Phase 3.5 (MT-8) | ⏳ |
| DEC-20 | Soma Market: cross-tenant data visibility | Exactly what a buyer sees about a farm (provenance, distance, certifications, lab results, ratings) and what a farm sees about a buyer (identity, order history); anonymization/aggregation for market analytics; **recall override rule** (full trace disclosure, audited) | Platform Owner + legal (privacy) | Phase 3.5 (MT-2/MT-6) | ⏳ |
| DEC-21 | Cross-vertical users & role scoping | Permission model = **(vertical scope × role × module)** per §1.6: role presets per vertical, who may grant cross-vertical rights, session/audit requirements when a user acts in two verticals | Platform Owner + architects | Phase 2 (wizard/user provisioning) | ⏳ |
| DEC-22 | Shared vs separate master data within a tenant | Confirm the §1.6 proposal (one shared People/Customer/Product registry per tenant across its verticals); naming & conflict rules; when per-vertical catalogs are needed (e.g. retail vs wholesale price lists) | Platform Owner + architects | Phase 2 (master-data model) | ⏳ |
| DEC-23 | Codebase topology: extract `SomaNetworkCore` | Extract the generic administration core as its **own package** (importable kernel) from Phase 2 vs keeping monorepo internal packages. **Recommendation: extract** — retrofitting a kernel later is how platforms die (§8.10). Whichever is chosen, the four architecture rules (§8.1) and one-codebase rule (docs/30) hold | Platform Owner + Architecture Lead | Phase 2 (kernel boundary), all product bundles | ⏳ |
| DEC-24 | Revenue-allocation governance | Who governs the chain revenue-allocation percentages (§6.6)? Governance body, approval thresholds, and the rule that only **floors** are hard-set (illustrative 15/85 split is not policy) | Platform Owner + Finance | §6.6 engine, NET-3, BILL-1 | ⏳ |
| DEC-25 | Food-stamp legal/fiscal status | Legal + fiscal treatment of "sellos de comida" (1 stamp = 1 product, valid forever): is it a voucher, a discount, or a monetary instrument? VAT/tax handling — **for finance verification, never assumed** (§1.5) | Finance Owner + external tax specialist | NET-7, FOOD-STAMP module, POS redemption | ⏳ |
| DEC-26 | Payment multi-approval thresholds | Which payment amounts require **multi-person approval** (NET-3 transparency rule)? Thresholds, approver roles, and audit trail | Platform Owner | NET-3, CORE-9 audit, money flows | ⏳ |
| DEC-27 | Public anonymous-transparency view scope | Exactly what the **anonymized public ledger** (NET-3) discloses: granularity (per payment? per chain leg?), anonymization method, and recall-override disclosure | Platform Owner + legal (privacy) | NET-3, CORE-6 transparency view | ⏳ |
| DEC-28 | Platform-as-vendor conflict-of-interest | Soma supplies seeds/JADAM/inputs (§6.4) **and** runs the market — **fair shelf placement** in market rankings (§5.3). Governance: how is Soma's own vendor listing prevented from crowding out member sellers? | Platform Owner + legal | §6.4, §5.3 ranking, CORE-6 | ⏳ |
| DEC-29 | Sponsorship-contract model | Confirm the sponsorship terms (NET-4): annual contract, **fixed price**, guaranteed supply, ~30% purchasing replacement, 3-month trial, menu-story provenance. Also the **fixed-price exception** to dynamic pricing (§6.10) + deviation/period governance params | Platform Owner + Finance | NET-4, SPONSORSHIP, LOG-3 | ⏳ |

---

## 12. Delivery roadmap (phased — all verticals, agriculture first)

Tracking-style rows; each work package (WP) carries an ID for status reporting. **Phase 1 =
agriculture (implementation start)**; every other vertical is **specified now (§4) and
scheduled below**. Status markers reflect reality today.

### Phase 0 — Scope freeze (this document)
| ID | Work package | Deliverable | Status |
|---|---|---|---|
| 31-P0-1 | Industry × capability matrix (SRI-aligned, 28 verticals, multi-vertical model, Soma Market) | `docs/31_INDUSTRY_CAPABILITY_MATRIX.md` (this file, v1.2) | ✅ on approval |
| 31-P0-2 | Owner sign-off on frozen catalog (§1) + decisions register (§11) | Signed §13 block; DEC-1…15 routed | ⏳ |
| 31-P0-3 | Tax-specialist review kickoff (DEC-3, DEC-9) | Review request issued; ⏳ cells & codes enumerated | ⏳ |
| 31-P0-4 | Cannabis license-gate spec review (§10, AM 003-2025) | Legal re-confirmation incl. transport-regime gap note | ⏳ |

### Phase 1 — Agriculture (`agriculture`) — implementation start
| ID | Work package | Deliverable | Status |
|---|---|---|---|
| 31-P1-1 | Land/map, crop packs, stage schedules, harvest, genealogy | Already delivered (SFT-28 WS2/WS6, SFT-29) | ✅ |
| 31-P1-2 | HR & labour pack (contracts, hours, destajo, Ecuador pack) | WS4 completion + payslip lines (HR-5) | 🔨 |
| 31-P1-3 | POS domain engine → Odoo write path (invoice → clave de acceso) | POSCH-1; depends on DEC-5 | 🔨 / ⛔ (R-SFT-POS-06) |
| 31-P1-4 | Weather, pest & disease, irrigation analytics | AGRO-1/2/3/7 | ⏳ |
| 31-P1-5 | Lab / LIMS 12-analyte contract + COA evidence binding | Analyte records, sampling plan, WORM COAs | ⏳ |
| 31-P1-6 | Cannabis vertical: `hmp_*`/`can_*` packs + license gates (§10) | Pack definitions from research; gate engine (Lic. 1–7) | 📋 → ⏳ |
| 31-P1-7 | EUDR evidence pack (geo-KDEs, DDS dataset) | `[VERIFY]` legal format first (CM-SFT-06) | 📋 |
| 31-P1-8 | Cold chain & sensor completeness (Voyant metric gaps) | TEL-3 mapping + 4 missing metric codes | 🔨 / ⛔ (Voyant operators) |
| 31-P1-9 | `destruction` CTE type (gap CAN-F3) — waste flows | New event type + migration of waste records | ⏳ |

### Phase 2 — Platform: SYS ADMIN wizard + provisioning + industry catalog
| ID | Work package | Deliverable | Status |
|---|---|---|---|
| 31-P2-1 | Industry catalog service (frozen codes, version stamp) | DEC-1/DEC-8/DEC-9 resolved; catalog module | ⏳ |
| 31-P2-2 | Tenant-creation wizard: vertical → module derivation → provisioning | DEC-4/DEC-6 resolved; wizard + pipeline | ⏳ |
| 31-P2-3 | SYS ADMIN multi-company console + user provisioning & credential delivery | DEC-7 resolved | ⏳ |
| 31-P2-4 | Settings → vertical module toggles (audited) | Extends SEC-3/SEC-4 | ⏳ |
| 31-P2-5 | Odoo vertical-flag integration (DEC-2) | Company carries its vertical into Odoo flows | ⏳ |

### Phase 3 — Restaurant POS vertical (KDS + cashier)
| ID | Work package | Deliverable | Status |
|---|---|---|---|
| 31-P3-1 | **R-SFT-POS-06 payment-code fix + RIDE receipt fields (Odoo side)** | Unblocks all §9 fiscal cells — first gate of Phase 3 | ⛔ (external) |
| 31-P3-2 | Cashier POS profile (shifts, close, tips) over the existing engine | Cashier UX on `apps/pos` core | ⏳ |
| 31-P3-3 | Kitchen POS (KDS) — display, stations, bump/expedite | The owner's headline module | ⏳ |
| 31-P3-4 | Menu/recipe engineering (BOM → food cost) + dish→lot traceability | Farm-to-plate | ⏳ |
| 31-P3-5 | Tables, reservations, split bills, service charges | Floor operations | ⏳ |
| 31-P3-6 | Fiscal hand-off end-to-end (DEC-5 closed) | Closed check → factura 01 → clave de acceso | ⏳ |

### Phase 3.5 — Soma Market (inter-farm B2B marketplace — the network layer)
| ID | Work package | Deliverable | Status |
|---|---|---|---|
| MT-1 | Network product catalog & listing model | §5.2 attribute set + listing lifecycle | ⏳ |
| MT-2 | Listing & seller tools | Publish from harvest inventory; price/availability windows | ⏳ |
| MT-3 | Search & matching (proximity/quality/price ranking) | §5.3 engine over real Facility geometry + explainable results | ⏳ |
| MT-4 | RFQ & ordering | Request/quote → market order → lot allocation (FIFO) | ⏳ |
| MT-5 | Fulfillment & logistics (pickup/delivery, cold chain) | Dispatch/receipt, POD (WORM), Voyant monitoring | ⏳ |
| MT-6 | Cross-tenant traceability stitching + recall blast radius | Market transaction IDs joining both chains; recall fan-out | ⏳ |
| MT-7 | Odoo inter-company fiscal flow | Seller 01/06/07 + buyer purchase/retentions ⏳ (DEC-3) | ⏳ |
| MT-8 | Trust layer (ratings, certifications, claims) | §5.6 mechanisms; dispute policy ⏳ (DEC-19) | ⏳ |
| MT-9 | Market settings & operator console | Fees/commission ⏳ (DEC-16), moderation, analytics 📋 | ⏳ |

> Market sequence note: MT-1…MT-4 can start once Phase 1's farm inventory/lots and Phase 2's
> provisioning exist; MT-5 uses Phase 5 distribution modules; MT-7 needs the Odoo write path
> (31-P1-3) and the payment-code fix (31-P3-1). Full detail: §5 (tracking table §5.10).

### Phase 4 — Hotel & food retail
| ID | Work package | Deliverable | Status |
|---|---|---|---|
| 31-P4-1 | Hotel: properties/rooms, reservations & folio, housekeeping | Hotel core (§4.19) | ⏳ |
| 31-P4-2 | Hotel outlets reuse restaurant/retail POS + folio posting | §9 *hotel outlet* column | ⏳ |
| 31-P4-3 | Food retail: lane POS + multi-lane, shifts/Z-reports | §4.11 | ⏳ |
| 31-P4-4 | Scales / weighed items + expiry/FEFO | §4.11 P1 rows | ⏳ |
| 31-P4-5 | ICE/tourism tax configuration (after DEC-3) | Config only — values supplied by finance | ⏳ |

### Phase 5 — Agri-processing & wholesale distribution
| ID | Work package | Deliverable | Status |
|---|---|---|---|
| 31-P5-1 | Agri-processing: intake/transformations (mass balance) + quality gates | §4.6 | ⏳ |
| 31-P5-2 | Packing, lot genealogy in→out, waste/by-products (incl. CAN-F3) | §4.6 | ⏳ |
| 31-P5-3 | Wholesale distribution: routes/delivery, dispatch/receipt, claims | §4.14 | ⏳ |
| 31-P5-4 | Cold-chain monitoring operationalized (Voyant seam) | Excursion alerts + evidence | 🔨 → ⏳ |
| 31-P5-5 | Services vertical thin slice (contracts, time/piece, invoicing) | §4.28 shared base | 🔨 |

### Phase 6 — Livestock, aquaculture & tourism
| ID | Work package | Deliverable | Status |
|---|---|---|---|
| 31-P6-1 | Livestock: herd registry, treatments/withdrawal holds, milk lots | §4.2 | ⏳ |
| 31-P6-2 | Aquaculture/fishing: sites, stocking, water quality, harvest lots | §4.3 | ⏳ |
| 31-P6-3 | Tourism services: packages, bookings, manifests, settlements | §4.20 | ⏳ |

### Phase 7 — Manufacturing & broader commerce
| ID | Work package | Deliverable | Status |
|---|---|---|---|
| 31-P7-1 | Food & beverage manufacturing: formulas, batch execution, quality release | §4.7 | ⏳ |
| 31-P7-2 | General manufacturing: BOM/routings, floor terminals, serials | §4.8 | ⏳ |
| 31-P7-3 | General retail: lanes, variants, serials/warranty, returns | §4.12 | ⏳ |
| 31-P7-4 | Automotive: work orders, parts counter, labor times | §4.13 | ⏳ |
| 31-P7-5 | Direct-to-consumer: catalog/orders, subscriptions, pop-up POS | §4.15 | ⏳ |

### Phase 8 — Transport, construction & real estate
| ID | Work package | Deliverable | Status |
|---|---|---|---|
| 31-P8-1 | Transport & logistics: consignments, routes, POD, freight billing | §4.16 | ⏳ |
| 31-P8-2 | Passenger transport: schedules, ticketing/manifests, driver settlement | §4.17 | ⏳ |
| 31-P8-3 | Construction: projects/budgets, site logs, subcontract certification | §4.10 | ⏳ |
| 31-P8-4 | Real estate: units/leases, PH administration, rent/quota billing | §4.26 | ⏳ |

### Phase 9 — Services cluster
| ID | Work package | Deliverable | Status |
|---|---|---|---|
| 31-P9-1 | Professional services: matters, time & billing, deliverables | §4.21 | ⏳ |
| 31-P9-2 | Education: catalog, enrollments, attendance, tuition billing | §4.22 | ⏳ |
| 31-P9-3 | Health: patients, encounters, prescriptions, batch traceability | §4.23 (privacy-strong) | ⏳ |
| 31-P9-4 | Technology: subscriptions, tickets/SLA, usage metering | §4.24 | ⏳ |
| 31-P9-5 | Other services (generic fallback) completion | §4.28 | 🔨 |

### Phase 10 — Regulated / heavy sectors
| ID | Work package | Deliverable | Status |
|---|---|---|---|
| 31-P10-1 | Mining & quarrying: concessions, tonnage lots, assays, dispatch | §4.4 | ⏳ |
| 31-P10-2 | Oil & gas: production runs, batch/custody transfer, HSE | §4.5 (specialist fiscal scope) | ⏳ |
| 31-P10-3 | Energy & utilities: assets, metering, outages, billing inputs | §4.9 | ⏳ |
| 31-P10-4 | Financial & insurance (operational software only, DEC-14) | §4.25 | ⏳ |
| 31-P10-5 | Entertainment: venues, ticketing, memberships, concession POS | §4.27 | ⏳ |


### Network model, kernel & predictions — tracking rows (SomaNetworkCore)

| ID | Work package | Deliverable | Status |
|---|---|---|---|
| NET-1 | Two-crop model packs | Cannabis financial engine + food crops; permaculture stage packs | 📋 → ⏳ |
| NET-2 | Single registration + work marketplace | "Te registras una sola vez" (CORE-1) + SomaWork (proximity/oficio/confianza) | 📋 → ⏳ |
| NET-3 | Transparency ledger | Anonymized public ledger, multi-approval, real-work-only (DEC-24/26/27) | 📋 → ⏳ |
| NET-4 | Farm sponsorship | Fixed-price, guaranteed supply, trial, provenance (DEC-29) | 📋 → ⏳ |
| NET-5 | Home-buyer baskets | 2/4/6 persons, à-la-carte, 24–48h delivery | 📋 → ⏳ |
| NET-6 | Affiliated POS ("etiqueta naranja") | Affiliation, SOMA menus, mobile markets | 📋 → ⏳ |
| NET-7 | Food stamps ("sellos de comida") | 1 stamp = 1 product, valid forever (DEC-25) | 📋 → ⏳ |
| NET-8 | Seed bank | Local seeds per region, origin + year, shared | 📋 → ⏳ |
| NET-9 | Yachaq AI assistant | 24/7, photo diagnosis, WhatsApp (via §8.5) | 📋 → ⏳ |
| NET-10 | Constitutional promises | Governance floors & engine objectives (§6.6) | ✅ spec |
| CORE-1..15 | SomaNetworkCore kernel | Generic administration core (§8.2) | ⏳ (CORE-1/4/5/9/11/15 🔨) |
| CORE-15 | SpiceDB authorization layer | Relationship schema, RBAC matrix, ZedTokens (§8.3) | 🔨 (Voyant seam) |
| PRED-1 | Yield prediction | Voyant aggregates + stage schedules (§8.4) | ⏳ |
| PRED-2 | Harvest window | Degree-days + moisture trend | ⏳ |
| PRED-3 | Irrigation need | Soil-moisture + ETo water balance | ⏳ |
| PRED-4 | Pest & disease risk | Weather + scouting + degree-days | ⏳ |
| PRED-5 | Quality (cacao moisture/fermentation) | Voyant aggregates + LAB history | ⏳ |
| PRED-6 | Demand / price (feeds engine §6.6) | Market orders + seasonality | ⏳ |
| PRED-7 | Delivery time (SomaLogistics) | Distance/load/cold-chain | ⏳ |
| AI-API | AI agent tool registry | Tool contract + registry (§8.5), idempotency, audit | ⏳ |
| MEM-1..5 | Membership & PlanConfig | §6.3 per-member hybrid engine | ⏳ |
| BILL-1..5 | Dynamic economic engine | §6.6 AI-calibrated rates + floors | ⏳ |
| LOG-1..5 | Logistics & engine legs | §6.10 delivery-fee, payout floors, sponsorship | ⏳ |

---

## 13. Assumptions, exclusions & approval

**Assumptions**
- Odoo remains the sole fiscal/company truth (D1/D10); SMT emits no tax logic itself.
- The generic layer (§2) is complete before any vertical launch — verticals never bypass it.
- Industry codes are frozen at Phase 0 sign-off; changes after that follow §1.3 rules 1–6.
- All verticals are specified at the same depth now; implementation order is §12 (DEC-10).

**Exclusions (deliberately out of scope of this matrix)**
- Any specific tax rate, base, exemption, threshold, regime, royalty or registration
  obligation — all deferred to DEC-3/DEC-9/DEC-12 and specialist confirmation. This document
  is not tax or legal advice.
- Licensed financial activity (banking, insurance underwriting, payment institution activity)
  — `financial_insurance` tenants are served with **operational software only** (DEC-14).
- CIIU Sección O (public administration) and Secciones T/U — out of scope (§1.2).
- Channel-manager integrations, loyalty, marketplace deep integrations, LMS content, ticketing
  platforms: 📋 spec-only placeholders, not commitments.
- Non-Ecuador jurisdiction packs beyond the HR/compliance-pack mechanism already designed.

**Scope freeze (v1.8)**

The catalog (§1) is **FROZEN** as the implementation baseline: the 28 vertical codes and
their frozen extension sets (§1.3) do not change during construction; any change follows
§1.3 rules 1–6 and DEC-8 governance. The specialized modules (§4), the SOMA network model
(§7), and the SomaNetworkCore specifications (§8) are frozen as the build baseline.
Freezing the **catalog** is not verification of the **inner SRI/CIIU activity codes** —
those remain **subject to DEC-9** before execution.

**Execution board:** module workstream registration, assigned agents and the Definition of
Done live in `docs/35_MODULE_WORK_REGISTRATION.md`. SFT-31 is the **scope of record**;
docs/35 is the **execution ledger**.

**Approval (ISO controlled-document sign-off)**

| Role | Name | Signature / confirmation | Date |
|---|---|---|---|
| Platform Owner | | ⏳ pending | |
| Finance / Tax Owner (Ecuador) | | ⏳ pending (DEC-3 / DEC-9 scope) | |
| Architecture Lead | | ⏳ pending | |
| Quality / Compliance | | ⏳ pending | |

*End of controlled document SFT-31 v1.8.*

