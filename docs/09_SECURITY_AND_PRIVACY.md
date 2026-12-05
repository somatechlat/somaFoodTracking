# SFT-09 — Security & Privacy

**Document ID:** SFT-09 · **Version:** 0.2 · **Date:** 2026-12-05
**Status:** Draft · **Owner:** Security Owner · **Next review:** 2027-06-04
**Normative:** ISO/IEC 27001:2022 Annex A (control mapping: SFT-16) · ISO/IEC 27701 · Ecuador LOPDP `[VERIFY]` counsel review
**Pattern source:** `../odoo_saas_ecuador/docs/ISO/01_POLITICA_DE_SEGURIDAD.md` (SEG-xx controls)
**Verified against code:** 2026-12-05 — every "implemented" claim below cites the file or test
that enforces it. Aspirational items are tagged `[VERIFY]` (SFT-00 §5) or listed in §11.

---

## 1. Scope

SomaFoodTracking platform (SomaCore, portal, APIs, SomaInspect), its integration channel
(SOMATECH-ODOO-BRIDGE), the local FoodTraze/Fabric runtime, and the evidence store. The Odoo ERP
is covered by its own ISO collection; this document covers the **seams**.

## 2. Trust Zones

| Zone | Contents | Rule |
|---|---|---|
| Z1 Public | TrustQR/SomaStory pages, digital-link resolution | Read-only, redacted read models, no auth data |
| Z2 Platform | SomaCore APIs, admin console | Auth + RBAC + tenant scoping (OIDC at P2) |
| Z3 Integration | adapters/, bridge client, SomaInspect log | No public ingress; secrets only in `somafoodtracking/secrets.json` (§5.2) |
| Z4 Ledger | Fabric network containers | No public ingress; channel access via adapter |
| Z5 ERP | Odoo + bridge | Reached only via bridge (ADR-SFT-003) |

## 3. Identity & Access (controls SEC-SFT-01..12)

| ID | Control | Implementation (verified 2026-12-05) |
|---|---|---|
| SEC-SFT-01 | Identity: federated (OIDC) target; interim local console accounts | SomaID (`apps/identity/models.py`) carries `oidc_subject`; IdP wiring at P2. **Interim:** farm-console passwords are local, hashed (see §5.3) — `apps/farm/views.py::farm_login`, `seed_demo` |
| SEC-SFT-02 | Machine auth: scoped, hashed, rotatable API keys per tenant | `apps/identity/models.py::APICredential` (salted PBKDF2 hash, constant-time `verify`), `apps/identity/authentication.py::BearerTokenAuthentication`. Rotation = issue new key + `is_active=False` on the old one (admin/shell). **Gap:** `scopes` are stored/carried but not yet enforced per-endpoint |
| SEC-SFT-03 | RBAC: least privilege; roles per SFT-04 §7 | Role table `SomaUser.ROLE_*`; farm membership checks (`apps/farm/services.py::membership_for`); DRF `IsAuthenticated` default (`settings.py`); tests `tests/test_farm.py`, `tests/test_compliance.py` |
| SEC-SFT-04 | Break-glass admin access: time-boxed, dual-logged | Ops runbook `[VERIFY]` at P6 |
| SEC-SFT-05 | Session policy | Cookies hardened in `settings.py` (HttpOnly, SameSite=Lax, Secure outside dev); session key `farm_user_id` (`apps/portal/console.py`); IdP token/refresh policy at P2 |
| SEC-SFT-06 | Secrets: one file, never in env/code/docs/CI | `somafoodtracking/secrets.json` (git-ignored, chmod 600) is the **only** secret source; loaded fail-closed by `somafoodtracking/secrets_loader.py` (ImproperlyConfigured on missing file/keys); generator `scripts/init_secrets.py` (standalone, refuses overwrite). CI generates its file per run (`.github/workflows/ci.yml`) |
| SEC-SFT-07 | Transport: TLS 1.2+ everywhere; verification never disabled | `apps/ai/adapters.py` — TLS verified against the `certifi` CA bundle (`ssl.create_default_context(cafile=certifi.where())`); HSTS outside debug (`apps/core/security_middleware.py`) |
| SEC-SFT-08 | Input validation: schema-first; ORM parameterization; output redaction | DRF serializers + `schemas/`; no `.raw()`/`.extra()` SQL in `apps/`; consumer redaction `apps/portal/views.py::_REDACT_KEYS` (tested `tests/test_api_events.py::test_journey_redacts_personnel_kdes`) |
| SEC-SFT-09 | Dependency hygiene: lockfile, license & CVE review | `uv.lock`; `uv run pip-audit` as a CI gate (`.github/workflows/ci.yml`); license rule SFT-00 §7 / SFT-05 §6. Result 2026-12-05: **0 known vulnerabilities** (§5.7) |
| SEC-SFT-10 | Audit logging of mutating calls, auth events, integration calls | **Partially implemented.** `apps/core/models.py::AuditLog` (append-only by convention) exists but the write path is **not yet wired** to mutating endpoints; access log + correlation IDs on every response (`apps/interop/middleware.py`, tested `tests/test_middleware.py`). Known gap (§11) |
| SEC-SFT-11 | Browser hardening: security headers + CSP | `apps/core/security_middleware.py` (nosniff, X-Frame-Options DENY, Referrer-Policy, CSP, HSTS outside debug) — tested `tests/test_security_headers.py` |
| SEC-SFT-12 | Brute-force protection on password login | Cache-backed attempt counter + lockout (`apps/core/ratelimit.py`) in `apps/farm/views.py::farm_login` — tested `tests/test_login_rate_limit.py` |

