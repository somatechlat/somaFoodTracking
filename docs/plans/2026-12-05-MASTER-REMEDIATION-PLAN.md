# SomaFoodTracking — Master Remediation & Completion Plan (2026-12-05)

Owner: orchestrator · Company: somatech.dev · License: Apache-2.0
Rule: NO STUBS, NO FAKES, NO INVENTED FACTS. Every item verified green before it is
marked done. This plan closes **every** open issue in the project registers.

## Registers (sources of truth)

- `docs/15_ARCHITECTURE_REVIEW_2026-12-05.md` — findings F-01..F-23 (F-01..F-08 fixed)
- `docs/09_SECURITY_AND_PRIVACY.md` §11 — gaps G-SEC-01..09
- `docs/16_ISO_27001_ANNEX_A_CONTROLS.md` — Annex A gap controls
- `docs/14_RFP_ISO_BENCHMARK.md` — REQ-6/7/8/9/13/26/27 + Top-5 build queue

## Wave 1 — code correctness & security (orchestrator + 3 parallel agents)

### A. Orchestrator (sequential, owns shared files)

| ID | Item | Fix |
|----|------|-----|
| F-09 / G-SEC-01 | API scopes never enforced | `ScopePermission` in `apps/identity/permissions.py`; `required_scope` per view; fail closed for machine creds; negative tests |
| G-SEC-02 | AuditLog has no write path | audit middleware on mutating requests (who/what/when/tenant), tests assert coverage |
| G-SEC-08 | CSP `unsafe-inline` scripts | nonce-based CSP for portal inline theme/onclick; no unsafe-inline for scripts |
| F-10 | Session fixation, login hygiene | `session.cycle_key()` on login; password policy (G-SEC-07) enforced at set-time; console tenant fallback removed |
| F-13 | `logger` NameError in `apps/ai/service.py` | define module logger |
| F-14 | Cross-user AI chat bleed | context key scoped per actor |
| F-17 | Two divergent hash chains | one implementation (`domain/hashing.py`), `core/hashing.py` delegates; parity test |
| F-18 | Missing indexes | migrations: `Event(tenant, chain_index)`, `Event(tenant, occurred_at)`, `OutboxEntry(status, next_attempt_at)` |
| F-12 | FDA export O(events×columns) queries + farm coupling | prefetch/batch-load; `apps/farm/queries.py` read interface |
| F-16 | OpenAPI omits FDA endpoint + auth scheme | `OpenApiAuthenticationExtension` for Bearer; `@extend_schema` on FDA export |
| F-19 | Bridge idempotency key shared across envelopes | per-envelope derived keys + contract test |
| F-20 | Farm activities collapse (same product/day) | sequence component in idempotency key + console "already logged" honesty |
| F-21 | Quantity validation holes | numeric coercion, both-sides conservation for conservation CTEs, lot balance maintained |
| F-22 | Hygiene | shared `redaction.py`, `settings.SOMA` in bridge, drop `is_authenticated` override, CORS dev allowlist |
| F-11 | Portal QR resolves against arbitrary tenant | tenant-qualified journey URL `/<tenant>/t/<lot>`; keep single-tenant fallback |

### B. Agent POLICY (docs + CI + backup) — territory: `docs/`, `scripts/backup*`, `.github/workflows/ci.yml`

G-SEC-03 (gitleaks + SAST CI gate), G-SEC-04 (pg_dump backup script + DR drill runbook),
G-SEC-06 (incident-response runbook: triage/containment/eradication/recovery + PIR template),
G-SEC-09 (endpoint-protection policy), Annex A policy gaps (A.5.5/6/7/10/11/20/22/24-27/29/30/35),
supplier security annex, authority contacts. Updates gap registers honestly.

### C. Agent GS1 (REQ-6/7/8) — territory: `apps/gs1/` (new), docs section, tests

GTIN/GLN/SSCC identifiers (own migrations), EPCIS 2.0 JSON-LD export mapped per CTE
(from the real GS1 CBV 2.0 vocabulary — no invented event types), GS1 Digital Link
resolver (`/id/<digital-link>` → journey), console/API display. Tests.

### D. Agent FLUTTER (F-15, F-23) — territory: `somaflutter/` (historical — territory deleted per DEC-L24; the client is now TypeScript, `soma-ts/`)

Sync-queue dead-letter for permanent 4xx (keep 5xx/429 retryable, FIFO), `X-Tenant`
header from tenant config, queue cap + sensitive-KDE handling at rest, tests.

## Wave 2 — product requirements (after Wave 1 lands; avoids migration collisions)

| ID | Item | Build |
|----|------|-------|
| REQ-13 | Cooling CTE missing | cold-chain CTE type + temperature/time KDEs; FDA Cooling tab mapping (closes the GAP in SFT_TO_FDA_TAB) |
| REQ-26 | Performance proof | load/ingest benchmark script + journey-query benchmark at 1M-event scale (seeded), p95 report artifact |
| REQ-9 | Trading-partner exchange | CTE/KDE package export/import both directions (API + spreadsheet) |

## Wave 3 — close-out

- Update `docs/14` gap table, `docs/15` status column, `docs/09`/`16`/`17` registers
- Full suite green, `manage.py check`, `makemigrations --check`, live smoke of every URL
- Commit + push all waves under the user's git identity; A2A ledger entries

## Exit criteria (all must hold)

1. `uv run pytest` fully green (incl. new negative tests per fix)
2. Zero open F-09..F-23 items; G-SEC items implemented or honestly documented with
   external-dependency blockers named (no fake IdP, no invented infrastructure)
3. REQ-6/7/8/9/13/26 delivered with real mappings/tests; RFP gap table updated
4. No secrets in git; servers up; all documented URLs return expected status
