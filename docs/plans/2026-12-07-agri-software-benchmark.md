# Real Benchmark — Global Agriculture Software vs SomaFood

**Date:** 2026-12-07 · **Method:** live-sourced feature data pulled from every vendor site +
GitHub, then compared on a fixed 24-row capability schema. No invented features; every cell
sourced. SomaFood column = honest self-assessment of the codebase.

Platform columns are filled from three parallel research passes (OpenAgri + open-source,
commercial A, commercial B). This doc holds the **schema, the SomaFood self-assessment, and the
integration thesis**; platform data merges in below.

---

## 1. Benchmark schema (24 capabilities)
Field mapping · Crop cycles · Rotation board · Agronomy/scouting · Pest & disease · Spray records ·
Input records · Irrigation · Weather/NDVI · Tasks/labor · Harvest/yield · Inventory · Equipment ·
Livestock · Traceability/compliance · Financials · Reporting · Multi-farm · POS/commerce ·
**ERP integration** · Mobile/offline · Roles/security · Open-source/license · Interoperability.

Legend: ✅ yes · ⚠️ partial/add-on/higher-tier · ❌ no · ? unclear.

## 2. SomaFood self-assessment (our column — honest)

| # | Capability | Coverage | Note |
|---|---|---|---|
| 1 | Field/land mapping & boundaries | ✅ | Leaflet + OSM + Nominatim; whole-farm + per-area polygons |
| 2 | Crop cycles & season planning | ⚠️ | crop lifecycle stages + planting date; planning board thin |
| 3 | Crop rotation & planning board | ❌ | not built yet |
| 4 | Agronomy: scouting & observations | ⚠️ | activities/events exist; structured scouting thin |
| 5 | Pest & disease / decision support | ❌ | **gap → OpenAgri pest service** |
| 6 | Spray & crop-protection records (REI/PHI) | ⚠️ | input application events; REI/PHI not explicit |
| 7 | Input & application records | ✅ | InputMaterial + JADAM inputs + cost chain |
| 8 | Irrigation management | ⚠️ | water_source field; **gap → OpenAgri irrigation** |
| 9 | Weather / climate / NDVI / forecast | ❌ | sensors only (soil moisture/temp); **gap → OpenAgri weather** |
| 10 | Tasks, work orders & labor | ⚠️ | activities + people registry; no work orders/hours |
| 11 | Harvest, yield & quality | ✅ | production lots + lab analysis + quality gate |
| 12 | Inventory / stock (lots, batches) | ✅ | Lot + POS FIFO + Odoo inventory |
| 13 | Equipment / machinery / maintenance | ⚠️ | Resource registry; no maintenance scheduling |
| 14 | Livestock & grazing | ⚠️ | barn/pasture area types; no animal records yet |
| 15 | Traceability & food-safety compliance | ✅ | CTE/KDE + GS1 + QR + recall blast radius (**strong**) |
| 16 | Financials: budget/cost/margin | ✅ | **via Odoo ERP** (division of capacity) |
| 17 | Reporting & dashboards | ⚠️ | dashboards; **gap → OpenAgri reporting** |
| 18 | Multi-farm / multi-site / multi-tenant | ✅ | multi-tenant, unlimited farms |
| 19 | POS / commerce / e-commerce | ✅ | Farm POS engine (FIFO/payments/SRI) (**strong**) |
| 20 | **ERP integration** | ✅ | **Odoo via MCP bridge — finance/inventory/SRI** (**killer feature**) |
| 21 | Mobile & offline / edge | ⚠️ | TypeScript PWA client (DEC-L24 — Flutter was the client at benchmark time); offline till planned; edge via Voyant |
| 22 | Roles / security / multi-tenant | ✅ | FarmMembership roles + audit + hash-chain |
| 23 | Open source & license | ✅ | **Apache-2.0** |
| 24 | Interoperability standards | ⚠️ | GS1 Digital Link + REST; **OCSM/NGSI-LD → adopt OpenAgri** |

## 3. Integration thesis — "best open source connected to an ERP"

**OpenAgri (EU Horizon, EUPL) and SomaFood (Apache-2.0) are complementary, not competing.**

