# SFT-08 — Compliance Matrix

**Document ID:** SFT-08 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Draft · **Owner:** Compliance Owner · **Next review:** 2027-06-04
**Related:** SFT-02 §5.4/§5.5, SFT-06, SFT-01 §4.2 (legal advice out of scope)
**Policy:** every legal/regulatory claim is `[VERIFY]` until confirmed by qualified counsel or a
primary regulatory source. This matrix drives product capability — it is **not legal advice**.

---

## 1. Purpose

Map each target standard/regulation to: what SomaFoodTracking provides (requirement IDs), what
evidence the platform produces, and what remains a documented gap. Compliance packs (FR-SFT-22)
are the **data-driven** implementation of the "Platform support" column.

## 2. Food-Safety & Traceability Standards

| ID | Standard | Requirement essence | Platform support | Evidence artifact | Status |
|---|---|---|---|---|---|
| CM-SFT-01 | **ISO 22005:2007** (traceability, feed/food chain) | One-up/one-down linkage; lot identification; documented system | FR-SFT-01..10 (CTE/KDE, genealogy) | Lot history export; genealogy graph | Designed |
| CM-SFT-02 | **ISO 22000:2018** (FSMS) | PDCA + risk-based control of food safety hazards; communication; prerequisite programs | FR-SFT-22/23/27; CCP records (FR-SFT-24); document control via this doc set | FSMS evidence pack per period | Designed `[VERIFY]` scope per tenant |
| CM-SFT-03 | **HACCP** | Hazard analysis; CCPs; monitoring; corrective actions; verification records | FR-SFT-24 (CCP definitions + monitoring records) | CCP monitoring log per lot/process | Designed |
| CM-SFT-04 | **GlobalG.A.P.** | On-farm records: input use, traceability, inspections; IFA-crop base `[VERIFY]` | Planting/Irrigation/Input CTEs (FR-SFT-01); certificates (FR-SFT-28) | Farm record pack; certificate register | Designed `[VERIFY]` checklist mapping |
| CM-SFT-05 | **FSMA 204** (FDA Food Traceability Rule) | KDE + CTE capture for FTL foods; traceability lot codes; records within 24h | FR-SFT-25; event API (FTL profile); 24h reporting query; FTR<->SFT CTE mapping and TLC rules (SFT-06 section 11/12) | Traceability plan export; KDE completeness report | Partially implemented (documentation: REQ-1/REQ-2 - see section 8); `[VERIFY]` applicability (exporters to US) |
| CM-SFT-06 | **EUDR** (EU Deforestation Regulation) | Geolocation of plots; due-diligence statement; risk assessment; traceability to land | FR-SFT-26/31 (plot geometry); supply-chain links | DDS-ready dataset; geo evidence | Designed `[VERIFY]` format & scope |
| CM-SFT-07 | **EU DPP / ESPR** (Digital Product Passport) | Machine-readable product passport: identity, lifecycle, sustainability | FR-SFT-36 (DPP export) | DPP JSON per product/lot | Roadmap P5 `[VERIFY]` final schema |
| CM-SFT-08 | **GS1** (General Specifications) | GTIN, batch/lot codes, digital link, EPCIS-class events | FR-SFT-09/14; SFT-06 §8 | GS1-conformant identifiers & QR | Designed |
| CM-SFT-09 | **ESG / GHG reporting** | Measured, methodology-backed footprint figures | FR-SFT-29/30/32 (claims need evidence) | Footprint report w/ methodology reference | Designed `[VERIFY]` methodology (OI-02) |

## 3. Ecuador Regulatory Overlay

| ID | Regulation / body | Relevance | Platform support | Status |
|---|---|---|---|---|
| CM-SFT-10 | **ARCSA** (sanitary regulation, food safety) | Sanitary registries/notifications for processed foods `[VERIFY]` | Certificate register (FR-SFT-28); evidence packs | `[VERIFY]` exact obligations |
| CM-SFT-11 | **AGROCALIDAD** (agro-food safety, SPS) | Production-unit registration, good agricultural practices, export certification `[VERIFY]` | Plot/farm records (CTEs), GAP evidence | `[VERIFY]` exact obligations |
| CM-SFT-12 | **SRI** (fiscal — electronic invoicing) | Fiscal truth of commercial documents | **Odoo owns it** (l10n_ec_edi); Soma only references documents (SFT-04 F6/F8) | Out of Soma scope by design |
| CM-SFT-13 | **LOPDP** (data protection, Ecuador) | Personal-data processing law; consumer scans | FR-SFT-15 (opt-in analytics), SFT-09 §8 | Designed `[VERIFY]` counsel review |
| CM-SFT-14 | **MDT** labor/decimos (payroll) | N/A to traceability | Odoo owns it | N/A |

