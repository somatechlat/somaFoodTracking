# SFT-RFP-01 — SomaFoodTracking ISO Requirements & Competitive Benchmark

**Document type:** Request for Proposal (RFP) baseline / requirements instrument
**Status:** Draft for approval (plan mode — no implementation before sign-off)
**Date:** 2026-12-04
**Issued by:** somatech.dev — SomaFoodTracking program
**Purpose:** Define what "state-of-the-art seed-to-table tracking" means in measurable
terms, benchmark the real market (commercial and open source), and derive the
requirement set the platform MUST satisfy — so development is driven by evidence,
not assumptions.

**Code repositories (DEC-L32 — one repository per product):**
`https://github.com/somatechlat/somanetworkCore.git` (platform kernel) ·
`https://github.com/somatechlat/somaFoodTracking.git` (traceability core, this RFP) ·
`https://github.com/somatechlat/somaLogistics.git` (logistics module — dispatch, cold chain,
guía 06) · `https://github.com/somatechlat/SomaPos.git` (farm-gate POS — spec + RFP: `docs/24`).

---

## 1. Executive summary

SomaFoodTracking is a multi-tenant, multi-farm, multi-user food traceability
platform (farm-to-fork, with cannabis seed-to-sale overlays) built on the
CTE/KDE model. This RFP:

1. grounds the platform in the applicable **normative references** (FSMA 204,
   GS1, ISO, EU food law);
2. benchmarks **8 commercial and 6 open-source** systems actually on the market
   in 2026;
3. converts both into a **requirement baseline (REQ-xxx)** with acceptance
   criteria;
4. runs an honest **gap analysis** against the current SFT implementation.

The central finding: the market leaders (Trustwell/FoodLogiQ, Wholechain,
TE-FOOD) compete on three axes — **regulatory exactness** (FSMA 204 CTE/KDE
parity, 24-hour sortable-spreadsheet export), **interoperability** (GS1
GTIN/GLN/EPCIS 2.0, GDST), and **network reach** (supplier onboarding). No
open-source system covers all three. SFT's differentiators (AI everywhere,
one-codebase clients, Odoo bridge, dark/light branded portal) are not offered
by any competitor — but they only matter on top of the compliance core.

---

## 2. Scope

**In scope (seed → table):**
- Field/farm management (multi-farm, multi-user), crop lifecycle, inputs.
- CTE/KDE capture across the chain: planting, growing, harvest, cooling,
  packing, processing, shipping, receiving, transformation, retail sale.
- Consumer TrustQR journey (GS1 Digital Link resolvable), recall, compliance
  packs, sustainability/carbon, vendor trust & DPP.
- Cannabis seed-to-sale overlay (OpenTHC patterns) for cannabis-crop tenants.
- Odoo 18 bridge (SomaBridge) and SOMA AI (Agent Zero) as cross-cutting layers.

**Out of scope (this document):** pricing/commercial terms, implementation
schedule commitments (see `12_ROADMAP.md`), Odoo ERP internals.

---

## 3. Normative references

| Ref | Standard / regulation | Applies to |
|---|---|---|
| [FDA-FTR] | FSMA 204 Food Traceability Rule (21 CFR 1 Subpart S) — 7 CTEs, KDEs, Traceability Lot Code (TLC), traceability plan + farm map (§1.1315), 24-hour records & sortable spreadsheet (§1.1455). Compliance date: **2026-01-20 moved to 2028-07-20** (Congressional directive; FDA not to enforce before). | Core CTE/KDE model |
| [GS1] | GS1 General Specifications; **EPCIS 2.0 + CBV 2.0**; GS1 Digital Link; GTIN/GLN/SSCC; GS1 US FSMA 204 Readiness Checklist & Guideline | Identification, event exchange, QR |
| [ISO-22005] | ISO 22005:2007 — Traceability in the feed and food chain (principles, record system, lot identification) | Traceability QMS |
| [ISO-22000] | ISO 22000 / FSSC 22000 / GFSI-benchmarked (BRCGS, SQF) | Food safety integration |
| [ISO-27001] | ISO/IEC 27001 — information security | Security baseline (SEC-SFT-x) |
| [EU-178] | Reg. (EC) 178/2002 General Food Law — traceability one-step-back/one-step-forward | EU deployments |
| [EUDR] | EU Deforestation Regulation — geolocation of production plots | Origin/geo KDEs |
| [GDST] | Global Dialogue on Seafood Traceability (KDEs for seafood) | Seafood extension |
| [ISO-14064/67] | GHG quantification / product carbon footprint | Sustainability module |
| [ESPR-DPP] | Ecodesign for Sustainable Products — Digital Product Passport | DPP module |

