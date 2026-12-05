# SFT-17 — Security Test Plan & Evidence

**Document ID:** SFT-17 · **Version:** 0.1 · **Date:** 2026-12-05
**Status:** Draft · **Owner:** Security Owner · **Next review:** 2027-06-04
**Normative:** ISO/IEC/IEEE 29128 / 29119 test discipline · **Related:** SFT-11 (test strategy),
SFT-09 (controls), SFT-16 (Annex A mapping), `tests/` (evidence)

---

## 1. Purpose

Catalogue the security test evidence that backs the SFT-09 / SFT-16 control claims, and define
the regression plan for the security-relevant behavior. This document is the evidence appendix
of SFT-11 §5 ("Security & Privacy Testing"); the normal suite is the gate — every security test
runs in CI on every push (`.github/workflows/ci.yml`).

## 2. Security test inventory (verified 2026-12-05)

Full suite: **108 passed, 1 skipped** (`uv run pytest -q`, PostgreSQL 16) — 109 tests collected,
the skip being the `live`-marked test that hits the real SOMA AI agent (`SOMA_AI_LIVE=1`).

| Test file | Tests | Proves | Annex A / control |
|---|---|---|---|
| `tests/test_secrets_config.py` | 16 | Secrets file fails closed (missing file/key → `ImproperlyConfigured` naming the key); generator writes required structure with mode 0600, strong randomness, refuses overwrite, empty AI key is an empty value not a fallback | A.5.16, A.8.9, A.8.24 / SEC-SFT-06 |
| `tests/test_credential_security.py` | 7 | Default password hasher is strong (PBKDF2-SHA256 ≥ 600k iterations — actual: 1,000,000); per-hash salts; `SomaUser` stores hashes only; `APICredential` stores a salted PBKDF2 digest (not the secret, not a bare SHA-256), distinct salts per key, `verify()` round-trip + rejection | A.5.16, A.8.5, A.8.24 / SEC-SFT-02 |
| `tests/test_login_rate_limit.py` | 8 | Lockout at threshold even with the correct password (HTTP 429, honest message, no session); success resets the window; per (username, IP) isolation; GETs not counted; state is cache-backed | A.8.5 / SEC-SFT-12 |
| `tests/test_security_headers.py` | 6 | nosniff, X-Frame-Options DENY, Referrer-Policy and CSP on portal/login/API responses; HSTS exactly when `DEBUG=False`; CSP permits the portal's Google Fonts + inline styles | A.8.20, A.8.27 / SEC-SFT-11 |
| `tests/test_middleware.py` | 3 | Correlation-ID on every response; dev CORS path cannot 500 on login POSTs/OPTIONS preflight | A.8.15 / SEC-SFT-10 |
| `tests/test_api_events.py` | 9 | Chain links per tenant; public journey redacts personnel KDEs (FR-SFT-16); validation errors are RFC 9457 problem+json; idempotent replay; late-event quarantine | A.5.12, A.5.14, A.8.11, A.8.26 |
| `tests/test_farm.py` | 9 | Role matrix (owner/manager/worker/viewer) enforced; outsider cannot see farms; real console login path | A.5.14, A.8.3 / SEC-SFT-03 |
| `tests/test_compliance.py` | 11 | Console role separation (worker vs owner) on compliance surfaces; traceability-plan access control | A.5.14, A.8.3 |
| `tests/test_domain_hashing.py` | 4 | Hash chain determinism, tamper detection, canonical JSON | A.8.24 / SEC-SFT-02 |
| `tests/test_ai.py` | 11 | Agent client speaks the real protocol; missing key fails **honestly** pointing at `secrets.json`; error paths never fabricate | A.8.26 / SEC-SFT-06 |

## 3. Authentication & credential matrix

| Path | Mechanism | Positive test | Negative test |
|---|---|---|---|
| Farm console (session) | username + password, `check_password` against PBKDF2-SHA256 | `tests/test_farm.py::login`, `tests/test_login_rate_limit.py` | `tests/test_middleware.py` (bad creds re-render), `tests/test_login_rate_limit.py` (lockout) |
| REST API (machine) | `Authorization: Bearer soma_<prefix>.<secret>` | `tests/test_api_events.py` (api_key fixture via `APICredential.create_key`) | `tests/test_credential_security.py` (wrong/empty secret rejected) |
| Secrets file | JSON, mode 0600, single source | `tests/test_secrets_config.py` | `tests/test_secrets_config.py` (missing file/keys fail closed) |

## 4. Crypto verification

| Claim | Method | Result 2026-12-05 |
|---|---|---|
| Password work factor | `identify_hasher(make_password(...))` iterations ≥ 600k | PBKDF2-SHA256, 1,000,000 iterations |
| Per-hash salting | identical passwords → different encodings | pass |
| API key at rest | stored fields never contain the raw secret; digest ≠ secret ≠ `sha256(secret)` | pass |
| Constant-time compare | `hmac.compare_digest` in `apps/identity/models.py::verify` (code inspection) | pass |
| Tamper evidence | hash-chain verify/tamper tests | pass |
| TLS | `ssl.create_default_context(cafile=certifi.where())` in `apps/ai/adapters.py`; verification never disabled (code inspection) | pass |

## 5. Dependency vulnerability check record

| Date | Command | Scope | Result |
|---|---|---|---|
| 2026-12-05 | `uv run pip-audit` | locked environment (`uv.lock`, incl. dev group) | **No known vulnerabilities.** The local project package is not on PyPI and cannot be audited (expected). |

`pip-audit` is a dev dependency (`pyproject.toml`) and a CI gate (`.github/workflows/ci.yml`,
"Dependency vulnerability gate"). Re-run record is appended here per release (SFT-09 SEC-SFT-09).

## 6. Regression plan (each security change)

1. Full suite must stay green on PostgreSQL (`uv run pytest -q`) — including all pre-existing
   farm-console session tests (behavior-preservation requirement, SFT-09 SEC-SFT-05/12).
2. New control → new failing test first (TDD), then implementation.
3. Header/cookie changes → extend `tests/test_security_headers.py`; verify rendering of
   `apps/portal/templates/` is not broken (manual smoke of `/`, `/t/DEMO-LOT-001`, `/farm/login`).
4. `manage.py check` and `makemigrations --check` remain green.

## 7. Planned security tests (mapped to gaps)

| Gap | Planned test |
|---|---|
| G-SEC-01 (scope enforcement) | negative tests: key with `events:write` rejected on non-write endpoints |
| G-SEC-02 (audit write path) | every mutating API call creates an `AuditLog` row with correlation id |
| G-SEC-03 (secret scanning) | CI gate; test that `secrets.json` is git-ignored (`git check-ignore`) |
| G-SEC-04 (backup) | restore drill test (pg_dump/restore into fresh container) |
| G-SEC-08 (CSP nonce) | CSP contains no `'unsafe-inline'` for script-src; portal still renders |