- **OpenAgri provides the open-source services SomaFood lacks** — Digital Farm Calendar, Weather
  Data, Pest & Disease decision support, Irrigation analytics (ETo + soil-moisture engine),
  Reporting (CAP/SAIO/GlobalGAP/organic/PDO), Gatekeeper (API gateway + auth), and the **Common
  Semantic Model (OCSM)** for interoperability. These map 1:1 onto SomaFood gaps #3, #5, #8, #9, #17, #24.
- **SomaFood provides what OpenAgri does NOT build** — the **POS → ERP (Odoo) → SRI** finance and
  e-invoicing layer, traceability-to-the-receipt (QR/GS1/recall), and a **multi-tenant SaaS console**.
  OpenAgri is a library of microservices; SomaFood is the connected product.

**How to integrate cleanly (license-safe):** call the OpenAgri services over **REST / JSON-LD (OCSM)**
as **separate processes** (their microservices architecture is designed for this). SomaFood (Apache-2.0)
calling EUPL services over the network is **not** a derivative work — no license contamination. The
**Gatekeeper** becomes our identity/authorization proxy; **OCSM** becomes the shared data model so
SomaFood, Odoo, and OpenAgri all exchange the same agri-food semantics (pairs with GS1 for the
trace side).

**Result:** an open-source farm platform that is *the best connected to an ERP* — OpenAgri's
standards-compliant agronomy services + SomaFood's POS/trace/ERP finance, unified by OCSM + GS1.

## 4. Detailed platform matrices (sourced evidence)

Legend: ✅ yes · ⚠️ partial/add-on/higher-tier · ❌ no · ? unclear.

### 4A. Commercial leaders (A) — Agworld · Granular · Traction Ag · FarmERP · Farmbrite · Conservis

**Agworld** (proprietary) — *no ERP connector; links to accounting (Figured, Pinion) + machinery (JD/CNH).*
| # | Capability | Cov | Note |
|---|---|---|---|
|1|Field/land mapping & boundaries|✅|Farm/field hierarchy; boundary maps|
|2|Crop cycles & season planning|✅|Detailed field-by-field crop plans|
|3|Crop rotation & planning board|⚠️|Rotations in plans; no visual board|
|4|Agronomy: scouting & observations|✅|Field observations & notes|
|5|Pest & disease / decision support|⚠️|Label-rate validation; Semios trap data|
|6|Spray & crop-protection records (REI/PHI)|✅|REI data auto-included|
|7|Input & application records|✅|All spray/fertilizer tracked|
|8|Irrigation management|⚠️|Irrigation activities & water cost|
|9|Weather / NDVI / forecast|⚠️|Davis/Semios weather; Satamap imagery|
|10|Tasks, work orders & labor|✅|Work orders, scheduling|
|11|Harvest, yield & quality|✅|Harvest by field/season|
|12|Inventory (batches, lots, expiry)|⚠️|Via Shed by FarmReady add-on|
|13|Equipment / maintenance|⚠️|Via Bolt by FarmReady integration|
|14|Livestock & grazing|❌|None|
|15|Traceability & food safety|⚠️|Audit-ready; organic (OMRI)|
|16|Financials|⚠️|Budgets, gross margin; no ledger|
|17|Reporting & dashboards|✅|Instant reports, exports|
|18|Multi-farm / multi-site|✅|Multi-region users|
|19|POS / commerce|❌|None|
|20|ERP integration|⚠️|Accounting links only (Figured, Pinion)|
|21|Mobile & offline|✅|iOS/Android; full offline sync|
|22|Multi-user roles / security|✅|Grant/revoke shared access|
|23|Open source & license|❌|Proprietary SaaS|
|24|Interoperability standards|✅|REST API (JSON:API)|
Standouts: collaborative grower–agronomist planning; recommendation→spray record; label-rate validation; offline apps; audit-ready DB.