## 4. Data Classification

| Class | Examples | Handling |
|---|---|---|
| Public | Product journey, certifications (published), QR pages | Redaction-tested serializers (`apps/portal/views.py`) |
| Business confidential | Lots, quantities, suppliers, contracts | Z2/Z3 only; API auth + tenant scoping |
| Sensitive | Lab results (before release), credentials, personal data | Credentials salted-hashed at rest (§5.3); personal KDEs redacted from public journey; access logged |
| Fiscal | Invoices, access keys (SRI) | **Never stored** — references only, redacted publicly (`apps/interop/bridge/mapping.py`, FR-SFT-16) |

## 5. Application Security (Secure SDLC)

### 5.1 Process

- Threat modeling for new trust-boundary changes (lightweight STRIDE per feature) `[VERIFY]` at P3.
- CI gates: `manage.py check`, `makemigrations --check`, `pytest`, `pip-audit`
  (`.github/workflows/ci.yml`). Secret scanning in CI and SAST are **planned, not present** (§11).
- SomaInspect today records **metadata-only** access logs (method, path, status, duration,
  correlation id — `apps/interop/middleware.py`); no payloads are captured, so none can leak.
  The FR-SFT-49 payload-capture store must redact at capture when it lands.
- Replay (SomaInspect) allowed **only** in non-prod (FR-SFT-49).

### 5.2 Secrets & configuration management

- `somafoodtracking/secrets.json` is the **single source of secrets**: `SECRET_KEY`,
  `DATABASE.{HOST,PORT,NAME,USER,PASSWORD}`, `REDIS_URL`, `AI_API_KEY`, `BRIDGE_WEBHOOK_URL`.
- The settings layer (`somafoodtracking/settings.py` + `somafoodtracking/secrets_loader.py`)
  fails closed: missing file or key → `ImproperlyConfigured` with a remediation hint. There are
  **no environment-variable fallbacks** and **no default secret key**.
- PostgreSQL is the only supported database engine (no SQLite fallback). DB credentials never
  appear in the environment of the running application.
- Non-secret runtime knobs may stay on env vars (`SOMA_ENV`, `SOMA_ALLOWED_HOSTS`,
  `SOMA_QTY_TOLERANCE_PCT`, `SOMA_LATE_EVENT_SKEW_HOURS`, `SOMA_FABRIC_*`, `SOMA_AI_API_BASE`,
  `SOMA_AI_MODEL`, `SOMA_AI_TIMEOUT_S`, `SOMA_AI_PROJECT_NAME`) — topology, not credentials.
- `scripts/init_secrets.py` generates the file (standalone, `secrets.token_urlsafe`, mode 0600,
  refuses to overwrite). Rotation = edit the affected key in place (or re-provision) and restart;
  the generator never silently rewrites an existing file.

### 5.3 Cryptography & key management

| Asset | Mechanism | Evidence |
|---|---|---|
| Human passwords (console) | Django default hasher PBKDF2-SHA256, 1,000,000 iterations, per-hash salt (`make_password`) | `tests/test_credential_security.py::TestPasswordHashing` |
| Machine API keys | `soma_<prefix>.<secret>`; only salted PBKDF2-HMAC-SHA256 (200,000 iterations) stored; verification via `hmac.compare_digest` | `apps/identity/models.py`, `tests/test_credential_security.py::TestAPICredentialHashing` |
| Event integrity | SHA-256 hash chain (canonical JSON) | `apps/traceability/domain/hashing.py`, `tests/test_domain_hashing.py` |
| AI prompts at rest | SHA-256 digest only, no raw prompt/PII | `apps/ai/models.py` (ADR-SFT-006 §5) |
| Secret generation | `secrets.token_urlsafe` (64-byte SECRET_KEY, 32-byte DB password) | `scripts/init_secrets.py` |

