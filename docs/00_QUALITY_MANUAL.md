# SFT-00 — Quality & Documentation Manual (Rector Document)

**Document ID:** SFT-00 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Draft for approval · **Owner:** Somatech.dev (Platform Owner)
**Next review:** 2027-06-04 · **Normative:** ISO 9001:2015 §7.5 (documented information),
ISO/IEC/IEEE 42010:2011 (architecture descriptions)

---

## 1. Purpose

This manual is the rector document of the SomaFoodTracking documentation set. It fixes the
document hierarchy, ID conventions, review cycle, roles, and the ISO standards the set complies
with. All other documents in this repository derive their control rules from this file.

## 2. Scope of the Quality System

The quality system covers the **planning, specification, construction and operation** of the
SomaFoodTracking platform: an agri-food traceability layer integrating the existing Odoo 18 ERP
(`odoo_saas_ecuador`), the SOMATECH-ODOO-BRIDGE integration layer, and reused open-source
traceability components (FoodTraze network, OpenTHC patterns).

Out of scope of this quality system: the Odoo ERP localization itself (governed by
`../odoo_saas_ecuador/docs/ISO/`), and any client-specific legal advice.

## 3. Document Hierarchy

```
SFT-00 Quality & Documentation Manual        (rector: scope, roles, conventions, REGISTER §11)
├── SFT-01 Project Charter                   (why, who, boundaries)
├── SFT-02 SRS                               (ISO/IEC/IEEE 29148: FR/NFR)
│     ├── SFT-04 Integration / Odoo Bridge   (consumer contract with ERP)
│     ├── SFT-06 Data Model (CTE/KDE)        (referenced by SFT-02/07)
│     └── SFT-07 API Specification           (referenced by SFT-02/04)
├── SFT-03 System Architecture               (ISO/IEC/IEEE 42010 views)
│     ├── ADR-SFT-001 Ledger choice
│     ├── ADR-SFT-002 Reuse FoodTraze
│     ├── ADR-SFT-003 Bridge-only integration
│     ├── ADR-SFT-004 Django stack
│     ├── ADR-SFT-005 Client stack (Flutter — superseded by ADR-SFT-008 / DEC-L24)
│     ├── ADR-SFT-006 SOMA AI agent (Agent Zero)
│     ├── ADR-SFT-007 Farm POS drives Odoo POS
│     └── ADR-SFT-008 Client stack (TypeScript PWA — supersedes ADR-SFT-005)
├── SFT-05 Reuse & Source Strategy           (build-vs-reuse, licensing)
├── SFT-08 Compliance Matrix                 (food-safety & regulatory)
├── SFT-09 Security & Privacy                (ISO/IEC 27001 Annex A subset, LOPDP)
├── SFT-10 Risk Register                     (ISO 31000)
├── SFT-11 Test Strategy                     (ISO/IEC/IEEE 29119)
├── SFT-12 Roadmap                           (phases P1..P6)
├── SFT-13 Glossary
├── SFT-14 RFP & ISO Benchmark               (platform-wide requirement baseline)
├── SFT-15 Architecture Review 2026-12-05    (periodic review record)
├── SFT-16 ISO 27001 Annex A Controls        (control catalogue)
├── SFT-17 Security Test Plan                (SFT-11 security subset)
├── SFT-18 Incident Response Runbook         (ISO 22301/27001 operational)
├── SFT-19 Endpoint & Acceptable Use Policy  (people controls)
├── SFT-20 Supplier & External Contacts      (third-party register)
├── SFT-21 GS1 Layer                         (GTIN/GLN/SSCC, EPCIS, Digital Link)
├── SFT-22 Land & Map Geometry               [RESERVED — not yet issued, see §11/§12]
├── SFT-23 Manageability Inventory           (page-by-page catalog/type/lifecycle sweep)
└── SFT-24 Farm POS Spec & RFP               (POS specification + benchmark; supersedes FR-SFT-52)

Supporting / annex (controlled in §11, not numbered SFT-NN):
├── integration/ODOO_FINANCE_POS_CONTRACT.md  (SOMA-INT-ODOO-001 — boundary + mapping)
├── foodtraze-network-LOCAL-FIXES.md          (local build fixes annex)
├── plans/2026-12-05-MASTER-REMEDIATION-PLAN.md (operational remediation plan)
└── plans/a2a/{CLAIMS,INBOX,OUTBOX,LEDGER}.md   (append-only cross-agent coordination channel)
```

## 4. ID Conventions