**Granular Insights** (Corteva; proprietary) — *Granular Business→Traction; Agronomy discontinued 2022. No ERP.*
| # | Capability | Cov | Note |
|---|---|---|---|
|1|Field/land mapping & boundaries|✅|Field maps & boundaries|
|2|Crop cycles & season planning|✅|Seed/crop-protection plans|
|3|Crop rotation & planning board|❌|Not on current page|
|4|Agronomy: scouting & observations|✅|Notes, photos, threat observations|
|5|Pest & disease / decision support|⚠️|Threat observations only|
|6|Spray records (REI/PHI)|?|Records unclear|
|7|Input & application records|⚠️|Inputs "partial"; plans not records|
|8|Irrigation management|⚠️|Feeds seeding decisions only|
|9|Weather / NDVI / forecast|✅|Satellite imagery; weather data|
|10|Tasks, work orders & labor|❌|Now in Traction Ag|
|11|Harvest, yield & quality|✅|Yield estimates & map layers|
|12|Inventory|❌|Moved to Traction|
|13|Equipment / machinery|✅|JD, Case IH, Ag Leader uploads|
|14|Livestock & grazing|❌|None|
|15|Traceability & food safety|❌|None|
|16|Financials|❌|Accounting sold to Traction (2022)|
|17|Reporting & dashboards|✅|Printable end-of-season reports|
|18|Multi-farm / multi-site|?|Not published|
|19|POS / commerce|❌|None|
|20|ERP integration|❌|Machine-data connections only|
|21|Mobile & offline|?|No app named|
|22|Multi-user roles / security|✅|Team + Corteva advisor sharing|
|23|Open source & license|❌|Proprietary (Corteva)|
|24|Interoperability standards|⚠️|OEM connectors; no public API|
Standouts: variable-rate seeding prescriptions; decision zones; satellite + map-layer analysis; yield-potential; printable reports.

**Traction Ag** (proprietary; incl. acquired Granular Business + Conservis) — *IS the accounting system, no ERP connector.*
| # | Capability | Cov | Note |
|---|---|---|---|
|1|Field/land mapping & boundaries|✅|Boundaries/acreage imported from JD|
|2|Crop cycles & season planning|✅|Crop-year records; 100+ crops|
|3|Crop rotation & planning board|❌|Not described|
|4|Agronomy: scouting & observations|❌|"Scout your costs" figurative|
|5|Pest & disease / decision support|❌|None|
|6|Spray records (REI/PHI)|⚠️|Via JD/FieldView; no REI/PHI|
|7|Input & application records|✅|As-applied syncs; input inventory|
|8|Irrigation management|❌|None|
|9|Weather / NDVI / forecast|⚠️|FieldView import; no weather module|
|10|Tasks, work orders & labor|✅|Work orders; Paylocity payroll|
|11|Harvest, yield & quality|✅|Harvest, grain sales, cost/bu|
|12|Inventory|✅|Input, grain, prepays|
|13|Equipment / maintenance|⚠️|Repair costs; no PM|
|14|Livestock & grazing|⚠️|Livestock profit centers only|
|15|Traceability & food safety|⚠️|FSA/acreage/tax; no FSMA|
|16|Financials|✅|Cash/accrual GL, Schedule F, 1099s|
|17|Reporting & dashboards|✅|Field profitability dashboard|
|18|Multi-farm / multi-entity|✅|Multi-entity core selling point|
|19|POS / commerce|❌|None|
|20|ERP integration|⚠️|Plaid/payroll/coop billing; no ERP|
|21|Mobile & offline|⚠️|Mobile apps; offline unstated|
|22|Multi-user roles / security|✅|Accountant/CPA access|
|23|Open source & license|❌|Proprietary|
|24|Interoperability standards|⚠️|Named partner integrations|
Standouts: cost per acre/bushel; multi-entity farm accounting; Schedule F + 1099 e-filing; JD auto-import→landlord invoicing; grain contract/settlement matching.

