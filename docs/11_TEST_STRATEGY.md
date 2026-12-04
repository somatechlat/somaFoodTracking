# SFT-11 — Test Strategy

**Document ID:** SFT-11 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Draft · **Owner:** Platform Owner · **Next review:** 2027-06-04
**Normative:** ISO/IEC/IEEE 29119:2022 · **Related:** SFT-02 §10, SFT-04 §10, SFT-00 §8 (SoD)

---

## 1. Objectives

Verify that every `Must` requirement in SFT-02 has passing acceptance evidence, that integration
with Odoo is contract-faithful, that the public portal leaks nothing (redaction), and that the
platform behaves correctly under tenant isolation, recall and failure conditions.

## 2. Test Levels

| Level | Scope | Tooling (per ADR-SFT-004 stack) | Gate |
|---|---|---|---|
| L1 Unit | Domain logic: genealogy, KDE validation (Specification pattern), hash chain, redaction | pytest + pure domain tests (no DB) | Every PR |
| L2 Integration | ORM repositories, outbox dispatcher, bridge client (stub + staging Odoo), Fabric adapter | pytest-django, testcontainers-class compose | Every PR |
| L3 Contract | API JSON-Schema conformance; bridge mapping golden records | schema validation vs `schemas/`; OpenAPI diff | Every PR |
| L4 System/E2E | 16-class end-to-end scenarios (FAME/YACHAQ pattern): capture → sync → genealogy → QR → recall | staging environment | Phase gates |
| NFR | Performance (NFR-SFT-01..04), isolation, DR restore | k6-class load tooling `[VERIFY]` choice; pgbench | P2/P3/P6 |

## 3. Requirement Coverage Rules

1. Every `Must` FR → ≥1 acceptance scenario (Gherkin-style, stored next to requirements).
2. Coverage matrix (FR ↔ test IDs) maintained in the test repo and reported at each gate.
3. Regression corpus: SomaInspect replay corpus + golden Odoo payloads (SFT-04 §10).
4. No requirement is "done" with failing or missing tests (KPI-SFT-05).

## 4. Key Scenario Families (P2-P4 acceptance)

| Family | Scenarios (representative) |
|---|---|
| Traceability | Harvest → process → pack → dispatch → delivery creates full genealogy; split/merge lots preserve lineage |
| Odoo sync | Receipt/MO/invoice events map to CTEs; idempotent re-sync; draft vs done states |
| Portal | QR scan shows journey; redaction verified (no prices/access keys); claims without evidence hidden |
| Recall | Simulated lot recall returns affected invoices/partners ≤ 5 min; credit-note proposal appears in Odoo; audit trail complete |
| Compliance | Pack completeness report flags missing KDEs; evidence pack manifest hashes verify |
| Cannabis overlay | Overlay tenant sees seed-to-sale stages & strain catalog; non-cannabis tenant does not (crop-as-data) |
| Multi-tenant | Cross-tenant access attempts denied (API + portal + inspect) |
| Failure | Bridge down → cached reads + queued writes recover without duplication |

## 5. Security & Privacy Testing

- Tenant isolation matrix tests (NFR-SFT-08), authZ negative tests per endpoint class.
- Redaction tests on every public serializer (FR-SFT-16) — part of L1/L3.
- Secret scanning (SEC-SFT-06), dependency CVE gate (SEC-SFT-09).
- SomaInspect masking verification: no raw tokens/PII in captured payloads.

## 6. Performance & Capacity (NFR-SFT-01..04)

| Check | Method | Acceptance |
|---|---|---|
| Event commit p95 | load test 10k events burst | ≤ 500 ms |
| Odoo sync lag | instrumented staging run | ≤ 60 s typical |
| Recall impact query | seeded 1M-event tenant | ≤ 5 min end-to-end, ≤ 10 s interactive path |
| QR page load | public page under CDN-less deployment | p95 ≤ 1 s |

## 7. Independence & Evidence (SFT-00 §8)

- The agent/developer implementing a feature does not solely sign off its test evidence.
- All gate runs produce stored artifacts (reports, coverage matrix, manifests) — the evidence pack
  for ISO audits (SFT-08 §5).
- Failures block the gate; waivers require Platform Owner sign-off recorded in SFT-12.

## 8. Environments

| Env | Purpose | Data |
|---|---|---|
| Dev (docker-compose, local FoodTraze network) | L1-L3 | synthetic |
| Staging (bridge → Odoo staging tenant) | L4 + NFR | anonymized/synthetic ERP data |
| Prod | smoke + audit sampling | real; read-only tests by default |

## 9. Entry/Exit Criteria per Phase (summary)

- **P1 exit:** Fabric adapter spike tests green; bridge stub contract green.
- **P2 exit:** traceability + sync scenario families green; FR-SFT-01..10 covered.
- **P3 exit:** portal + recall families green; NFR-SFT-03 verified.
- **P4 exit:** compliance families green; evidence manifests verify.
- **P5 exit:** overlay + DPP scenarios green.
- **P6 exit:** full regression + DR restore drill + security review sign-off.