| Prefix | Meaning | Example |
|---|---|---|
| `SFT-NN` | Document code (this set) | SFT-04 |
| `FR-SFT-NN` | Functional requirement | FR-SFT-07 (lot genealogy query) |
| `NFR-SFT-NN` | Non-functional requirement | NFR-SFT-03 (event write latency) |
| `R-SFT-NNN` | Risk | R-SFT-004 (Odoo schema drift) |
| `CM-SFT-NN` | Compliance matrix row | CM-SFT-12 (FSMA 204 KDE) |
| `KPI-SFT-NN` | Indicator | KPI-SFT-01 (traceability completeness) |
| `ADR-SFT-NNN` | Architecture decision record | ADR-SFT-001 |
| `CTE / KDE` | Critical Tracking Event / Key Data Element (FoodTraze, GS1) | CTE-04 Packing |

## 5. `[VERIFY]` Policy (inherited from `odoo_saas_ecuador`)

- Any claim not yet confirmed against a live system, a primary source, or a signed decision is
  tagged `[VERIFY]`.
- A `[VERIFY]` item must be resolved (confirmed or corrected) before its containing requirement
  enters implementation phase P1+.
- Resolution log lives in `docs/12_ROADMAP.md` §6 (Open Items).

## 6. Change Control

1. Any change to a document bumps its **Version** and updates **Date**.
2. Breaking changes to requirements (`FR-SFT-*`) require a new ADR or an ADR amendment.
3. Changes follow the same spirit as ISO-EC-04 (`odoo_saas_ecuador`): record what changed, why,
   who approved, and the rollback position.
4. Documents are append-only regarding IDs: an ID is never reused after deprecation.

## 7. Dependency Rule

- No new third-party dependency is introduced without: name, version, license, maintainer health,
  and a row in `docs/05_REUSE_AND_SOURCE_STRATEGY.md` §6.
- License compatibility with Odoo's **LGPL-3** modules and the platform's own licensing is
  mandatory (SFT-05 §7).

## 8. Roles

| Role | Responsibility | Holder |
|---|---|---|
| Platform Owner | Approves scope, ADRs, roadmap | Somatech.dev |
| Requirements Owner | Maintains SFT-02/06/07 consistency | Platform Owner |
| Integration Owner | Owns SFT-04 and the bridge contract | Platform Owner |
| Compliance Owner | Owns SFT-08 rows marked mandatory | Platform Owner `[VERIFY]` (may be external advisor) |
| Security Owner | Owns SFT-09 controls | Platform Owner |
| Auditors (external) | Read access to all documents | e.g. the Odoo localization audit (see README §4) |

Separation of duties: the agent that writes code must not be the sole approver of its own test
evidence (SFT-11 §7).

## 9. ISO Standards Coverage

| Standard | Title (abbrev.) | Implementing document(s) |
|---|---|---|
| ISO 9001:2015 | Quality management — documented information §7.5 | SFT-00, SFT-12 |
| ISO/IEC/IEEE 29148:2018 | Requirements engineering | SFT-02, SFT-06 |
| ISO/IEC/IEEE 42010:2011 | Architecture descriptions | SFT-03, ADR-SFT-001..003 |
| ISO/IEC/IEEE 29119:2022 | Software testing | SFT-11 |
| ISO/IEC 27001:2022 | Information security (Annex A) | SFT-09 |
| ISO 27701:2019 | Privacy information management | SFT-09 §8 |
| ISO 22301:2019 | Business continuity | SFT-09 §9 |
| ISO 31000:2018 | Risk management | SFT-10 |
| ISO 22005:2007 | Traceability in the feed and food chain | SFT-06, SFT-08 |
| ISO 22000:2018 | Food safety management | SFT-08 |
| ISO/IEC 25010:2023 | SQuaRE product quality model | SFT-02 (NFRs), SFT-12 (KPIs) |

## 10. KPIs (maintained per phase in SFT-12)

| ID | Indicator | Target | Owner |
|---|---|---|---|
| KPI-SFT-01 | Traceability completeness (KDEs captured per CTE) | ≥ 98% | Platform Owner |
| KPI-SFT-02 | Odoo sync latency (business event → traceability event) | ≤ 60 s | Integration Owner |
| KPI-SFT-03 | Recall simulation time (lot → affected documents) | ≤ 5 min | Platform Owner |
| KPI-SFT-04 | `[VERIFY]` items open past due date | 0 | Requirements Owner |
| KPI-SFT-05 | API contract violations caught pre-release | 100% | Integration Owner |