**FarmERP** (proprietary) — *IS an agri-ERP; integrates SAP, Oracle, Dynamics.*
| # | Capability | Cov | Note |
|---|---|---|---|
|1|Field/land mapping & boundaries|✅|Maps; geo-tagging, tree encoding|
|2|Crop cycles & season planning|✅|Crop schedules, job cards|
|3|Crop rotation & planning board|?|Rotation board unstated|
|4|Agronomy: scouting & observations|✅|Field observations, protocols|
|5|Pest & disease / decision support|⚠️|FarmGyan AI/ML analytics|
|6|Spray records (REI/PHI)|⚠️|Captured; REI/PHI unstated|
|7|Input & application records|✅|Machinery & input allocation|
|8|Irrigation management|✅|Monitoring; soil/water testing|
|9|Weather / NDVI / forecast|✅|AgIntel satellite; weather|
|10|Tasks, work orders & labor|✅|Job cards, HR, payroll, attendance|
|11|Harvest, yield & quality|✅|Tree-wise harvest; QC; forecasts|
|12|Inventory|✅|Multi-location, FIFO/weighted, GRN|
|13|Equipment / machinery|✅|Machinery allocation; QR assets|
|14|Livestock & grazing|❌|No livestock module|
|15|Traceability & food safety|✅|Lot-level, F-QR, GLOBALG.A.P.|
|16|Financials|✅|Accounts, plot-wise P&L, COGS|
|17|Reporting & dashboards|✅|150+ MIS reports, AI analytics|
|18|Multi-farm / multi-site|✅|Multi-location; 35+ countries|
|19|POS / commerce|✅|POS: billing, cash, returns|
|20|ERP integration|✅|Own ERP engine; SAP, Oracle, Dynamics|
|21|Mobile & offline|✅|Native app; offline capture|
|22|Multi-user roles / security|✅|SSO, HR roles, ISO 27001|
|23|Open source & license|❌|Proprietary (Shivrai)|
|24|Interoperability standards|⚠️|APIs/IoT claimed; no GS1/FIWARE|
Standouts: full ERP breadth (purchase→sales→accounts→POS); lot traceability + recall + F-QR; GLOBALG.A.P.; offline mobile; AI/ML + IoT.

**Farmbrite** (proprietary) — *no ERP; QuickBooks/Xero via Zapier; open REST API.*
| # | Capability | Cov | Note |
|---|---|---|---|
|1|Field/land mapping & boundaries|✅|Custom mapping, boundaries, assets|
|2|Crop cycles & season planning|✅|Season planning & schedules|
|3|Crop rotation & planning board|?|Rotation unstated|
|4|Agronomy: scouting & observations|✅|Geotracking & scouting|
|5|Pest & disease / decision support|⚠️|Treatment templates|
|6|Spray records (REI/PHI)|⚠️|Treatment logs; no REI/PHI|
|7|Input & application records|✅|Amendment/fertilizer logs|
|8|Irrigation management|⚠️|Irrigation lines map visual-only|
|9|Weather / NDVI / forecast|✅|Forecasts, gauges, satellite|
|10|Tasks, work orders & labor|✅|Tasks, schedules, time tracking|
|11|Harvest, yield & quality|✅|Yield estimates & reporting|
|12|Inventory|✅|Lot tracking, warehouses|
|13|Equipment / maintenance|✅|Service & usage records|
|14|Livestock & grazing|✅|Herds, health, breeding, grazing|
|15|Traceability & food safety|✅|FSMA; GAP/organic|
|16|Financials|✅|Accounting, budgets, bank feed|
|17|Reporting & dashboards|✅|Pre-built + custom reports|
|18|Multi-farm / multi-site|✅|Multifarm solution|
|19|POS / commerce|✅|POS, online store, invoicing|
|20|ERP integration|⚠️|QuickBooks/Xero via Zapier|
|21|Mobile & offline|✅|iOS/Android; offline|
|22|Multi-user roles / security|✅|Permissions, audit trail|
|23|Open source & license|❌|Proprietary (open API)|
|24|Interoperability standards|✅|REST API + webhooks + Zapier|
Standouts: livestock+crops+accounting+commerce in one; FSMA/GAP/organic traceability; POS & e-commerce; offline apps; lot tracking + recall.

