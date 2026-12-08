# SPDX-License-Identifier: Apache-2.0
# Cannabis Track-and-Trace Software Benchmark — Regulated Markets

**Date:** 2026-12-08 · **Track:** REGULATED CANNABIS (software-competitive half) ·
**For:** SomaFoodTracking (Django farm-to-fork, GS1/FSMA-204 CTE/KDE, crop process packs, Ecuador)
**Companion:** `2026-12-08-cannabis-regulation-and-lab-research.md` (regulation + lab half) ·
`2026-12-08-cannabis-process-chains-benchmark-research.md` (process chains) · `docs/29_CROP_PROCESS_PACKS.md`

**Method — DOCUMENTED ONLY.** Every feature in this document is taken from a public vendor
page, public documentation, a public repository, or a government program page, cited as
[S1]…[S30] (§5). Anything not confirmed by a public source is marked **unverifiable**. No
feature is invented or extrapolated from marketing vagueness. Third-party directories/reviews
are labelled *third-party* and are weaker evidence than first-party docs.

**Legend (comparison table):** ✅ documented capability · ⚠ partial / add-on / higher-tier /
adjacent · ❌ not documented · **unv** = unverifiable from public sources.

---

## 0. SomaFoodTracking baseline used in this benchmark ("SFT today")

Source of truth read before writing this document:

- `apps/agri/crop_packs.py` — process-pack catalogue: banana **16** / coffee **21** / cacao **17**
  research-sourced stages, `CropStageSchedule` + `CropStageRecord`, stage records writing **real
  CTE events** through `traceability.record_event` (hash chain); `generic_pack()` for any crop.
- `apps/traceability/domain/catalog.py` — **22 CTE types** with required KDEs:
  `planting`, `irrigation`, `input_application`, `agronomic_activity`, `harvest`,
  `product_receiving`, `cooling`, `quality_inspection`, `processing`, `packaging`, `repack`,
  `shipment_dispatch`, `transportation`, `transfer_of_custody`, `warehouse_receiving`,
  `delivery_confirmation`, `export_prep`, `customs_clearance`, `import_receiving`,
  `reconciliation`, `lot_creation`, `retail_sale`. **No `destruction`/waste type exists.**
- `docs/06_DATA_MODEL_CTE_KDE.md` §6 — cannabis overlay defined **as configuration, never
  schema**: seed-to-sale stage semantics, strain/variety catalog (SomaVDB), license directory,
  transfer/manifest semantics, test-panel analytes (THC/CBD, pesticides, mycotoxins, heavy metals).
- `docs/28_FEATURES_TO_IMPLEMENT.md` — register: POS engine (FIFO/sales/payments) ✅, crop packs ✅,
  multi-tenant + farm/RUC ✅; agronomy, HR, POS-channel work pending. `apps/recall` has a
  **blast-radius** query (real genealogy scope), not a what-if simulator.

---

## 1. OpenTHC deep dive (open source — the closest public data model to our overlay)

