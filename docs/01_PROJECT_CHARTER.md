# SFT-01 — Project Charter

**Document ID:** SFT-01 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Draft for approval · **Owner:** Somatech.dev (Platform Owner)
**Next review:** 2027-06-04 · **Related:** SFT-00, SFT-02, SFT-05, SFT-12

---

## 1. Problem Statement

Food & agri businesses in Ecuador (and globally) run **disconnected systems**: an ERP for
commercial and fiscal truth (here: Odoo 18 + `l10n_ec*`, SRI e-invoicing), spreadsheets or paper
for field and processing records, and nothing that answers the questions regulators, buyers and
consumers now ask:

- *Where did this lot come from and what happened to it?* (ISO 22005 traceability, FSMA 204)
- *Which customers received the affected batch?* (recall, minutes not days)
- *Is this product compliant with GlobalG.A.P. / HACCP / ISO 22000 / EUDR claims?*
- *What is the environmental footprint of this product?* (ESG, carbon, DPP)

Existing answers (FoodTraze SaaS, METRC-class track & trace, OpenTHC's cannabis stack) are either
closed, vertical-locked, or not integrated with the customer's ERP — so data is entered twice and
never reconciles.

## 2. Vision

**One traceability layer that connects the software a business already uses.** SomaFoodTracking
ingests business truth from the existing Odoo ERP through SOMATECH-ODOO-BRIDGE, adds the
farm/process/logistics events the ERP does not carry (CTE/KDE model), records them immutably, and
exposes them as: consumer QR stories (TrustQR-class), recall tools, compliance evidence packs, and
open APIs — **without replacing or duplicating the ERP**.

## 3. Strategy (operator directive, 2026-12-04)

1. **Reuse first.** If a complete open-source component exists (FoodTraze network & explorer,
   Odoo modules), connect/adapt it. Build only the glue. (SFT-05)
2. **One integration channel.** Everything SomaFoodTracking does with Odoo goes through
   SOMATECH-ODOO-BRIDGE. Never XML-RPC/SQL from feature code. (ADR-SFT-003)
3. **Standards-shaped.** Data models and APIs follow GS1/CTE-KDE vocabulary so external systems
   and future markets (FSMA 204, EUDR, DPP) are reachable. (SFT-06, SFT-07)
4. **Modern stack, borrowed features.** OpenTHC's feature set (common API, Directory, SSO,
   VDB/PDB, normalization gateway, payload inspector, P2P/Pub) is **implemented here in Django
   with best-practice design patterns** — OpenTHC's legacy technology is not adopted.
   (ADR-SFT-004, SFT-03)
5. **Documentation-first.** This repository is documentation-only until P1 approval.

## 4. Scope

### 4.1 In scope (v1 capability set, operator-confirmed 2026-12-04)

| # | Capability | Summary | Primary doc |
|---|---|---|---|
| C1 | **CTE/KDE traceability core** | Farm → processor → logistics → retail events with Key Data Elements; lot genealogy | SFT-02 §5.1, SFT-06 |
| C2 | **TrustQR consumer portal** | QR on packaging → origin, journey, certifications, sustainability | SFT-02 §5.2 |
| C3 | **Recall management** | Lot → affected invoices/partners → credit notes, in minutes | SFT-02 §5.3 |
| C4 | **Compliance packs** | ISO 22000, HACCP, GlobalG.A.P., FSMA 204, EUDR + Ecuador ARCSA/AGROCALIDAD mapping | SFT-02 §5.4, SFT-08 |
| C5 | **Sustainability & carbon** | Carbon footprint per lot/product, ESG reporting, geo-digital farm mapping | SFT-02 §5.5 |
| C6 | **Vendor trust network + DPP** | Supplier credentials/certifications; Digital Product Passport export | SFT-02 §5.6 |
| C7 | **OpenTHC-class interoperability layer (cannabis crop-type overlay only)** | Common API, Directory, SSO, VDB/PDB, normalization gateway (BONG), payload inspector (PIPE), P2P/Pub — implemented in Django; non-cannabis categories follow the FoodTraze software model | SFT-02 §5.8, SFT-03 |