**Conservis** (proprietary; now part of Traction "Advanced Farm Management") — *no ERP connector.*
| # | Capability | Cov | Note |
|---|---|---|---|
|1|Field/land mapping & boundaries|⚠️|Field maps; agronomy "partial"|
|2|Crop cycles & season planning|✅|Planning by field/crop/input/scenario|
|3|Crop rotation & planning board|❌|Not described|
|4|Agronomy: scouting & observations|?|Not described|
|5|Pest & disease / decision support|❌|None|
|6|Spray records (REI/PHI)|?|REI/PHI unstated|
|7|Input & application records|✅|Input management|
|8|Irrigation management|❌|None|
|9|Weather / NDVI / forecast|?|Unverified|
|10|Tasks, work orders & labor|✅|Work orders to mobile|
|11|Harvest, yield & quality|✅|Harvest; FSA/acreage/yield reports|
|12|Inventory|✅|Grain positions/deliveries|
|13|Equipment / machinery|✅|JD, FieldView, Trimble, AGCO|
|14|Livestock & grazing|?|"crops and livestock" (2021)|
|15|Traceability & food safety|⚠️|Audit/regulatory; no FSMA|
|16|Financials|⚠️|Budgets & settlements; GL in Traction|
|17|Reporting & dashboards|✅|Plans-vs-actuals; forecasting|
|18|Multi-farm / multi-entity|✅|Large multi-entity farms|
|19|POS / commerce|❌|None|
|20|ERP integration|⚠️|Enterprise API tier (secondary)|
|21|Mobile & offline|⚠️|Work orders to mobile|
|22|Multi-user roles / security|⚠️|Multi-team; roles not published|
|23|Open source & license|❌|Proprietary (Traction)|
|24|Interoperability standards|⚠️|Enterprise API; no standards|
Standouts: grain contract/settlement matching; scenario crop planning; work-order dispatch; plans-vs-actuals; FSA reporting.

> **Honesty notes (A):** conservis.com was unreachable (rows via Traction + secondary). No vendor here advertises NGSI-LD/FIWARE/JSON-LD/GS1; only Farmbrite (REST+webhooks) and Agworld (JSON:API) publish documented APIs. REI/PHI explicitly documented only by Agworld.

### 4B. OpenAgri (EU Horizon) + open-source

**OpenAgri (EU Horizon project)** — *7 microservices; NO ERP/finance. Services Apache-2.0; OCSM EUPL-1.2.* (website says "EUPL" but repo LICENSE files = Apache-2.0)
| # | Capability | Cov | Note |
|---|---|---|---|
|1|Field/land mapping & boundaries|✅|FarmParcels w/ geometry, AgStack registry|
|2|Crop cycles & season planning|✅|Planting/end-cultivation, season activities|
|3|Crop rotation & planning board|❌|No rotation board|
|4|Agronomy: scouting & observations|✅|Observations, growth-stage, stress, disease|
|5|Pest & disease / decision support|✅|Fuzzy risk engine, GDD, risk forecasts|
|6|Spray & crop-protection records (REI/PHI)|⚠️|Crop-protection ops; REI/PHI not stated|
|7|Input & application records|✅|Fertilisation ops; 57k-product catalogues|
|8|Irrigation management|✅|ETo (Penman-Monteith), soil-moisture engine|
|9|Weather / NDVI / forecast|✅|Forecasts, history, THI; NDVI absent|
|10|Tasks, work orders & labor|⚠️|Activities w/ responsible agent|
|11|Harvest, yield & quality|⚠️|CropHarvestActivities; yield/quality unclear|
|12|Inventory|⚠️|Input catalogues; no stock ledger|
|13|Equipment / machinery|⚠️|Machine assets by type; no maintenance|
|14|Livestock & grazing|⚠️|FarmAnimals; no grazing|
|15|Traceability & food safety|⚠️|GlobalGAP/organic/PDO reports; in dev|
|16|Financials|❌|**No financial/accounting modules**|
|17|Reporting & dashboards|✅|PDF field notebook, 6 report types|
|18|Multi-farm / multi-site|✅|Farms/parcels; tenant RBAC|
|19|POS / commerce|❌|Nothing commercial|
|20|ERP integration|❌|**No ERP connector; REST only**|
|21|Mobile & offline / edge|✅|PWA; edge deploy; offline caches|
|22|Multi-user roles / security|✅|SSO, JWT, tenant RBAC|
|23|Open source & license|✅|Services Apache-2.0; OCSM EUPL-1.2|
|24|Interoperability standards|✅|JSON-LD/OCSM, SOSA/SSN, INSPIRE, SAREF|
Standouts: **OCSM semantic model (JSON-LD)** enforced across services; **Pest & Disease fuzzy-risk engine** (Mamdani, GDD phenology, 0–100 daily risk); **Irrigation toolkit** (FAO Penman-Monteith ETo + soil-moisture); **GateKeeper** (tenant RBAC, JWT SSO, edge/cloud); **Weather** (5-day forecast, spray-window & UAV-flight, THI heat-stress).
> **OSS catalogue + DST** also exist: a curated open-source ADS catalogue (horizon-openagri.eu/open-source-catalogue) and a Decision Support Tool to compare ADSs.