OpenTHC (Seattle, WA; "Open Source Specifications, Data Models and Software for the Cannabis
Industry") is the only fully public, license-clean cannabis track-and-trace **data model +
reference implementation** [S1][S9]. Its product line: **App** (grow/process/package/seed-to-sale
[S2]), **POS** (retail, CRM, delivery, ordering [S9]), **Lab** (LIMS + QA/COA portal [S3]),
**Reg** (regulator deployments [S1]), plus shared services **CRE**, **Pipe**, **P2P**, **Bunk**,
**Data**, **Pub**, **Sso**, **Meta** [S4][S9]. Licenses: mixed MIT / GPL-3.0 per repo [S9].

### 1.1 Documented data model (OpenTHC Common API) [S5][S6][S7]

**Company / license separation — the license is the regulatory container.** A `Company` holds
`Contact`s and one or more `License`s; each `License` has a `License_Type` (Grower, Lab, …) and is
"the container for all tracked materials … every tracked event will be associated with a minimum of
one license" [S5][S7]. All regulated objects (plants, inventory, B2B/B2C transactions) live
**under a license**, never under a company directly — this is the model's core tenancy rule.

| Object | Documented content | Notes |
|---|---|---|
| `Company`, `Company_Type`, `License`, `License_Type` | id (ULID), name, code (gov ID), type | License types: single-char codes + friendly names [S6] |
| `Contact`, `Contact_Type` | name, email, phone, company; enum includes **Caregiver, Patient**, Driver, Employee, Manager, Owner, User, Vendor | medical roles are first-class [S6] |
| `Section` | area/room/zone; type enum: `crop`, `inventory`, **`inventory-quarantine`** | **quarantine is a modeled area type** [S6] |
| `Variety` | "sometimes called the Cultivar or Strain"; type enum Hemp/Hybrid/Indica/Sativa/Ruderalis | variety DB (VDB) at vdb.openthc.org [S4][S6] |
| `Product`, `Product_Type` | name, package/serving/dose model (bulk · each · pack; pack qty + unit + dose/serving) | product DB (PDB) at pdb.openthc.org [S4][S6][S7] |
| `Vehicle` | make, model, color, VIN, VRN (plate) | for transfers [S6] |
| `Plant` | unique plant identifier, name, `variety` | per-plant identity [S6][S7] |
| `Plant_Collect` | type enum: `raw`, `net`, `wet-plant`, **`wet-waste`, `dry-buds`, `dry-trim`, `dry-waste`**; qty; uom g/kg/oz/lb | harvest **and waste** collection events [S6] |
| `Inventory` (lot) | section, variety, product, `qty`, `qty_initial` | lot quantity vs initial quantity [S6] |
| `Lab_Sample` | status (200/410), created/updated/deleted, `license_origin`; "a special type of Inventory Lot that becomes a Laboratory Sample" | sample = sub-lot of the source lot [S6][S7] |
| `Lab_Metric` | well-known metric IDs; type enum: General, **Cannabinoid, Terpene, Microbe, Metal, Solvent** | published metric set [S6] |
| `Lab_Report` / `Lab_Result` | lab company/license, sample, technician contact, **certificate (COA PDF URL or base64)**, product image, `metric_list` | COA ingestion is a modeled artifact [S6][S7] |
| `Lab_Result_Metric` | per-analyte: `qom`, `uom` (mg/g, percent, ppb, ppm), **LOD, LOQ, limit**, status enum `fail/na/nd/nr/nt/pass` | analyte-level records with detection limits [S6][S7] |
| `B2B_Incoming` / `B2B_Outgoing` | "aka: Manifest, Transfer"; source→target license, `depart_at`/`arrive_at`, `item_list` | the transfer manifest object [S6][S7] |
| `B2B_Sale` / `B2B_Sale_Item` | line items with type "determined by the CRE provider" (e.g. SAMPLE, FOR_PROCESSING), inventory, product, variety, unit_count, unit_price | [S6] |
| `B2C_Sale` / `B2C_Sale_Item` | retail transaction + line items tied to specific inventory lots | [S6][S7] |

Identifiers are **ULIDs** (well-known published prefix), timestamps RFC 3339 / ISO-8601, weights and
volumes **SI units** stored internally as grams/liters to 4 decimal places [S7].

### 1.2 Documented lifecycle operations (API manual) [S7]

- **Plants:** create from clone/seed source inventory (source, variety, batch, stage, planted date,
  section); modify batch/variety/stage/section/**mother designation**; **delete = destruction
  confirmation** — a two-step DELETE (mark scheduled → confirm) because regulated data requires
  confirmation.
- **Grow records:** "Grow Materials" inputs (fertilizers, pesticides) applied to plants, plus plant
  **notes** (comments/photos) attachable to one or many plants.
- **Collection:** **Raw Collect** (harvest / wet weight, from whole or part of a plant) and
  **Net Collect** (cure / dry weight) — closing the collection group **creates new bulk inventory**
  (lot) with lineage.
- **Inventory:** `adjust` (regulatory reason code + note, e.g. `audit`, "mis-count in processing"),
  `move` (change section), **`convert`** (N source lots → 1 output lot with explicit linkage),
  **`split`** (sub-lotting: one source → output qty).
- **Laboratory/QA:** create `Lab Sample` from inventory (sub-lot); `Sample::Destroy` (lab destroys
  material) vs `Sample::Void` (material returned to supplier); `Result::Create` with metric rows
  (example payload: THC 12.3456 percent, LOD/LOQ per analyte; pesticides with **CAS identifiers** in
  ppb); `Result::Void` is again a two-step confirm.
- **B2B transfer:** Outgoing (manifest) prepared with target license + line items → **commit** →
  receiver files matching **Incoming → accept** → material enters target license inventory.
- **Retail:** B2C sale items tied back to specific inventory lots [S6][S7].
- **Access control:** RBAC built on the Casbin library; per-user ACLs; user access logging [S7].

### 1.3 Reporting engines, state adapters, CCRS-style reporting

- **cre-adapter** [S8] — "API Adapter for BioTrackTHC, LeafDat, METRC, WCIA, and CCRS"; documented
  coverage: BioTrack (Hawai'i, Illinois, New Mexico, Puerto Rico), METRC (Alaska, California,
  Colorado, Maine, Massachusetts, Michigan, Montana, Nevada, Oklahoma, Oregon, …). High-level API
  (`license()`, `crop()`, `inventory()` …) over each state engine.
- **pipe** — "Common interface/API Wrapper for different cannabis compliance reporting engines
  (CRE)" [S9]; **ccrs** — "Tracking for the WSLCB CCRS" (Washington's Cannabis Central Reporting
  System) [S9][S18].
- **Lab portal** [S3] — three documented API operations (Create Lab Sample, Update Lab Sample,
  Search Lab Result Data); COAs submitted "to your customers and your state's regulatory system";
  integrates with BioTrack, METRC, MJ Freeway/LeafData.
- **Pub / Data / Meta** — public data-sharing portal, cannabis data-analysis portal, Metabase
  interfaces [S9]; **Sso** — authentication supporting OAuth2 [S9].

**Takeaway for SFT:** OpenTHC proves that the cannabis overlay can live as a clean object model on
top of generic lots and events: *license container*, *plant vs lot duality*, *sample = sub-lot*,
*analyte rows with LOD/LOQ*, *manifest as first-class object*, *quarantine as an area/state*,
*waste as a collect type*, *destruction as a confirmed two-step*. Every CAN-F item in §4 has an
OpenTHC precedent except recall simulation.

---

## 2. Tool profiles (publicly documented features only)

**METRC (Franwell, Inc.)** — State-mandated track-and-trace used across many U.S. states; per-state
API instances (e.g. api-or.metrc.com, api-ca.metrc.com) with published endpoint docs covering
plants, plant batches, harvests, packages, items/strains, transfers, lab tests and sales
receipts [S10]. Documented mechanics: immature plant lots up to 100 plants under one plant tag,
individual flowering plants tagged; packages created from immature plants, harvest batches,
**testing packages**, production batches and other packages; harvest waste types ("Plant Material",
"Fibrous", "Root Ball") reported as incurred; harvest "Finish" closes a harvest batch (residual =
moisture loss; 60-day completion window in California); transfer manifests; lab testing; retail
sales; report exports [S10][S12]. **Metrc Connect** is the validated-integrator API program and
"allows state medical registries to validate patient limits at the point of sale" [S11]; Metrc
support bulletins document patient-limit lookup (Maryland) and 14-day rolling purchase limits with
patient/caregiver validation (South Dakota) [S13][S14]. Tags/UIDs are RFID-based (California
deck [S12]). API access requires validated-integrator keys plus per-licensee user keys; the sandbox
is gated [S10][S11].

**BioTrack THC (BioTrack / Bio-Tech Medical Software, Inc.)** — Two product lines: commercial
seed-to-sale software (cultivation, processing, dispensary POS, BioTrack Pay payments, Cannalytics
analytics, hemp tracking) and **government traceability** (state seed-to-sale systems; Florida OMMU
is documented on their site; earlier contracts used the name BioTrackTHC — Hawai'i 2016, North
Dakota 2018 per *third-party* industry coverage) [S15]. Documented traceability content: products
linked to plant origin; each sale tracked to patient or customer; **medical patient ID cards,
patient information and sales limitations validated in real time**; processing "conversions to
source material, document waste and destruction, log chain of custody"; POS "enforce dispensing
limits, communicate recalls quickly and securely"; QA "document pesticide usage, record THC/CBD
profile, identify contaminated product" [S17]. BioTrack also documents **full integrations with
METRC state systems and Leaf Data Systems** [S16]. API access is by request (email, signed
document, then sandbox + docs) per their Florida page [S15].

**Leaf Data Systems** — Government track-and-trace platform; operational as Washington State's
traceability system from 2018-02-01 [S18]; vendor materials (2020) describe a closed-loop platform
with tagging, a mobile app ("first mobile-enabled, seed-to-sale government traceability platform"),
deployments in Pennsylvania and Washington, Utah planned, and compliance data "available within 15
minutes" [S19]. The Washington user manual documents **Global IDs** (state-prefixed, unique per line
item), manifests for transport, inventory types (mature plants must be converted to inventory before
entering an inventory transfer), and SAW-account login for direct users [S20]. **Status caveat:**
Washington transitioned **off** Leaf Data Systems to the in-house **Cannabis Central Reporting
System (CCRS)** [S18]; ownership is attributed to Akerna (*third-party*). Treat as legacy/dated.

**Canix** — Cannabis ERP + seed-to-sale for cultivators, manufacturers, distributors [S21].
Documented: plant/plant-batch tracking, harvests, packages, bills of materials, manufacturing
batches and runs, purchase/sales orders, customers, vendors, standard costing, BI reporting; deep
**two-way real-time Metrc sync** (Metrc Connect validated integrator; submissions queue and replay
when Metrc is down) and BioTrack integration (incl. documented **BioTrack→Metrc migration**
workflow: locations, strains, plant batches, items, incoming transfers) [S21]. Canix Mobile (Metrc
facilities only) documents scanning plant tags for harvest, **auditing**, moving plants, changing
growth phases and **destroying plants**, with scale adapter and RFID reader ("touchless
harvesting") [S21]. **Offline data entry** appears in *third-party* reviews/listings [S30] but is
not confirmed in the Canix help-center pages read — **unverifiable** from first-party docs.

**GrowFlow** — Cannabis business management in two products: **GrowFlow Retail** (dispensary POS +
inventory + compliance) and **GrowFlow Wholesale** (cultivation, processing, manufacturing,
distribution) [S22]. Documented: seed-to-sale tracking with "full visibility into every plant,
batch, and package"; automated recording of plant movements, conversions, transfers and sales with
state reporting "in the background"; **verified integrator with Metrc, BioTrack, and CCRS**;
audit-ready logging from plant tags to transfer manifests; automated reports and alerts [S22].
COA ingestion, patient limits and offline capture: **unverifiable** from public pages read.

**Distru** — Cannabis ERP + B2B commerce for brands and distributors [S23]. Documented: inventory,
production, purchase and sales orders, **live costing (real input cost per finished package)**,
Metrc compliance "built from what you scanned … review it, then press sync" (Metrc validated
integrator; vendor claims 3.5M+ synced events); sales orders auto-populate **Metrc transfer
manifests** (manifest "in about 60 seconds", driver + delivery date left to fill); DistruCommerce
wholesale menus on the same inventory record, buyers get **COAs** and invoices; QuickBooks Online
posting (Xero named as compatible); integrations include Metrc and BioTrack (*third-party*
directory [S29]), LeafLink, Headset, Dutchie, BLAZE, Treez; mobile **Pick-n-Pack** app; CRM with
customer map and route planning; virtual and Metrc-registered locations, multi-state [S23].
Offline capture: **unverifiable**.

**Flourish (Flourish Software)** — Enterprise seed-to-sale ERP for cannabis/hemp uniting
cultivation, manufacturing, distribution and retail [S24]. Documented on their site: cultivation
tracking with yield forecasting, manufacturing production runs with input tracking, distribution
and retail POS, **"Automated Compliance Track & Trace"**, COGS tracking, label printing, dashboards
(inventory, delivery planning, **compliance reports**, cultivation, manufacturing, sales) [S24];
their own comparison blog claims "end-to-end traceability from cultivation to sale" and "instant
reporting for audits and compliance" [S24]. Metrc/BioTrack compliance and QuickBooks/Sage Intacct
accounting integrations appear in *third-party* spec listings — treat those specific connectors as
**partially unverifiable**. COA ingestion / patient limits / offline: **unverifiable**.

**Simplifya** — Compliance-operations software (not track-and-trace): **Simplifya Protect** turns
state regulations into yes/no **self-audit checklists by license type**; SOP template packages tied
to state regulations with version tracking and employee assignment; **Smart Cabinet** document
storage with a required-documents "cheat sheet"; **License Tracker** for expiration/renewal dates;
audits date/time/staff-stamped, shareable with banks, insurers and agencies; corrective-action task
management; **RegFinder** multi-state regulation search and **Market Guide** state summaries
[S25]. Useful precedent for the *compliance-workflow* layer around our packs.

**365 Cannabis** — Vertically integrated cannabis ERP built on **Microsoft Dynamics 365 Business
Central** (Microsoft Gold Partner) [S26]. Documented modules: Financials, CRM, Distribution,
Cultivation, Processing, Compliance, Cannabis Analytics & Reporting, training; cannabis-specific
batch tracking, tax management and seed-to-sale integration; multi-facility/multi-company/multi-
entity, language and currency support (acquirer press release [S26]), tablet/mobile access [S26].
Acquired by Akerna (press release [S26]). Its own pages carry thin feature-level detail; deeper
claims = **unverifiable**.

**Treez** — Enterprise cannabis **retail** platform: **SellTreez POS**, **TreezPay** cashless
payments, **Treez Ecommerce**, **Treez Loyalty**, **Retail Analytics**, open API + partner
integrations [S27]. Documented retail workflows: multi-store management, user permission
management, blind cash-drawer reconciliation, inventory counts and error resolution, customer
data for upsell/discounting, and POS that can "connect with your state track and trace
system" [S27]. METRC/BioTrack "compliance built-in" appears in *third-party* directory copy —
**partially unverifiable**. Patient/medical limit enforcement: **unverifiable**.

---

## 3. Comparison table

| capability | OpenTHC | METRC | BioTrack | Canix | GrowFlow | Distru | Flourish | SomaFoodTracking today | GAP |
|---|---|---|---|---|---|---|---|---|---|
| Plant / seed-to-sale granularity | ✅ per-`Plant` + `Plant_Collect` raw/net; lots [S6][S7] | ✅ plant tags, immature lots ≤100, harvest batches, packages [S10][S12] | ✅ plants, batches, conversions to source material [S17] | ✅ plant/plant-batch, harvest, package, RFID scan [S21] | ✅ "every plant, batch, and package" [S22] | ⚠ package/scan-level ERP; plant detail partial [S23] | ⚠ cultivation propagation→harvest module [S24] | ⚠ crop packs = **stage-level** (16/21/17 stages) + **lot-level** genealogy; **no per-plant records** | CAN-F2 |
| Strain / seed certification | ⚠ `Variety` + public VDB; no certification records [S4][S6] | ⚠ strain fields on plant batches/strain creation; seed certification **unv** [S12][S21] | ⚠ "record strain variances"; certification **unv** [S17] | ⚠ strains created in Metrc during migration; certification **unv** [S21] | **unv** | ⚠ variety on line items; certification **unv** [S6] | **unv** | ⚠ `crop_variety` KDE + SomaVDB planned (SFT-06 §7, `[VERIFY]`) | CAN-F13 |
| Waste / destruction manifests | ✅ `wet-waste`/`dry-waste` collect types; plant delete = 2-step destruction confirm [S6][S7] | ✅ waste types per harvest/plant; destruction + waste recording [S10][S12] | ✅ "document waste and destruction" [S17] | ✅ destroying plants documented in mobile app [S21] | ⚠ conversions logged; destruction manifest **unv** [S22] | **unv** | **unv** | ❌ **no destruction/waste CTE** in `catalog.py` | CAN-F3 |
| Quarantine & release | ✅ `Section` type `inventory-quarantine` [S6] | ⚠ "on hold" collections for plants/harvests/packages [S10] | **unv** | ⚠ package availability statuses article exists; details **unv** [S21] | **unv** | **unv** | **unv** | ❌ no quarantine state; lots are `active`/allocated only | CAN-F4 |
| Lab sample + COA ingestion | ✅ `Lab_Sample` sub-lot → `Lab_Result`/`Lab_Result_Metric` (LOD/LOQ/limit, CAS pesticides), COA PDF link [S3][S6][S7] | ✅ testing packages + lab results attached to packages [S10][S12] | ⚠ "record THC/CBD profile, identify contaminated product" [S17] | ⚠ lab results via Metrc sync; COA store **unv** [S21] | **unv** | ⚠ buyers manage COAs on commerce side (*third-party* [S29]) | **unv** (lab testing only in *third-party* listings) | ⚠ `quality_inspection` CTE (`test_results` KDE) + Odoo `record_lab_analysis`; **no analyte rows / COA objects** | CAN-F5 |
| Transfer manifests between licenses | ✅ `B2B_Incoming`/`Outgoing` = "Manifest, Transfer"; commit→accept; `Vehicle` [S6][S7] | ✅ transfers w/ manifest PDFs, deliveries, transporters [S10][S12] | ⚠ chain of custody logged; manifest detail **unv** [S17] | ⚠ manifest numbers onto invoices; Metrc transfers synced [S21] | ✅ "plant tags to transfer manifests" logged [S22] | ✅ sales order → Metrc transfer manifest auto-built [S23] | ⚠ distribution/delivery dashboards; manifest detail **unv** [S24] | ⚠ `transfer_of_custody`/`shipment_dispatch`/`delivery_confirmation` CTEs (KDE-rich); **no license-typed manifest doc** | CAN-F6 |
| Inventory reconciliation (audit reports) | ✅ `Inventory/Adjust` w/ reason codes (`audit`), `qty_initial` vs `qty` [S6][S7] | ✅ reports + adjustments [S10][S12] | ⚠ batch/lot history for recall/quality [S16] | ✅ RFID **auditing** flows; reconcile vs Metrc [S21] | ⚠ "audit-ready" records [S22] | ⚠ sync-reconcile vs Metrc (*third-party* [S29]) | ⚠ compliance report dashboards [S24] | ⚠ `reconciliation` CTE (delta/reason/location) + POS FIFO ledger; no count-vs-ledger report | CAN-F7 |
| Purchase / POS integration | ✅ `B2B_Sale`/`B2C_Sale` + OpenTHC/POS retail suite [S6][S7][S9] | ✅ sales receipts; retail reporting [S10][S12] | ✅ dispensary POS + BioTrack Pay [S15] | ✅ POs/SOs, invoicing, QuickBooks [S21] | ✅ retail POS product + ordering [S22] | ✅ PO/SO + QuickBooks/Xero + B2B menus [S23] | ⚠ retail POS module; accounting via QuickBooks/Sage Intacct (*third-party*) [S24] | ✅ **POS engine done** (FIFO allocation, sales, payments) + Odoo finance seam (docs/28 WS0) | — (strong) |
| Patient / customer limits (medical) | ⚠ `Contact_Type` Patient/Caregiver [S6]; limit logic **unv** | ✅ patient limit lookup & rolling purchase limits; registry validation at POS [S11][S13][S14] | ✅ patient ID cards; "sales limitations validated in real time"; dispensing limits enforced [S17] | **unv** | **unv** | **unv** | **unv** | ❌ `retail_sale` CTE only; no customer registry or limits | CAN-F8 |
| Reporting to state (API) | ✅ CRE adapters (BioTrack/METRC/LeafDat/WCIA/CCRS), Pipe, CCRS tool [S8][S9] | ✅ it **is** the state system; API per state [S10] | ✅ it **is** the state system (FL/HI/ND…); API by request [S15][S17] | ✅ pushes to Metrc/BioTrack on client's behalf [S21] | ✅ verified Metrc/BioTrack/CCRS integrator [S22] | ✅ Metrc validated integrator [S23] | ⚠ "automated compliance track & trace" [S24] | ❌ no regulatory-reporting adapter of any kind | CAN-F9 |
| Offline mobile capture | ⚠ web app on any device, "works over slower networks"; offline **unv** [S2] | ❌ web UI; offline **unv** | **unv** | ⚠ offline claimed *third-party* only [S30]; help docs don't confirm (**unv**) [S21] | **unv** | ⚠ mobile Pick-n-Pack (online) [S23]; offline **unv** | **unv** | ⚠ TypeScript PWA exists (DEC-L24 — Flutter was the client at benchmark time); offline capture planned only (docs/28 §2) | CAN-F10 |
| Multi-license tenancy | ✅ `Company`→N `License` containers; every event on ≥1 license [S5][S7] | ⚠ one account per licensee; per-license user keys [S11] | ⚠ state systems per license; multi-license **unv** | ⚠ multi-facility BI; "multi-license reporting" *third-party* [S30] | ⚠ multi-license operators cited [S22] | ✅ multi-state, virtual + Metrc-registered locations [S23] | ⚠ multi-subsidiary ERP (press release [S26]) | ⚠ multi-tenant orgs/farms ✅; **no License entity** (SFT-06 §6 lists license directory as overlay TODO) | CAN-F11 |
| Recall simulation | **unv** (Pub/Data portals analyze; no simulator documented) [S4][S9] | **unv** | ⚠ "communicate recalls quickly and securely" (execution, not simulation) [S17] | **unv** | **unv** | **unv** | **unv** | ⚠ `apps/recall` **blast radius** = real genealogy scope; no what-if scenario runner | CAN-F12 |

---

## 4. Build list — the cannabis pack backlog (CAN-F*)

Each item: **title** · what it does · **precedent** (which competitor documents it correctly) ·
**acceptance note** (what a test asserts). All are configuration/overlay on the existing CTE engine
per SFT-06 §6 — "as configuration, never schema" — except where new models are explicitly named.

**CAN-F1 — Cannabis license registry (License + License_Type).**
What: `CannabisLicense` record (license_number, `License_Type` — e.g. producer/processor/retailer/lab
— expiry, region, status) anchored to `Organization`/Directory orgs; transfer and sale CTEs can
validate that both parties hold valid, non-expired licenses of compatible types.
Precedent: OpenTHC `License`/`License_Type` as the mandatory container of every tracked event
[S5][S6][S7]. Acceptance: creating a transfer whose target license is expired raises
`invalid_license`; every cannabis-overlay event carries ≥1 license reference.

**CAN-F2 — Plant & plant-batch tracking overlay.**
What: `Plant` (tag/UID, variety FK, mother designation, growth phase state: propagation →
vegetative → flowering) + `PlantBatch` (seed/clone cohorts); phase changes and moves recorded as CTE
events; harvest links plants → output lot (genealogy edge). Plant identity is **separate from**
`Lot` (Lot stays the FSMA/GS1 unit per SFT-06 §12).
Precedent: OpenTHC `Plant` + create/modify/grow + collect flows [S6][S7]; Metrc plant tags +
immature plant lots ≤100 [S12]. Acceptance: a harvest event references ≥1 plant and creates a lot
whose `LotLink` parents include the plants; phase transitions are append-only events.

**CAN-F3 — Destruction / waste manifest.**
What: new `destruction` CTE type (catalog addition — the one schema-touching change) with KDEs:
`destruction_date`, `waste_type` (plant material / wet / dry / fibrous…), `quantity`, `reason_code`,
`method`, `witness_or_authority_ref`, plus `DestructionManifest` grouping multiple lots/plants;
quantity-conserving against source lots; two-step confirm semantics (scheduled → confirmed).
Precedent: OpenTHC waste collect types + two-step plant-delete destruction [S6][S7]; Metrc harvest
waste types + waste recording [S10][S12]; BioTrack "document waste and destruction" [S17].
Acceptance: confirmed destruction reduces lot quantity via a compensating event (never an update),
rejects quantity > available, and shows in the hash chain.

**CAN-F4 — Quarantine & release state machine.**
What: lot (and plant) states `quarantine → released | rejected | destroyed`, with reason + release
authority; a quarantined lot is excluded from POS FIFO allocation and from transfer manifests;
release/reject are recorded events. Model quarantine as both state and area (OpenTHC Section type).
Precedent: OpenTHC `Section` type `inventory-quarantine` [S6]; Metrc "on hold" collections [S10].
Acceptance: `fifo.allocate` raises `LotUnavailableError` for quarantined lots; release event flips
state and the same lot then allocates; state history is reconstructible from events.

**CAN-F5 — COA / lab analyte records.**
What: `LabSample` (sub-lot of a source lot, quantity taken) + `LabResult` (lab org, technician,
COA document → evidence hash/URI, issued_at) + `LabResultMetric` rows (analyte ref from the
SFT-06 §6 test-panel set: cannabinoids/terpenes/pesticides/mycotoxins/heavy-metals/microbes;
`qom`/`uom` mg/g · percent · ppb · ppm; **LOD, LOQ, action limit**; status pass/fail/nd/na).
Failed results can trigger quarantine (CAN-F4) and block release.
Precedent: OpenTHC `Lab_Sample`/`Lab_Result`/`Lab_Result_Metric` + COA certificate URL + CAS
identifiers for pesticides [S3][S6][S7]; Metrc testing packages + lab results [S10][S12].
Acceptance: a COA with a failing analyte leaves the lot unreleasable; every analyte row round-trips
through the event envelope KDEs; COA PDF hash is verified against stored evidence.

**CAN-F6 — License-to-license transfer manifest.**
What: `TransferManifest` (manifest_number, source_license, target_license, vehicle + driver,
depart_at/arrive_at, line items = lots + quantities, status: draft → committed → in_transit →
accepted | rejected) mapped onto existing `shipment_dispatch`/`transfer_of_custody`/
`delivery_confirmation` CTEs; accept creates `product_receiving`; printable manifest document.
Precedent: OpenTHC `B2B_Incoming`/`B2B_Outgoing` commit→accept + `Vehicle` [S6][S7]; Metrc
transfers with manifest PDFs [S10][S12]; Distru sales-order→manifest generation [S23].
Acceptance: a committed manifest reserves its lots (no double-sell in POS); receiving acceptance
balances quantities (tolerance per FR-SFT-05) and links orgs across tenants/licenses.

**CAN-F7 — Inventory reconciliation (audit) report.**
What: periodic count sessions (per facility/license) capturing physical count vs ledger quantity per
lot, variance + reason codes written as `reconciliation` CTE events, and an audit report export
(dated, signed, variance totals) suitable for regulator inspection.
Precedent: OpenTHC `Inventory/Adjust` with reason codes and `qty_initial` vs `qty` [S6][S7]; Canix
RFID auditing + reconcile-vs-Metrc [S21]; Metrc reports + adjustments [S10][S12].
Acceptance: sum(ledger qty) + sum(variance events) = counted qty per lot after a session; report
regenerates deterministically from events.

**CAN-F8 — Patient/customer registry & purchase limits (medical).**
What: `Customer`/`Patient` registry (ID type/number, caregiver link, validity dates) + configurable
limit rules (e.g. X g flower / Y mg THC per rolling N-day window, per jurisdiction pack); POS
`retail_sale` refuses or warns above limit; limit check is enforced against cumulative sales.
Precedent: OpenTHC `Contact_Type` Patient/Caregiver [S6]; BioTrack patient ID cards + real-time
sales-limit validation + dispensing limits [S17]; Metrc patient-limit lookup and 14-day rolling
limits bulletins + registry validation at POS [S11][S13][S14].
Acceptance: a sale exceeding the rolling limit raises `purchase_limit_exceeded`; limit windows
compute from prior `retail_sale` events, not a separate counter.

**CAN-F9 — Regulatory reporting adapter (CRE-style).**
What: an adapter interface (`license()`, `crop/plant()`, `inventory()`, `transfer()`, `sale()`) with
per-jurisdiction output modules — starting with a deterministic CSV/JSON report package (Ecuador:
ARCSA/competent-authority format TBD by the regulation research doc) — versioned, testable against
golden files. Built as *report generation from our event store*, not a state-system clone.
Precedent: OpenTHC cre-adapter + Pipe (BioTrack/METRC/LeafDat/WCIA/CCRS) and WSLCB CCRS tooling
[S8][S9][S18]. Acceptance: golden-file tests per jurisdiction; every report row traceable to an
event id (no derived-only numbers).

**CAN-F10 — Offline mobile capture with sync ledger.**
What: TypeScript PWA (soma-ts) stage/collect/destruction capture works without connectivity; queued commands carry
ULIDs and idempotency keys; sync replays into `record_event` (duplicate `source` rejected
idempotently per SFT-06 §10.5) with an explicit conflict log for review.
Precedent: Canix mobile capture of harvest/audit/move/destroy with hardware (offline claim is
*third-party*-only [S30]) [S21]; OpenTHC "works well over slower networks" [S2].
Acceptance: capture 10 events in airplane mode → sync once → exactly 10 chain entries; re-sync adds
0; conflicting edits surface in a conflict queue, never silently overwrite.

**CAN-F11 — Multi-license tenancy & license-scoped inventory.**
What: inventory, plants and events scoped to (tenant, license); cross-license stock movement
requires a manifest (CAN-F6); console can switch active license the way it switches farms today;
license expiry cascades (no transfers out of expired licenses).
Precedent: OpenTHC "every tracked event will be associated with a minimum of one license" and the
Company→License container rule [S5][S7]; Distru virtual + Metrc-registered locations [S23].
Acceptance: queries never mix lots across licenses; a cross-license move without a manifest is
rejected; tenant isolation tests extended to license level.

**CAN-F12 — Recall scenario simulation.**
What: a what-if runner over the existing genealogy: pick seed lots / date window / contaminant rule →
compute blast radius (upstream + downstream, `apps/recall` today), produce a mock notification list
and disposition plan (quarantine → destroy), tagged `simulation=true` and stored apart from real
events so real compliance data is untouched.
Precedent: BioTrack "communicate recalls quickly and securely" documents recall execution [S17];
no vendor documents true simulation — **SFT can lead here**.
Acceptance: a simulation writes zero events to the production chain; its report lists the same lots
as `blast_radius` for the equivalent real query; re-running is deterministic.

**CAN-F13 — Strain/variety registry with provenance & certification refs.**
What: SomaVDB cannabis variety records (name, lineage, chemotype, type enum) + provenance fields
(seed/clone source, source license) and **certification document evidence** (state-certified seed or
lab-verified genetics) as content-addressed attachments; variety referenced by plants and lots.
Precedent: OpenTHC `Variety` + public VDB [S4][S6]; Metrc strain fields on plant batches and
strain creation during migrations [S12][S21]. Acceptance: a plant cannot be created without a
resolved variety; certification docs are hash-verified evidence objects; variety history is
append-only.

---

## 5. Sources (all public; fetched 2026-12-08)

**OpenTHC**
- [S1] https://openthc.com/ — product suite (App / POS / Lab / Reg) and service links
- [S2] https://openthc.com/app — seed-to-sale app: web/mobile, BioTrack/LeafData/METRC interfaces
- [S3] https://openthc.com/lab — LIMS + QA portal; COA to customers & state; 3 API operations
- [S4] https://openthc.com/api — common API/data-model proposal; service map (CRE, Bunk, Data, P2P, Pipe, QA)
- [S5] https://github.com/openthc/api — Common API repo: license config/operational data model (GPL-3.0)
- [S6] https://api.openthc.org/data-model — schema reference (Plant, Plant_Collect, Lab_*, B2B/B2C, Section, …)
- [S7] https://api.openthc.org/doc/asciidoctor/ — API manual (plants, collect, inventory convert/split, lab, B2B, RBAC)
- [S8] https://github.com/openthc/cre-adapter — adapters for BioTrack, METRC, LeafDat, WCIA, CCRS (per-state list)
- [S9] https://github.com/openthc — org repo list (pos, pub, cre, common, sso, data, pipe, ccrs, meta, docker)

**Metrc (first-party)**
- [S10] https://api-or.metrc.com/Documentation/PrintableList — published Web API docs (harvests, waste types, testing packages, on-hold collections)
- [S11] https://www.metrc.com/track-and-trace-technology/metrc-connect — Metrc Connect API; registry patient-limit validation at POS
- [S12] https://www.metrc.com/wp-content/uploads/2021/10/Introduction-To-California-Track-and-Trace-slide-deck.pdf — plant lots/tags, packages, waste, harvest finish, transfers, testing, sales, reports
- [S13] https://www.metrc.com/wp-content/uploads/2021/10/MD_IB_050-_Patient_Limit_Lookup_OneStop.pdf — patient limit lookup bulletin (MD)
- [S14] https://www.metrc.com/wp-content/uploads/2023/10/SD_IB_0014-Purchase-Limits-Guidance.pdf — 14-day rolling purchase limits (SD)

**BioTrack (first-party)**
- [S15] https://biotrack.com · https://biotrack.com/legislation/florida — solutions overview; Florida state system + API request process
- [S16] https://biotrack.com/biotrack-features — METRC + Leaf Data integrations; inventory, batch/lot, yield
- [S17] https://biotrack.com/solutions/government-seed-to-sale-solutions — patient IDs, dispensing limits, waste/destruction, recalls, QA profiles

**Leaf Data Systems / Washington**
- [S18] https://lcb.wa.gov/ccrs · https://content.govdelivery.com/accounts/WALCB/bulletins/1d75201 — WSLCB: Leaf Data go-live 2018-02-01; later transition off Leaf Data to in-house CCRS
- [S19] https://leafdatasystems.com/wp-content/uploads/2020/03/100919-leaf-state-flyer.pdf — government platform flyer (mobile app, PA/WA, data in 15 minutes)
- [S20] https://lcb.wa.gov/sites/default/files/publications/Marijuana/traceability/WALeafDataSystems_UserManual_v1.37.5_TestingLaboratoryUser.pdf — Global IDs, manifests, inventory types, SAW login

**Commercial tools (first-party unless noted)**
- [S21] https://www.canix.com · https://help.canix.com/hc/en-us/articles/47278175700884-Canix-Mobile-App-Overview · https://www.canix.com/blog-posts/cannabis-inventory-management-software-the-complete-guide · https://help.canix.com/hc/en-us/articles/37301336625044-Metrc-Illinois-Migration-Process
- [S22] https://www.growflow.com/seed-to-sale/tracking · https://www.growflow.com/seed-to-sale/compliance · https://www.growflow.com/software
- [S23] https://www.distru.com/erp · https://www.distru.com/solutions/wholesale-cannabis-software · https://www.distru.com/cannabis-blog/cannabis-erp-software-explained-for-operators
- [S24] https://www.flourishsoftware.com · https://www.flourishsoftware.com/blog/best-cannabis-erp-seed-to-sale-software
- [S25] https://www.simplifya.com/simplifya-self-audits-sops · https://www.simplifya.com/licensed-operators
- [S26] https://365cannabis.com · https://365cannabis.com/microsoft-erp-for-cannabis · https://www.nasdaq.com/press-release/akerna-to-acquire-365-cannabis-built-on-microsofts-dynamics-365-business-central-and (acquirer press release — *third-party* on product detail)
- [S27] https://www.treez.io · https://www.treez.io/blog/how-to-use-cannabis-pos-for-cash-drawers-management

**State program & secondary (weaker evidence, labelled in text)**
- [S28] https://cannabis.ca.gov/licensees/track-and-trace/ — CA DCC: track-and-trace records movement, transfer and status of goods (Metrc item-category guidance)
- [S29] https://www.cannabisregulations.ai/business-directory/distru — *third-party* directory (Distru COA handling, BioTrack sync, Metrc-down workflow)
- [S30] https://softwareconnect.com/reviews/canix — *third-party* review (offline mobile claim, feature list)

---

## 6. Open questions

1. **`destruction` CTE placement** — CAN-F3 is the only item that touches `catalog.py`. Confirm
   with the A2A claim on `apps/traceability/domain/catalog.py` (REQ-13 cooling row) that adding a
   `destruction` type is in-scope for the cannabis wave, and whether waste events need their own
   type or are destruction sub-KDEs.
2. **Catalog count drift** — `docs/06` §11 says "20 types"; `catalog.py` now holds 22 (cooling +
   others added since). Needs a reconciliation pass so the FSMA mapping table stays truthful.
3. **Ecuador jurisdiction targets for CAN-F9** — which authority/format (ARCSA medicinal cannabis
   vs. general SENASA/agro flows) the first reporting module should emit; blocked on the
   regulation research doc's conclusions. Nothing is hard-coded until then.
4. **Plant identity vs. crop packs** — CAN-F2 plant records must not fork the stage engine:
   propose `Plant` events *inside* existing pack stages (e.g. cacao/banana packs stay lot/stage
   level; a future `cannabis` pack adds plant-tag capture at specific stages). Needs pack-design
   review with `docs/29` as source of truth.
5. **Patient data & privacy** — CAN-F8 stores identity data; confirm interaction with
   `docs/09_SECURITY_AND_PRIVACY.md` (retention, redaction in public portal) before modeling.
6. **License verification source** — CAN-F1 stores license numbers; is there any authoritative
   registry to validate against (state/country), or is it operator-asserted data with document
   evidence only (OpenTHC's approach)?
7. **Recall simulation storage** — CAN-F12 simulations must live outside the event chain (which is
   append-only + hashed). Propose a separate `recall_scenario` table reusing `blast_radius`; confirm
   no anchoring of simulation output to the blockchain track.
8. **Canix/Flourish offline & COA claims** — only *third-party* evidence exists; if these rows
   matter for positioning, request vendor docs or demos before asserting anything publicly.
