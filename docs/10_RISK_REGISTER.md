# SFT-10 — Risk Register

**Document ID:** SFT-10 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Draft · **Owner:** Platform Owner · **Next review:** 2027-06-04
**Normative:** ISO 31000:2018 · **Scale:** L = likelihood (1-5), I = impact (1-5), Score = L×I
**Related:** SFT-01 §9, ADR-SFT-001..004, `../odoo_saas_ecuador/docs/ISO/06b_MATRIZ_DE_RIESGOS.md` (pattern)

---

## 1. Risk Register

| ID | Risk | L | I | Score | Mitigation | Owner | Status |
|---|---|---|---|---|---|---|---|
| R-SFT-001 | Blockchain (Fabric) overhead exceeds the ≈8 GB cluster budget; ops complexity too high | 3 | 4 | 12 | Dual-track ledger (ADR-SFT-001): hash-chained Postgres baseline works without Fabric; blockchain as optional anchor; P1 spike measures real footprint | Platform Owner | Open |
| R-SFT-002 | FoodTraze OSS gaps: TrustQR/Cloud/API/compliance modules are SaaS-only, more build than expected | 4 | 3 | 12 | SFT-05 matrix scoped build surface; deliver v1 vertical slice (P2) early to size remaining work | Platform Owner | Open |
| R-SFT-003 | FoodTraze upstream stalls (low fork/star activity; small community) | 3 | 3 | 9 | Pin commits; keep adapter boundary (ADR-SFT-002); chaincode fork only via ADR; evaluate community health at each phase gate | Integration Owner | Open |
| R-SFT-004 | Odoo schema/contract drift vs audit baseline (`l10n_ec_agro`, bridge surface) | 3 | 4 | 12 | Contract tests + SomaInspect diffs; mapping table in SFT-04 §5 versioned; audit findings intake (OI-05) | Integration Owner | Open |
| R-SFT-005 | Double-entry/duplication: traceability events diverge from ERP truth (qty/lot mismatches) | 3 | 4 | 12 | Idempotent sync (SFT-04 §4), reconciliation rules (FR-SFT-05), discrepancy dashboards; ERP = commercial truth | Integration Owner | Open |
| R-SFT-006 | Data model mismatch: cannabis overlay (OpenTHC semantics) leaks into non-cannabis tenants | 2 | 4 | 8 | Crop-as-data rule (FR-SFT-07) enforced in model + tests; overlay as config pack | Requirements Owner | Open |
| R-SFT-007 | Compliance claims made without evidence (legal exposure) | 2 | 5 | 10 | Claims-integrity rule (SFT-08 §7) enforced in code + tests; all legal rows `[VERIFY]` until counsel sign-off | Compliance Owner | Open |
| R-SFT-008 | Recall query too slow at scale → operational failure in a real recall | 2 | 5 | 10 | CQRS-lite genealogy read model; NFR-SFT-03 tested at 1M events before P3 exit; recall drills (SFT-11) | Platform Owner | Open |
| R-SFT-009 | Privacy incident (consumer scans / personal data) under LOPDP | 2 | 4 | 8 | Opt-in analytics only, no PII by default (FR-SFT-15); redaction tests; SFT-09 §8 | Security Owner | Open |
| R-SFT-010 | Secrets leak (per-tenant credentials, bridge auth) | 2 | 5 | 10 | Secret store + CI secret scanning + SomaInspect masking (SEC-SFT-06) | Security Owner | Open |
| R-SFT-011 | Key-person dependency / agent coordination gaps (multi-agent development) | 3 | 3 | 9 | This doc set as shared truth; A2A-style coordination notes in README §4; ADRs capture decisions | Platform Owner | Open |
| R-SFT-012 | Scope creep (POS, IoT, marketplace requests) | 4 | 2 | 8 | Charter §4.2 out-of-scope enforced; changes need ADR + roadmap re-baseline | Platform Owner | Open |
| R-SFT-013 | Fabric toolchain/platform friction on dev machines (e.g. binaries per OS/arch) | 2 | 2 | 4 | `scripts/setup-fabric-binaries-darwin.sh` (done); document per-platform setup; containerized dev option P2 | Integration Owner | Mitigated |
| R-SFT-014 | QR/digital-link vendor lock or broken redirects over packaging lifecycle | 2 | 3 | 6 | Own redirect service on GS1 Digital Link (FR-SFT-14); stable lot-based targets | Platform Owner | Open |
| R-SFT-015 | Evidence integrity challenged (audit/legal) | 1 | 5 | 5 | Content-addressed storage + hash chains + manifests (SFT-06 §9); optional on-chain anchors | Platform Owner | Open |

## 2. Top Risks Summary (heatmap view)

```
Impact 5 |        R-007*      R-008* R-010* R-015
Impact 4 | R-001  R-004 R-005        R-006 R-009
Impact 3 | R-002* R-003       R-011       R-014
Impact 2 |                    R-012
Impact 1 |
         +----------------------------------------
           L=1      L=2     L=3     L=4     L=5
* also high-likelihood candidates for P0/P1 attention
```

## 3. Review Cadence

- Reviewed at every phase gate (SFT-12) and monthly during active development.
- New risks are appended with new IDs; retired risks keep their ID and get `Status: Closed`.
- Score changes require an updated mitigation note (no silent edits).

## 4. Contingency Triggers

| Trigger | Action |
|---|---|
| P1 spike: Fabric footprint > budget | Commit ADR-SFT-001 track A only (hash-chain + optional later anchor) |
| P2: bridge contract gaps found by audit | Freeze mapping table, extend bridge workstream before vertical slice |
| Any privacy/secret incident | SFT-09 §5 incident procedure; stop-ship until reviewed |
| Upstream FoodTraze abandoned | Fork under ADR, or replace engine with alternate Fabric chaincode keeping adapter contract |