**OpenAgri (openagri.ai, Coua Ltd)** — *DIFFERENT product: proprietary SaaS, NOT open source.*
| # | Capability | Cov | Note |
|---|---|---|---|
|1|Field/land mapping|✅|Official parcel-boundary import (UK/FR/PL/RO/DK/NL)|
|2|Crop cycles|✅|Seasons, farm years, work planning|
|3|Rotation board|⚠️|Rotation feeds suitability; no board|
|4|Scouting|✅|Geo-pinned observations, soil tests|
|5|Pest & disease|⚠️|Spray targets; no risk models|
|6|Spray/REI/PHI|⚠️|Full register; no REI/PHI|
|7|Input records|✅|Sprays from stock lots; nitrogen|
|8|Irrigation|❌|None|
|9|Weather/NDVI|⚠️|Climate/soil; no forecast/NDVI|
|10|Tasks/labor|✅|Calendar, work lists|
|11|Harvest/yield|⚠️|Yields per field|
|12|Inventory|✅|Lots, expiry, reservations|
|13|Equipment|✅|Hours, service, fuel/parts|
|14|Livestock|✅|Cattle–poultry, health, breeding|
|15|Traceability|⚠️|UK Art 67, EU 2023/564, NVZ|
|16|Financials|⚠️|Income/expenses; no accounting|
|17|Reporting|⚠️|CSV/Excel registers|
|18|Multi-farm|✅|Farms per org, switching|
|19|POS|❌|Purchase/sales only|
|20|ERP integration|❌|No bank/accounting link|
|21|Mobile/offline|✅|iOS/Android; offline sync|
|22|Roles/security|✅|Owner/admin/editor/viewer|
|23|Open source|❌|Proprietary (Coua Ltd)|
|24|Standards|⚠️|CSV, GeoJSON/Shapefile/KML|
Standouts: official national parcel-boundary import; **"forensic archive"** (locked >30 days, corrections w/ reason, prior versions preserved); compliance registers (phyto/NVZ/medicine book w/ withdrawals); farm assistant answering from own records.

**Ekylibre** — *open-source FMIS/ERP (AGPL-3.0). IS a French accounting ERP.*
| # | Capability | Cov | Note |
|---|---|---|---|
|1|Field/land mapping|✅|Zones; TelePAC/RPG import|
|2|Crop cycles|✅|Productions per campaign, interventions|
|3|Rotation board|⚠️|Assolement + itinéraires culturaux|
|4|Scouting|⚠️|Interventions/analyses|
|5|Pest & disease|⚠️|Phyto register/AMM; no risk models|
|6|Spray/REI/PHI|✅|Registre phytosanitaire; AMM numbers|
|7|Input records|✅|Intrants, engrais, phyto per intervention|
|8|Irrigation|⚠️|Irrigation interventions only|
|9|Weather/NDVI|⚠️|Plugins: Sencrop/Weenat, NDVI|
|10|Tasks/labor|✅|Interventions, équipiers, HR contracts|
|11|Harvest/yield|✅|Harvest interventions, récolte outputs|
|12|Inventory|✅|Stocks, packaging, traceability lots|
|13|Equipment|✅|Equipment + usage-cost catalogue|
|14|Livestock|⚠️|Animal data; grazing unclear|
|15|Traceability|⚠️|Cahier de traçabilité, phyto register, HVE|
|16|Financials|✅|**French PCG accounting, VAT, budgets**|
|17|Reporting|✅|Dashboards, regulatory prints|
|18|Multi-farm|⚠️|One tenant per farm|
|19|POS|⚠️|Sales/invoicing; Pasteque POS plugin|
|20|ERP integration|✅|**IS an ERP**; Isapaye/bank feeds|
|21|Mobile/offline|⚠️|Zero mobile app|
|22|Roles/security|✅|Roles; PostGIS per-tenant|
|23|Open source|✅|**AGPL-3.0 core**|
|24|Standards|⚠️|REST, CSV, Agro-EDI Daplos, TelePAC XML|
Standouts: complete French-regulatory accounting inside FMIS; agronomic depth (campaigns, itinéraires culturaux, intervention models, cost/margins); regulatory outputs (registre des interventions, phyto, TelePAC); 300+ model PostGIS core; plugin ecosystem (weather/NDVI/POS/HVE).