**CTE baseline (FDA-FTR), which SFT's catalog MUST map to 1:1:**
harvesting · cooling · initial packing · first land-based receiving ·
shipping · receiving · transformation — each with its required KDEs and the
TLC linked to every event. (SFT's FoodTraze-derived producer/processor CTEs
extend this set; they never replace it — see REQ-1.)

---

## 4. Commercial benchmark (market as of Oct–Dec 2026)

| System | Type | Traceability depth | Standards | Notable | Weakness for us |
|---|---|---|---|---|---|
| **Trustwell (FoodLogiQ)** | SaaS network | Farm-to-fork CTEs, supplier compliance, recall | FSMA 204, GS1 | 27k+ managed suppliers (2025-12); TPG Rise majority stake (2026-01); AskReg AI assistant | US-centric, quote pricing, heavyweight for SMEs |
| **Wholechain** | SaaS network | Vessel/farm-to-shelf KDE/CTE records, CoC evidence | **GDST + GS1 EPCIS** | Thai Union global rollout (2026-03); iFoodDS interop (2026-08); 9.0/10 editorial | Seafood-centric, quote pricing |
| **TE-FOOD (TrustChain)** | Permissioned-chain SaaS | Farm-to-table on own ledger | GS1-compatible outputs | Millions of transactions; enterprise + Lite tiers | Closed ledger, vendor lock |
| **IBM Food Trust × iFoodDS Trace Exchange** | Permissioned network (Fabric) | Shared CTE records, FSMA 204 offer | FSMA 204, EPCIS | Enterprise governance | IBM product page redirects since 2025-01 — **ownership/hosting uncertainty is a market lesson** |
| **BanQu** | SaaS + blockchain | Supply-chain tracing, EUDR module | EUDR-aligned | Recycled-materials use cases | Less food-depth |
| **OriginTrail** | Decentralized knowledge graph | Asset knowledge graph, AI-agent pitched | — | AI-era positioning | Not food-specialized |
| **FoodReady** | SMB SaaS | FSMA 204 tools, HACCP | FSMA 204 | Entry-level pricing | Shallow chain depth |
| **ripe.io** | (was) blockchain food | quality/provenance | — | — | **Defunct (domain expired)** — cite as market risk evidence |

Pricing signals: IBM 2018 list $3.8k–$17.7k/mo by revenue tier; everyone else
quote-based. Implementation + partner onboarding dominate cost.

## 5. Open-source benchmark

| Project | Stack | What it provides | License | Gap vs SFT |
|---|---|---|---|---|
| **FoodTraze** (hyperledger-foodtraze) | Fabric + Angular/Node | CTE/KDE-style chain demo, explorer | OSS (upstream) | SFT reuses it (ADR-002); no multi-tenant SaaS, no compliance packs |
| **fabric-trace** (TrueTechLabs) | Fabric 2.5 + Vue | Generic trace template, perf tools, explorer | **Apache-2.0** | Generic (not food-domain); Chinese docs |
| **Open Food Trust** (mesur.io) | Spec-first APIs, hash anchoring | Certificates/trace API design philosophy | Apache-2.0 | Stale; API-first design worth citing (REQ-23) |
| **INATrace** (agstack) | Meta-repo: BE/FE/mobile/chain | Agri track-and-trace | OSS | Very early (2026-02) |
| **OpenTHC** | PHP/JS POS+ERP | **Cannabis seed-to-sale** business flows | OSS-ish (hosted commercial) | SFT's cannabis overlay maps to it; no food model |
| orgberrychain / SeedTracking / EventChain | academic | Fabric/Ethereum demos | MIT etc. | Reference only |

**Conclusion:** no OSS product delivers FSMA-204-exact records + GS1
interoperability + multi-tenant UX. SFT's reuse strategy (FoodTraze network +
own Django core) remains the right build-vs-buy answer; Apache-2.0 everywhere
keeps the OSS ecosystem honest.

---

## 6. Requirement baseline (MUST/SHOULD)

Acceptance criterion for every REQ: demonstrable in the running system with
evidence (test, export artifact, or screenshot) and traceable to the reference.