## 4. Cannabis Crop-Type Overlay (OpenTHC features — cannabis tenants only)

| ID | Requirement essence | Platform support | Status |
|---|---|---|---|
| CM-SFT-15 | Licensed activity tracking: license number/type/validity per org (Directory feature) | FR-SFT-44; SFT-06 §6 overlay | Designed |
| CM-SFT-16 | Seed-to-sale stage tracking with regulatory-style transfers between licensed orgs (BONG normalization) | Overlay stages (SFT-06 §6); transfer CTEs | Designed |
| CM-SFT-17 | Lab test panels (potency, pesticides, mycotoxins, heavy metals) tied to lots | Analyte mechanism (generic, SFT-06 §6) | Designed |
| CM-SFT-18 | Jurisdiction-specific cannabis track-and-trace obligations (e.g. state METRC-class systems) | SomaNexus future adapters | `[VERIFY]` jurisdiction; out of v1 |

## 5. Evidence Model (FR-SFT-27)

Every compliance row produces evidence in one of three forms:
1. **Record evidence** — event/KDE extracts (immutable, hash-chained).
2. **Document evidence** — certificates, lab reports (content-addressed, expiry-tracked).
3. **Derived evidence** — computed packs (recall reports, footprint reports, completeness
   dashboards) with a **manifest**: inputs, algorithm version, output hashes.

## 6. Gap Register

| # | Gap | Owner | Due |
|---|---|---|---|
| G-01 | ARCSA/AGROCALIDAD obligations need primary-source confirmation | Compliance Owner | P1 |
| G-02 | EUDR DDS format finalization (delegated acts) `[VERIFY]` | Compliance Owner | P4 |
| G-03 | EU DPP schema (ESPR) selection | Compliance Owner | P4 |
| G-04 | Carbon methodology selection (OI-02) | Compliance Owner | P2 |
| G-05 | Cannabis jurisdiction mapping per tenant | Compliance Owner | P5 |
| G-06 | Incorporate Odoo localization audit compliance findings (OI-05) | Integration Owner | P0 |

## 7. Claims-Integrity Rule (FR-SFT-12/32)

No sustainability/compliance claim is publicly displayed without a stored evidence reference.
The rule is enforced in the portal read-model and verified by test (SFT-11 §5).

## 8. REQ Traceability (FSMA 204 core + platform requirements)

Rows for the baseline requirements (REQ baseline, SFT-RFP-01 section 6) whose current
deliverable is documentation. Both FTR rows are backed by the normative sections in SFT-06; the
REQ-27 row tracks the security baseline (verified against code 2026-12-05).

| ID | Requirement essence | Pointer | Status |
|---|---|---|---|
| REQ-1 | SFT CTE catalog maps 1:1 to the 7 FDA-FTR CTEs (harvesting, cooling, initial packing, first land-based receiving, shipping, receiving, transformation); FoodTraze events are extensions, documented as a mapping table | SFT-06 section 11 (FSMA 204 mapping) | Implemented (documentation) - mapping table complete; catalog gaps remain: cooling (REQ-13) and first land-based receiving (REQ-10) |
| REQ-2 | TLC assigned at initial packing / transformation / first land-based receiving; linked to every event of the lot | SFT-06 section 12 (TLC assignment rules) | Implemented (documentation) - rules N1-N5 formalized; uniqueness per tenant and event-lot linkage enforced in code; stage-restricted minting and lot_ref field-level immutability remain policy |
| REQ-27 | Security: SEC-SFT-01..10, per-tenant secrets, audit trail; ISO 27001-aligned controls | SFT-09 §3 (SEC-SFT-01..12), SFT-16 (ISO/IEC 27001:2022 Annex A, 93 controls), SFT-17 (test evidence) | Partially implemented - secrets-file model (fail-closed, no env credentials), PostgreSQL-only, security headers/CSP, login lockout, salted-hash credentials, TLS verification and dependency CVE gate are in force and tested (SFT-17, 108 green on PostgreSQL); open: audit-log write path and API-key scope enforcement (G-SEC-01/02), OIDC/MFA (G-SEC-05) - see SFT-09 §11 |