### 4C. Commercial leaders (B) — AgriWebb · Croptracker · Climate FieldView · FarmManager · xFarm · Verdnt · Autarla · Bushel

**AgriWebb** (proprietary; livestock-first) — *Xero/QuickBooks/Figured financial sync only.*
Standouts: grazing map insights (pasture availability, days remaining); individual EID/mob tracking; treatment records w/ withholding; cost of production & gross margin; live water monitoring.

**Croptracker** (proprietary; specialty crops) — *no ERP; custom API + payroll export.*
Standouts: **computer vision** (Harvest Quality Vision, Crop Load Vision); FSMA 204/GAP/GlobalGAP traceability; spray records w/ REI/PHI alerts + tank-mix calculator; piece-rate labor + punch clock; bin-level yields.

**Climate FieldView** (proprietary; Bayer) — *no ERP; 60+ partner API ecosystem.*
Standouts: Drive 2.0 automated machine-data capture; field-health imagery + scouting GPS pins; seed prescriptions; yield analysis; large partner ecosystem.

**FarmManager** (proprietary; German) — *DATEV/SEPA/ZUGFeRD exports; no ERP sync.*
Standouts: full livestock suite w/ withdrawal-period calc; **crop rotation planning board** + DüV fertilization; spray book w/ product-registration checks; DATEV/SEPA/ZUGFeRD farm accounting (EÜR); **ISOXML + REST API + MCP server**.

**xFarm** (proprietary; Italian) — *third-party Epicor connector.*
Standouts: automatic irrigation control; machinery telemetry 50+ brands; QDCA-compliant digital field book + EU CAP exports; disease/pest predictive models + 12k sensors; xFarm Agent via WhatsApp.

**Verdnt / Khetibuddy** (proprietary; India) — *SAP, Odoo, Zoho connectors + own Agri ERP.*
Standouts: farm-to-fork FSMA 204 KDE/CTE; contract-farming/outgrower ledgers w/ buy-back settlement; **SAP/Odoo/Zoho ERP connectors**; offline grower apps; sustainability/carbon ledger (VERRA).

**Autarla** (proprietary; Canada) — *imports QuickBooks/AgExpert/Sage/Xero; Plaid banking.*
Standouts: complete double-entry farm accounting + field profitability; herd mgmt w/ Bluetooth EID; CanadaGAP/CCIA-CLTS traceability; Canadian payroll (T4/CPP/EI); offline mobile w/ queued sync.

**Bushel Farm / FarmLogs** (proprietary; row-crop) — *JD Ops/FieldView sync; no ERP.*
Standouts: auto grain-contract entry from buyers; field P&L & breakeven; automated activity/yield logging; rainfall/GDD/NDVI; Bushel Wallet.

### 4D. Consolidated capability heatmap (who has what)