### A. Regulatory exactness
| ID | Requirement | Ref | Priority |
|---|---|---|---|
| REQ-1 | SFT CTE catalog maps 1:1 to the 7 FDA-FTR CTEs (harvesting, cooling, initial packing, first land-based receiving, shipping, receiving, transformation); FoodTraze events are extensions, documented as a mapping table | FDA-FTR | MUST |
| REQ-2 | Traceability Lot Code (TLC) assigned at initial packing/transformation/first-land-receiving; linked to every event of the lot | FDA-FTR | MUST |
| REQ-3 | **Traceability Plan** module per organization: procedures, FTL identification, TLC assignment method, POC, farm map (fields + geo coordinates) — §1.1315 | FDA-FTR | MUST |
| REQ-4 | Records retrievable and exportable as the **FDA sortable spreadsheet** (one tab per CTE) within 24h of request | FDA-FTR §1.1455 | MUST |
| REQ-5 | Records retained ≥2 years; true copies; legible; tamper-evident (hash chain) | FDA-FTR | MUST (done) |

### B. Identification & interoperability
| ID | Requirement | Ref | Priority |
|---|---|---|---|
| REQ-6 | GS1 identification: GTIN (product), GLN (location), SSCC (logistics unit) stored and displayed | GS1 | MUST |
| REQ-7 | **EPCIS 2.0 + CBV** export/import for CTE events (JSON-LD), mapping documented per CTE | GS1 | MUST |
| REQ-8 | Consumer QR resolves **GS1 Digital Link** syntax (not just /t/<ref>) | GS1 | SHOULD |
| REQ-9 | Trading-partner exchange: CTE/KDE packages (API + spreadsheet) both directions | FDA-FTR | MUST |
| REQ-10 | Seafood extension (GDST KDEs) selectable per product | GDST | SHOULD |
| REQ-11 | EUDR geolocation KDEs (plot lat/long) on origin events | EUDR | SHOULD |

### C. Domain coverage (seed → table)
| ID | Requirement | Priority |
|---|---|---|
| REQ-12 | Farm console: multi-farm, multi-user (roles), crop lifecycle, inputs — fertilize/irrigate/spray/harvest as real CTEs | MUST (done) |
| REQ-13 | **Cooling CTE** with temperature/time KDEs (cold chain) — done (2026-12-08: `cooling` + cold-chain KDEs) | MUST (done) |
| REQ-14 | Transformation genealogy with quantity conservation (processing/repack/split/merge) verified | MUST |
| REQ-15 | Retail sale & consumer-facing journey (TrustQR) incl. AI product story | MUST (done) |
| REQ-16 | Recall: scope by lot genealogy both directions, credit-note proposal via Odoo bridge | MUST (done) |
| REQ-17 | Cannabis overlay (OpenTHC patterns: plants/packages/rooms/manifests) strictly tenant-scoped | MUST |
| REQ-18 | Compliance packs (ISO 22005, FSSC 22000, audit exports) generated from live data | SHOULD |
| REQ-19 | Sustainability: carbon footprint per lot (ISO 14067 method), water use | SHOULD |
| REQ-20 | Vendor trust & DPP (ESPR-ready product passport per lot) | SHOULD |

### D. Platform quality (multi-everything)
| ID | Requirement | Priority |
|---|---|---|
| REQ-21 | Multi-tenant (1 DB = 1 tenant), multi-farm, multi-user roles, cross-tenant isolation — enforced and tested | MUST (done) |
| REQ-22 | One-codebase clients (TypeScript: `soma-ts/` PWA now; iOS/Android/desktop exports later from the same base), branding-as-data, **dark + light** everywhere | MUST (done) |
| REQ-23 | OpenAPI-first API (spec-first, à la Open Food Trust), RFC 9457 errors, idempotency, correlation IDs | MUST (done) |
| REQ-24 | SOMA AI across the platform via the real Agent Zero agent; honest failure (no fabrication); audited | MUST (done) |
| REQ-25 | Field-grade capture: offline queue with idempotent replay in the TypeScript client (`soma-ts/packages/sync`, IndexedDB outbox) | MUST |
| REQ-26 | Perf target: 24h-rule implies trace query < 60s p95 for 1M events; ingest ≥ 100 events/s sustained | MUST |
| REQ-27 | Security: SEC-SFT-01..10, per-tenant secrets, audit trail; ISO 27001-aligned controls | MUST |
| REQ-28 | Availability: 99.5% monthly; RPO ≤ 5 min, RTO ≤ 4 h | SHOULD |

---

## 7. Gap analysis — current SFT vs baseline

