# SFT-09 — Security & Privacy

**Document ID:** SFT-09 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Draft · **Owner:** Security Owner · **Next review:** 2027-06-04
**Normative:** ISO/IEC 27001:2022 Annex A · ISO/IEC 27701 · Ecuador LOPDP `[VERIFY]` counsel review
**Pattern source:** `../odoo_saas_ecuador/docs/ISO/01_POLITICA_DE_SEGURIDAD.md` (SEG-xx controls)

---

## 1. Scope

SomaFoodTracking platform (SomaCore, portal, APIs, SomaInspect), its integration channel
(SOMATECH-ODOO-BRIDGE), the local FoodTraze/Fabric runtime, and the evidence store. The Odoo ERP
is covered by its own ISO collection; this document covers the **seams**.

## 2. Trust Zones

| Zone | Contents | Rule |
|---|---|---|
| Z1 Public | TrustQR/SomaStory pages, digital-link resolution | Read-only, redacted read models, no auth data |
| Z2 Platform | SomaCore APIs, admin console | OIDC + RBAC + tenant scoping |
| Z3 Integration | adapters/, bridge client, SomaInspect store | No public ingress; secrets in vault |
| Z4 Ledger | Fabric network containers | No public ingress; channel access via adapter |
| Z5 ERP | Odoo + bridge | Reached only via bridge (ADR-SFT-003) |

## 3. Identity & Access (controls SEC-SFT-01..10)

| ID | Control | Implementation |
|---|---|---|
| SEC-SFT-01 | Federated identity (OIDC); no local password store for humans | SomaID + IdP (FR-SFT-45) |
| SEC-SFT-02 | Machine auth: scoped, hashed, rotatable API keys per tenant | `interop` credentials store |
| SEC-SFT-03 | RBAC: least privilege; role mapping from Odoo groups (SFT-04 §7) | Django permissions + tenant guard |
| SEC-SFT-04 | Break-glass admin access: time-boxed, dual-logged | Ops runbook `[VERIFY]` at P6 |
| SEC-SFT-05 | Session policy: short-lived tokens, refresh rotation | IdP config |
| SEC-SFT-06 | Secrets: per-tenant credentials in a secret store; never literals in code/docs/CI (operator rule) | vault/env injection; secret scanning in CI |
| SEC-SFT-07 | Transport: TLS 1.2+ everywhere; internal mTLS where feasible | Nginx + service mesh-less |
| SEC-SFT-08 | Input validation: schema-first (FR-SFT-51); ORM parameterization; output redaction (SFT-07 §6) | DRF + JSON-Schema layer |
| SEC-SFT-09 | Dependency hygiene: lockfiles, license & CVE review (SFT-00 §7) | CI + SFT-05 §6 register |
| SEC-SFT-10 | Audit logging: every mutating call, auth event, integration call with correlation ID (FR-SFT-42) | append-only audit table |

## 4. Data Classification

| Class | Examples | Handling |
|---|---|---|
| Public | Product journey, certifications (published), QR pages | Redaction-tested serializers |
| Business confidential | Lots, quantities, suppliers, contracts | Z2/Z3 only; API RBAC |
| Sensitive | Lab results (before release), credentials, personal data | Encrypted at rest, masked in SomaInspect, access logged |
| Fiscal | Invoices, access keys (SRI) | **Never stored** — references only, redacted publicly (FR-SFT-16) |

## 5. Application Security (Secure SDLC)

- Threat modeling for new trust-boundary changes (lightweight STRIDE per feature) `[VERIFY]` at P3.
- SAST + dependency scan + secret scan in CI; no secrets in git history (scan at P1).
- SomaInspect payloads **redacted at capture** (tokens, PII, fiscal IDs masked).
- Replay (SomaInspect) allowed **only** in non-prod (FR-SFT-49).

## 6. Blockchain/Ledger Security (ADR-SFT-001)

- Fabric channel access limited to the platform adapter identity; no user wallets in v1.
- Anchoring publishes **hashes**, never personal data (privacy-preserving by design).
- Hash-chain in Postgres is the tamper-evidence baseline when the blockchain track is off.

## 7. Audit & Traceability of the Platform Itself (mirrors ISO-EC-05)

- Audit records: append-only, retained ≥ 7 years `[VERIFY]` legal retention for traceability
  evidence (FSMA 204 class: 24-month+ records `[VERIFY]`).
- Evidence objects content-addressed; export manifests hash-verified (FR-SFT-27).

## 8. Privacy (LOPDP alignment)

| Topic | Rule |
|---|---|
| Consumer scans | No personal data collected by default; scan analytics **opt-in per tenant** (FR-SFT-15) |
| Purpose limitation | Analytics used only for aggregate engagement stats, documented per tenant |
| Field users | Identity data sourced from Odoo/IdP; access logged |
| Data subject rights | Export/delete paths for personal data `[VERIFY]` process at P4 |
| Cross-border | Evidence/ledger data residency per deployment region `[VERIFY]` |

## 9. Continuity (ISO 22301, mirrors NFR-SFT-06)

- Backups: Postgres PITR + object-storage versioning; RPO ≤ 6 h, RTO ≤ 24 h.
- Fabric network state: channel artifacts + ledger data volumes backed up; rebuild procedure
  documented at P2 (`networkDown.sh`/`startNetwork.sh` are dev-only, not DR).
- Annual DR test (mirrors ISO-EC-02 discipline) `[VERIFY]` scheduling at P6.

## 10. Security KPIs (reported in SFT-12 reviews)

| KPI | Target |
|---|---|
| Secret leaks in repo/CI | 0 |
| Critical CVEs > 7 days open | 0 |
| Audit-log coverage of mutating endpoints | 100% |
| Tenant isolation test pass rate | 100% |