| Capability | SomaFood | OpenAgri | Ekylibre | FarmERP | Farmbrite | Agworld | Traction | xFarm | Verdnt | Autarla |
|---|---|---|---|---|---|---|---|---|---|---|
| Field/land mapping | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Crop cycles | ⚠️ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Rotation board | ❌ | ❌ | ⚠️ | ? | ? | ⚠️ | ❌ | ⚠️ | ? | ⚠️ |
| Scouting | ⚠️ | ✅ | ⚠️ | ✅ | ✅ | ✅ | ❌ | ⚠️ | ⚠️ | ⚠️ |
| **Pest & disease** | ❌ | ✅ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ❌ | ✅ | ✅ | ⚠️ |
| Spray/REI/PHI | ⚠️ | ⚠️ | ✅ | ⚠️ | ⚠️ | ✅ | ⚠️ | ✅ | ⚠️ | ✅ |
| Input records | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Irrigation** | ⚠️ | ✅ | ⚠️ | ✅ | ⚠️ | ⚠️ | ❌ | ✅ | ⚠️ | ? |
| **Weather/NDVI** | ❌ | ✅ | ⚠️ | ✅ | ✅ | ⚠️ | ⚠️ | ✅ | ✅ | ⚠️ |
| Tasks/labor | ⚠️ | ⚠️ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Harvest/yield | ✅ | ⚠️ | ✅ | ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ✅ |
| Inventory | ✅ | ⚠️ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ✅ | ✅ | ✅ |
| Equipment | ⚠️ | ⚠️ | ✅ | ✅ | ✅ | ⚠️ | ⚠️ | ✅ | ❌ | ✅ |
| Livestock | ⚠️ | ⚠️ | ⚠️ | ❌ | ✅ | ❌ | ⚠️ | ✅ | ❌ | ✅ |
| **Traceability** | ✅ | ⚠️ | ⚠️ | ✅ | ✅ | ⚠️ | ⚠️ | ⚠️ | ✅ | ✅ |
| **Financials** | ✅* | ❌ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ✅ | ✅ | ✅ |
| Reporting | ⚠️ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Multi-farm | ✅ | ✅ | ⚠️ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ? |
| **POS** | ✅ | ❌ | ⚠️ | ✅ | ✅ | ❌ | ❌ | ❌ | ⚠️ | ❌ |
| **ERP integration** | ✅** | ❌ | ✅ | ✅ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ✅ | ⚠️ |
| Mobile/offline | ⚠️ | ✅ | ❌ | ✅ | ✅ | ✅ | ⚠️ | ⚠️ | ✅ | ✅ |
| Roles/security | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ✅ |
| **Open source** | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Interop standards | ⚠️ | ✅ | ⚠️ | ⚠️ | ✅ | ✅ | ⚠️ | ⚠️ | ⚠️ | ⚠️ |

\* SomaFood financials **via Odoo ERP** (division of capacity). \** SomaFood ERP integration = **Odoo (real, via MCP bridge)** — the only one with a *deep* native ERP/SRI tie-in.

## 5. Key findings (what the data actually shows)

1. **Only 3 open-source platforms**: SomaFood (Apache-2.0), OpenAgri services (Apache-2.0), Ekylibre (AGPL-3.0). Everything else is proprietary SaaS. → *SomaFood is one of very few open-source farm-to-fork platforms.*
2. **OpenAgri = the only open source with agronomy science** (pest risk, ETo irrigation, weather, semantic model) — but **zero finance/POS/ERP**. **Ekylibre = open source with deep accounting** (French PCG) — but AGPL (license-contagious) and one-tenant-per-farm, no POS depth.
3. **No platform combines POS + deep ERP + SRI e-invoicing + traceability.** FarmERP and Traction come closest on finance but are proprietary and closed; neither does SRI-compliant POS nor GS1 trace-to-receipt. **This is SomaFood's white space.**
4. **ERP integration is universally thin** — most vendors link to Xero/QuickBooks via Zapier or CSV. Only Verdnt names SAP/Odoo connectors. SomaFood's **native Odoo bridge** is a genuine differentiator.
5. **Feature gaps to close** (across the leaders): crop-rotation board, pest & disease decision support, weather/NDVI, irrigation analytics, REI/PHI compliance, computer-vision QC, equipment maintenance, work orders — several map directly onto **OpenAgri services** (free to integrate).
6. **License lever:** OpenAgri services are **Apache-2.0** (same as SomaFood) — we can integrate with zero contamination. Ekylibre is AGPL — treat as reference/inspiration only, not code to copy.

## 6. Strategic conclusion — "the best open-source connected to an ERP"

SomaFood's defensible position is the **integration of three things no single platform has**:
- **SomaFood's own:** multi-tenant SaaS console · GS1/CTE/KDE traceability to the receipt · POS flow · Ecuadorian SRI e-invoicing drive · Odoo bridge · colour-coded typed-area map.
- **OpenAgri (Apache-2.0, integrate):** pest & disease risk, weather/NDVI, irrigation analytics (ETo), farm calendar, reporting (GlobalGAP/organic/PDO), OCSM semantic model + GateKeeper.
- **Odoo (ERP, already bridged):** finance, inventory, purchasing, payroll/IESS/liquidaciones, RUC/SRI — **the only farm platform with a real ERP+SRI spine.**

Result: *the best open-source farm-to-fork platform connected to an ERP* — OpenAgri's agronomy + SomaFood's POS/trace + Odoo's finance/SRI, unified by OCSM/GS1. This benchmark is the evidence base for the FR registrations (FR-SFT-111–132) and the build plan in `2026-12-07-farm-areas-map-crud-multi-tenant-plan.md`.