### 4.2 Out of scope (v1)

- Replacing or re-implementing any Odoo business flow (invoicing, stock valuation, payroll, SRI).
- Field hardware/IoT firmware (we integrate device *data*, not devices) — IoT ingestion is P4+.
- Certification-body issuing systems (we *store/verify* certificates; we do not accredit).
- Consumer payments, marketplace, logistics execution.
- Legal advice for EUDR/FSMA 204/ARCSA obligations — all such rows are `[VERIFY]` (SFT-08).

## 5. Stakeholders

| Stakeholder | Interest | Interface |
|---|---|---|
| Farm / producer staff | Record planting, inputs, harvest cheaply (mobile, offline-tolerant) | CTE capture app/API (P3) |
| Processor / packer | Batch transformation records, quality checks | Odoo MRP/quality + CTE events |
| Distributor / exporter | Dispatch, transit, custody, customs KDEs | CTE events + Odoo stock |
| Retailer / brand | QR, recall, compliance packs | TrustQR portal, dashboards |
| Consumers | Product story, origin, certifications | TrustQR (public) |
| Regulators / auditors | Audit-ready evidence (ARCSA/AGROCALIDAD, FSMA 204 class) | Evidence API, exports |
| ERP operators (existing) | Zero disruption to invoicing/stock | Odoo unchanged |
| External agents/auditors | Design review (e.g. Odoo localization audit) | This doc set (read) |

## 6. Constraints & Ground Rules

- **C-1** ERP is Odoo 18 (`odoo_saas_ecuador`), single-DB-per-tenant; SomaFoodTracking must be
  multi-tenant aware from day one (ISO-EC-09 TEN-01 pattern).
- **C-2** No writes to `odoo_saas_ecuador` source; integration is via the bridge contract only.
- **C-3** Fiscal truth (SRI e-invoicing, RIDE, access keys) belongs to Odoo; SomaFoodTracking
  references documents, never re-creates them.
- **C-4** Resource envelope: deployment must fit a modest cluster (≈8 GB RAM class) — reuse of the
  FoodTraze Fabric network must respect this (ADR-SFT-001/002).
- **C-5** Credentials are per-tenant secrets (vault/secret store); never literals (SFT-09 §6).
- **C-6** Documentation-only until P1 gate; all uncertain facts marked `[VERIFY]` (SFT-00 §5).

## 7. Success Criteria

| # | Criterion | Measure |
|---|---|---|
| S1 | Traceability completeness | KPI-SFT-01 ≥ 98% KDE capture on configured CTEs |
| S2 | ERP integration fidelity | 100% of lot/partner/invoice references resolve back to Odoo records |
| S3 | Recall readiness | KPI-SFT-03 ≤ 5 min for a simulated lot recall end-to-end |
| S4 | Reuse ratio | ≥ 60% of v1 capability served by reused components per SFT-05 matrix `[VERIFY]` |
| S5 | Zero ERP disruption | No change required to daily Odoo invoicing/stock workflows |
| S6 | Compliance evidence | Every mandatory SFT-08 row has an evidence artifact or a documented gap |

## 8. Milestones (summary — full plan in SFT-12)

| Phase | Gate | Outcome |
|---|---|---|
| P0 | Docs approval | This document set approved; audit inputs collected |
| P1 | Reuse spike | FoodTraze network + bridge connectivity proven on dev cluster |
| P2 | Core | CTE/KDE store + Odoo sync live for one reference tenant |
| C3 | Portal | TrustQR + recall engine |
| P4 | Compliance | Compliance packs + evidence API + sustainability v1 |
| P5 | Network | Vendor trust network + DPP export |
| P6 | Hardening | Security review, load, DR drill, ISO evidence pack |

## 9. Principal Risks (see SFT-10)

- R-SFT-001 Blockchain overhead exceeds small-cluster budget (mitigated by ADR-SFT-001 dual-track).
- R-SFT-004 Odoo schema/contract drift between audit baseline and deployed tenant.
- R-SFT-007 Upstream FoodTraze OSS gaps (Cloud/TrustQR/API are SaaS-only, not open source).