Key rotation: API credentials are rotatable per tenant (`create_key` + `is_active=False`);
secrets-file values are rotated in place. Automated rotation and a password-complexity policy
remain open (§11).

### 5.4 Transport security (TLS)

- External calls (SOMA AI / Agent Zero) verify TLS fully against the `certifi` CA bundle —
  `apps/ai/adapters.py`. **Verification is never disabled anywhere.**
- HSTS (`max-age=31536000; includeSubDomains`) is emitted whenever `DEBUG` is false
  (`apps/core/security_middleware.py`). Terminate TLS at the reverse proxy in staging/prod;
  internal services bind loopback only (dev Postgres: `127.0.0.1:5433`).
- mTLS between internal services `[VERIFY]` "where feasible" (SEC-SFT-07) — not implemented.

### 5.5 Browser & session hardening

- Cookies: `SESSION_COOKIE_HTTPONLY/SAMESITE=Lax/SECURE` and `CSRF_COOKIE_HTTPONLY/SAMESITE/
  SECURE` (Secure outside dev) — `settings.py`.
- Headers on every response: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy: strict-origin-when-cross-origin`, `Content-Security-Policy`
  (`apps/core/security_middleware.py`, `tests/test_security_headers.py`).
- CSP baseline: `default-src 'self'`; Google Fonts explicitly allowed
  (`fonts.googleapis.com` / `fonts.gstatic.com` — `apps/portal/templates/portal/base.html`).
  **Residual risk:** the portal uses inline styles, one inline theme script and an `onclick`
  handler, so `script-src`/`style-src` include `'unsafe-inline'`. Tightening to nonces/hashes is
  planned (SFT-16 A.8.28 gap); the residual is accepted for the server-rendered portal today.

### 5.6 Brute-force protection

- `apps/core/ratelimit.py`: 5 failed attempts per (username, client IP) inside a 15-minute
  window lock the pair; a successful login clears the counter. The lockout returns HTTP 429 with
  an honest message (`apps/farm/views.py::farm_login`). Cache-backed (local memory in dev,
  Redis in staging/prod — `settings.py::CACHES`). Tests: `tests/test_login_rate_limit.py`.

### 5.7 Dependency hygiene

- Versions pinned by `uv.lock`; installed with `uv sync` in CI. New dependencies need a
  SFT-05 §6 register row (SFT-00 §7).
- Vulnerability gate: `uv run pip-audit` (dev dependency) runs in CI on every push/PR.
  Latest run 2026-12-05: **no known vulnerabilities** in the locked environment
  (the local project package is not published on PyPI and cannot be audited).

## 6. Blockchain/Ledger Security (ADR-SFT-001)

- Fabric channel access limited to the platform adapter identity; no user wallets in v1.
- Anchoring publishes **hashes**, never personal data (privacy-preserving by design).
- Hash-chain in Postgres is the tamper-evidence baseline when the blockchain track is off.

## 7. Audit & Traceability of the Platform Itself (mirrors ISO-EC-05)

- Access logging: every request gets a correlation id, mirrored on the response and logged
  (method, path, status, duration) — `apps/interop/middleware.py`.
- Mutating-call audit trail: `apps/core/models.py::AuditLog` exists (tenant, actor, action,
  target, payload, correlation id) but **no write path is wired yet** — coverage of mutating
  endpoints is 0% today against KPI-SFT §10's 100% target. Tracked as gap G-SEC-02 (§11).
- Audit records: append-only, retained ≥ 7 years `[VERIFY]` legal retention for traceability
  evidence (FSMA 204 class: 24-month+ records `[VERIFY]`).
- Evidence objects content-addressed; export manifests hash-verified (FR-SFT-27).

## 8. Privacy (LOPDP alignment)

| Topic | Rule | Status |
|---|---|---|
| Consumer scans | No personal data collected by default; scan analytics **opt-in per tenant** (FR-SFT-15) | Implemented in design (SFT-02) `[VERIFY]` tenant switch at P3 |
| Purpose limitation | Analytics used only for aggregate engagement stats, documented per tenant | Policy (this doc) |
| Field users | Identity data sourced from Odoo/IdP; access logged | Partial (access log yes; IdP at P2) |
| Personnel KDEs | Never exposed on the public journey | Enforced: `apps/portal/views.py::_REDACT_KEYS`, tested `tests/test_api_events.py` |
| Data subject rights | Export/delete paths for personal data `[VERIFY]` process at P4 | Gap |
| Cross-border | Evidence/ledger data residency per deployment region `[VERIFY]` | Gap |

## 9. Continuity (ISO 22301, mirrors NFR-SFT-06)

- Targets: Postgres PITR + object-storage versioning; RPO ≤ 6 h, RTO ≤ 24 h.
- **Current reality:** the dev database is a single Docker volume (`somafoodtracking-pgdata`)
  with **no automated backup** and no restore drill. Backups/PITR are a gap (SFT-16 A.8.13).
- Fabric network state: channel artifacts + ledger data volumes backed up; rebuild procedure
  documented at P2 (`networkDown.sh`/`startNetwork.sh` are dev-only, not DR).
- Annual DR test (mirrors ISO-EC-02 discipline) `[VERIFY]` scheduling at P6.

## 10. Security KPIs (reported in SFT-12 reviews)

| KPI | Target | Status 2026-12-05 |
|---|---|---|
| Secret leaks in repo/CI | 0 | 0 (secrets.json git-ignored; CI generates it per run) |
| Critical CVEs > 7 days open | 0 | 0 known (pip-audit clean 2026-12-05) |
| Audit-log coverage of mutating endpoints | 100% | **0%** — model exists, write path not wired (G-SEC-02) |
| Tenant isolation test pass rate | 100% | 100% (suite green on PostgreSQL, 108 passed 2026-12-05) |
| Brute-force lockout enforced | yes | yes (SEC-SFT-12) |

## 11. Security gap register

| # | Gap | Evidence | Remediation | Owner |
|---|---|---|---|---|
| G-SEC-01 | API-key `scopes` stored but not enforced per endpoint | `apps/identity/authentication.py` carries scopes; no permission class checks them | Scope-based permission class + negative tests | Security Owner |
| G-SEC-02 | `AuditLog` write path not wired to mutating endpoints | `apps/core/models.py::AuditLog` unused outside migrations | Audit middleware/service on mutating calls (FR-SFT-42) | Platform Owner |
| G-SEC-03 | No secret scanning / SAST in CI — **IMPLEMENTED 2026-12-05** | gitleaks full-history scan job (pinned `zricethezav/gitleaks:v8.30.1`) + ruff security-rules (`--select S`) ratchet job in `.github/workflows/ci.yml`; both verified locally 2026-12-05 | Residual finding surfaced by the new gate: historical AI API key leak (commit `b8e6162d`) — rotate + purge history per `docs/20_SUPPLIER_AND_EXTERNAL_CONTACTS.md` §6 #1; gate stays red until then | Security Owner |
| G-SEC-04 | No automated DB backup / restore drill — **IMPLEMENTED 2026-12-05** (manual run + verified drill) | `scripts/backup_db.sh` + `scripts/restore_db.sh` (executable; credentials read from `secrets.json`, never printed); real drill PASS recorded `docs/18_INCIDENT_RESPONSE_RUNBOOK.md` §11 (dump → scratch restore → identical row counts) | Residual: schedule (cron) + off-site copy + PITR/object storage per §9 | Platform Owner |
| G-SEC-05 | No MFA; OIDC not yet wired | `SomaUser.oidc_subject` empty | IdP with MFA at P2 (SEC-SFT-01) | Platform Owner |
| G-SEC-06 | No incident-response runbook / event triage — **RESOLVED 2026-12-05** | `docs/18_INCIDENT_RESPONSE_RUNBOOK.md`: ISO 27001 A.5.24–A.5.27 aligned — roles/contacts, SEV triage tree, PB-1..4 playbooks (API-key revocation, hash-chain verification, agent/webhook, DB compromise), break-glass (supplies SEC-SFT-04), PIR template + incident register schema | Maintain per runbook §12 | Security Owner |
| G-SEC-07 | No password-complexity policy | password field accepts any length | Policy + IdP policy at P2 | Security Owner |
| G-SEC-08 | CSP allows `'unsafe-inline'` scripts (portal inline theme JS) | `apps/portal/templates/portal/base.html` | Nonce/hash-based CSP | Platform Owner |
| G-SEC-09 | No endpoint protection policy for dev machines holding `secrets.json` — **RESOLVED 2026-12-05** | `docs/19_ENDPOINT_AND_ACCEPTABLE_USE_POLICY.md`: acceptable use (A.5.10), dev-machine baseline incl. FDE + screen lock with verification commands (A.7.9), asset-return/offboarding checklist incl. `secrets.json` removal + `APICredential` revocation (A.5.11) | Per-machine attestation records accumulate from onboarding | Platform Owner |

The full control-by-control mapping (ISO/IEC 27001:2022 Annex A, 93 controls) lives in
`docs/16_ISO_27001_ANNEX_A_CONTROLS.md`; security test evidence is catalogued in
`docs/17_SECURITY_TEST_PLAN.md`.