| Area | State | Gap to close |
|---|---|---|
| REQ-5, 12, 14, 15, 16, 21, 22, 23, 24 | ✅ Implemented, tested (59 green) | — |
| REQ-1 mapping table | ✅ Done — `06_DATA_MODEL_CTE_KDE.md` §11 (FTR↔SFT mapping, gaps explicit) | — |
| REQ-2 TLC | ✅ Done — `06_DATA_MODEL_CTE_KDE.md` §12 (N1–N5 rules; stage-minting is policy) | — |
| REQ-3 | ✅ Done — `apps.compliance.TraceabilityPlan` + farm map (Facility geo) console at `/compliance/plan/<org>` | — |
| REQ-4 | ✅ Done — FDA sortable-spreadsheet exporter (official FDA template columns, `apps/compliance/fda_template.py`), console download + `GET /api/v1/compliance/fda-spreadsheet` | — |
| REQ-6/7/8 | ✅ Done — `apps.gs1` (GTIN/GLN/SSCC identifiers, EPCIS 2.0 + CBV export, Digital Link resolver `/id/<dl>`); tests `test_gs1_identifiers` / `test_gs1_epcis` / `test_gs1_digital_link` | — |
| REQ-13 | ✅ Done — `cooling` CTE + `cooling_date`/`cooling_location`/`temperature_c`/`duration_hours` cold-chain KDEs (`apps/traceability/domain/catalog.py`; bindings in tests/test_crop_packs.py) | — |
| REQ-9 | Partial (bridge ingest) | Trading-partner package import/export |
| REQ-25 | Partial (sync queue exists) | Verify offline replay in tests |
| REQ-26 | Unknown | **Load test + event index tuning** |
| REQ-17 | Overlay documented | Verify cannabis flows end-to-end |

**Top-5 build list (the "state of the art" gap):**
1. FTR compliance core: REQ-1/2/3/4 (mapping, TLC rules, traceability plan + farm map, FDA export)
2. GS1 layer: REQ-6/7/8 (GTIN/GLN/SSCC, EPCIS 2.0, Digital Link) — ✅ delivered
3. Cooling/cold-chain CTE (REQ-13) — ✅ delivered (2026-12-08)
4. Performance proof (REQ-26)
5. Trading-partner exchange (REQ-9)

---

## 8. Evaluation & acceptance method

Each REQ closes only with: (a) automated test where possible; (b) artifact
evidence otherwise (e.g., a generated FDA spreadsheet per CTE); (c) doc update
in `08_COMPLIANCE_MATRIX.md` row. The RFP is the traceability matrix source.

## 9. Risks (from the benchmark itself)

- **Vendor instability** (IBM Food Trust redirection, ripe.io expiry) → our
  Apache-2.0 + exportable-data posture is a selling point; never trap data.
- **FSMA enforcement date drift** (2028-07-20) → build compliance now, ship as
  differentiator before competitors' renewals.
- **Standards churn** (EPCIS 2.0, DPP) → isolate mappings behind adapters.

## 10. Decision requested

Approve this baseline → I execute the **Top-5 build list** in order
(P2 phase), each with tests + artifacts, then commit/push and re-benchmark the
platform against §6 as "done". Alternatives: reorder, or descope SHOULD items.

## 11. Recurring competitive benchmark cadence

The owner requirement (2026-12-06): *"we need to do this every so often to make sure we are creating
the best farm management platform."* Benchmarking is therefore a **recurring control**, not a
one-time RFP step. It is added to the management-review cycle (SFT-00) and the ISO evidence pack.

| Item | Cadence | Method | Output |
|---|---|---|---|
| Market scan (competitors §6 + new entrants) | **Quarterly** | Re-scan the commercial + open-source set; note funding, features, FSMA/GS1 posture | Updated §6 table + changelog |
| Feature-parity gap (vs seed-to-table / farm-mgmt leaders) | **Quarterly** | Compare SFT C1–C8 capability set to leaders (Farmforce, Cropin, SourceTrace, Trustwell, TE-FOOD, Wholechain) | Gap rows → Top-5 build list refresh |
| Standards drift (FSMA 204, GS1 EPCIS 2.0, EU DPP/ESPR) | **Semi-annual** | Check regulation + standard versions | Update REQ rows + `08_COMPLIANCE_MATRIX` |
| Open-source reuse review (SFT-05) | **Semi-annual** | Re-evaluate FoodTraze, OpenTHC-class, GS1 libs for reuse vs build | ADR updates |
| Benchmark report | **Per phase gate (P2–P6)** | Score SFT vs baseline §7; record evidence | `docs/reviews/` benchmark report + this doc changelog |

Each run updates §6/§7 and appends a dated row to the changelog below. The benchmark is the
traceability-matrix source for "state of the art," so the platform is always measured against the
real market — not assumptions.

## 12. Change Log

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-04 | Initial RFP baseline + market benchmark + gap analysis. |
| 0.2 | 2026-12-06 | Added §11 recurring competitive-benchmark cadence (quarterly market/parity scan, semi-annual standards/reuse review, per-gate report) per owner "benchmark every so often." |
