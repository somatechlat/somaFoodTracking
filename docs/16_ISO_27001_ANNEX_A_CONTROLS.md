# SFT-16 — ISO/IEC 27001:2022 Annex A Control Mapping (Statement of Applicability)

**Document ID:** SFT-16 · **Version:** 0.1 · **Date:** 2026-12-05
**Status:** Draft · **Owner:** Security Owner · **Next review:** 2027-06-04
**Normative:** ISO/IEC 27001:2022 Annex A (93 controls, 4 themes) · **Related:** SFT-09, SFT-08,
SFT-00, SFT-11, SFT-17
**Evidence rule:** every "Implemented" claim was verified against the cited file, test or
document on 2026-12-05. Anything not verifiable is marked **Partially implemented** or **Gap** —
this document is deliberately conservative (no green-washing).

---

## 1. Purpose & method

This is the working **statement of applicability** for the SomaFoodTracking platform: the 93
Annex A controls of ISO/IEC 27001:2022, each with an applicability decision, concrete SFT
evidence (exact paths), and — for gaps — a recommended remediation. Statuses:

| Status | Meaning |
|---|---|
| Implemented | Control is in force and verifiable in code/tests/docs |
| Partially implemented | Part of the control exists; the remainder is open (noted per row) |
| Not applicable | Justified exclusion (e.g. physical controls at a provider-managed facility) |
| Gap | Control not implemented; remediation recommended |

Scope notes:
- Organizational/people controls that would exist **outside this repository** (contracts, HR
  records, NDAs) cannot be verified here; they are marked **Gap** with the note "attach evidence
  if held outside the repository" rather than assumed.
- The platform runs on a managed container runtime (Docker) with a provider-managed physical
  layer; A.7 exclusions follow the shared-responsibility model and must be revisited if SFT
  procures dedicated infrastructure.

## 2. Coverage summary (2026-12-05)

| Theme | Implemented | Partially | Not applicable | Gap | Total |
|---|---|---|---|---|---|
| A.5 Organizational | 8 | 27 | 1 | 1 | 37 |
| A.6 People | 0 | 0 | 0 | 8 | 8 |
| A.7 Physical | 0 | 1 | 11 | 2 | 14 |
| A.8 Technological | 9 | 16 | 3 | 6 | 34 |
| **Total** | **17** | **44** | **15** | **17** | **93** |

## 3. A.5 — Organizational controls (37)

| # | Control | Status | Evidence (verified) / remediation for gaps |
|---|---|---|---|
| A.5.1 | Policies for information security | Partially implemented | Security policy set: `docs/09_SECURITY_AND_PRIVACY.md`, review cycle + change control `docs/00_QUALITY_MANUAL.md` §5–§6. Open: formal approval record & annual review enforcement |
| A.5.2 | Information security roles and responsibilities | Partially implemented | Role table `docs/00_QUALITY_MANUAL.md` §8 (Security Owner, Compliance Owner…). Open: roles concentrated in the Platform Owner |
| A.5.3 | Segregation of duties | Partially implemented | SoD rule stated: `docs/00_QUALITY_MANUAL.md` §8 / `docs/11_TEST_STRATEGY.md` §7 (author is not sole sign-off of test evidence). Open: not technically enforced |
| A.5.4 | Management responsibilities | Partially implemented | Approval duties `docs/00_QUALITY_MANUAL.md` §8; phase reviews `docs/12_ROADMAP.md`. Open: recorded management reviews |
| A.5.5 | Contact with authorities | Partially implemented | Authority-contact procedure + verified contacts: `docs/20_SUPPLIER_AND_EXTERNAL_CONTACTS.md` §2 (EcuCERT `incidente@ecucert.gob.ec` verified via official RFC 2350 page; AGROCALIDAD/ARCSA published channels cited; CSIRT Ecuador channel marked "to be confirmed"). Open: confirm remaining channels, counsel-defined reporting deadlines |
| A.5.6 | Contact with special interest groups | Partially implemented | Security contact `security@somatech.dev` + coordinated-disclosure intake rules (`docs/20` §3); community/vendor feeds listed (GitHub Advisory DB, PyPI/OSV via `pip-audit`, Django, Odoo). Open: vendor PSIRT channels to be confirmed at time of use — no contact data invented |
| A.5.7 | Threat intelligence | Partially implemented | Threat-intel practice + feed run record: `docs/20` §5 (`uv run pip-audit` CI gate — real output recorded 2026-12-05, 0 known vulns; gitleaks + ruff-S gates `.github/workflows/ci.yml`); triage rule CVSS ≥ 7.0 → `docs/18` §3. Open: broader TI sources, vendor advisory cadence maturity |
| A.5.8 | Information security in project management | Partially implemented | Security requirements as `SEC-SFT-*`/`NFR-SFT-*` (`docs/02_SRS.md`, `docs/09` §3); ADRs `docs/adr/`. Open: threat modeling per feature (`docs/09` §5.1 `[VERIFY]` P3) |
| A.5.9 | Inventory of information and other associated assets | Partially implemented | Data classification `docs/09` §4; dependency register rule `docs/00` §7 + `docs/05_REUSE_AND_SOURCE_STRATEGY.md` §6; `uv.lock`. Open: no inventory of hosts/containers/accounts |
| A.5.10 | Acceptable use of information and other associated assets | Implemented | Acceptable-use policy in force 2026-12-05: `docs/19_ENDPOINT_AND_ACCEPTABLE_USE_POLICY.md` §2 (secrets-handling, no shared accounts, no weakening controls, reporting duty); enforcement §6 |
| A.5.11 | Return of assets | Partially implemented | Asset-return/offboarding checklist incl. `secrets.json` removal + `APICredential.is_active=False` revocation: `docs/19_ENDPOINT_AND_ACCEPTABLE_USE_POLICY.md` §4. Open: no completed offboarding records yet (evidence accumulates at first departure) |
| A.5.12 | Classification of information | Implemented | Scheme `docs/09` §4; enforcement of "Sensitive" class on public journey: `apps/portal/views.py::_REDACT_KEYS`, tested `tests/test_api_events.py::test_journey_redacts_personnel_kdes` |
| A.5.13 | Information transfer | Partially implemented | API contract `docs/07_API_SPECIFICATION.md` + `schemas/`; TLS `apps/ai/adapters.py`; webhook URL secret-protected (`docs/09` §5.2). Open: formal transfer policy |
| A.5.14 | Access control | Implemented | DRF `IsAuthenticated` default (`somafoodtracking/settings.py::REST_FRAMEWORK`); roles `apps/identity/models.py::SomaUser.ROLE_*`; farm membership enforcement `apps/farm/services.py::membership_for`; negative tests `tests/test_farm.py::TestMultiUserAccess`, `tests/test_compliance.py`. Residual: key `scopes` not enforced (G-SEC-01) |
| A.5.15 | Identity management | Partially implemented | Unique usernames (`apps/identity/models.py`), federated subject field `oidc_subject`, inactive-account flag checked at login (`apps/farm/views.py`). Open: IdP federation at P2 (`docs/09` SEC-SFT-01) |
| A.5.16 | Authentication information | Partially implemented | Passwords hashed PBKDF2-SHA256 1M iterations (`tests/test_credential_security.py::TestPasswordHashing`); API secrets salted-hashed `apps/identity/models.py::_hash_secret`; secrets file mode 0600 (`scripts/init_secrets.py`, `tests/test_secrets_config.py`). Open: password-complexity policy (G-SEC-07) |
| A.5.17 | Utility programs | Not applicable | No privileged utility programs in scope; workload runs in a managed container runtime. Revisit if staff gain host-level utilities on production systems |
| A.5.18 | Installation of software on operational systems | Partially implemented | Installs pinned & CI-controlled: `uv sync` from `uv.lock` in `.github/workflows/ci.yml`; migrations reviewed via `makemigrations --check`. Open: image hardening baseline & change approval for prod |
| A.5.19 | Information security in supplier relationships | Partially implemented | Dependency/license review rule `docs/00` §7, register `docs/05` §6 (Apache-2.0 compatibility `docs/05` §7). Open: supplier security clauses |
| A.5.20 | Addressing information security within supplier agreements | Partially implemented | Supplier security annex template + applicability rule: `docs/20_SUPPLIER_AND_EXTERNAL_CONTACTS.md` §4. Open: no annex signed by any supplier yet (Odoo/bridge, AI agent, hosting are the named targets) |
| A.5.21 | Managing information security in the ICT supply chain | Partially implemented | Reproducible locked supply chain (`uv.lock`, `uv sync`), license compatibility gate (`docs/00` §7), CVE gate `pip-audit` in CI. Open: supplier assessment |
| A.5.22 | Monitoring, review and change management of supplier services | Partially implemented | Supplier review cadence (semi-annual critical / annual standard) + review checklist + register schema: `docs/20_SUPPLIER_AND_EXTERNAL_CONTACTS.md` §4.3. Open: first review cycle due 2027-06 |
| A.5.23 | Information security for use of cloud services | Partially implemented | Trust zones & ingress rules `docs/09` §2; DB published on loopback only (127.0.0.1:5433, dev provisioning 2026-12-05); secrets in file not env (`docs/09` §5.2). Open: provider shared-responsibility attestation on file |
| A.5.24 | Information security incident management planning and preparation | Implemented | IR runbook `docs/18_INCIDENT_RESPONSE_RUNBOOK.md` (2026-12-05): scope/objectives §1, roles & contacts incl. `security@somatech.dev` §2, incident register schema §9; break-glass procedure §8 (supplies SEC-SFT-04) |
| A.5.25 | Assessment and decision on information security events | Implemented | Event classification (SEV-1..4) + triage decision tree: `docs/18_INCIDENT_RESPONSE_RUNBOOK.md` §3; escalation/notification duties §2 |
| A.5.26 | Response to information security incidents | Implemented | Containment/eradication/recovery playbooks PB-1..PB-4 (API-key leak → `APICredential` revocation/rotation; hash-chain tamper → `apps/traceability/domain/hashing.py` verification; agent/webhook compromise; DB compromise) + endpoint malware §6: `docs/18_INCIDENT_RESPONSE_RUNBOOK.md` §5–§6 |
| A.5.27 | Learning from information security incidents | Implemented | Blameless PIR template + incident register schema + mandatory PIR for break-glass: `docs/18_INCIDENT_RESPONSE_RUNBOOK.md` §8–§10; corrective actions must land in tracked registers |
| A.5.28 | Collection of evidence | Partially implemented | Tamper-evidence: SHA-256 hash chain `apps/traceability/domain/hashing.py` (tested `tests/test_domain_hashing.py`); content-addressed evidence + hash-verified manifests (`docs/08` §5, FR-SFT-27); correlation IDs `apps/interop/middleware.py`. Open: forensic evidence procedure for incidents |
| A.5.29 | Information security during disruption | Partially implemented | Backup/restore runbooks + **verified restore drill (PASS, 2026-12-05)** recorded `docs/18_INCIDENT_RESPONSE_RUNBOOK.md` §11 (`scripts/backup_db.sh`, `scripts/restore_db.sh`); disruption response folded into the IR runbook. Open: per-service disruption playbooks, scheduled backups + off-site copy |
| A.5.30 | ICT readiness for business continuity | Partially implemented | Backup + restore now real and drill-verified (`scripts/backup_db.sh` / `scripts/restore_db.sh`, drill `docs/18_INCIDENT_RESPONSE_RUNBOOK.md` §11). Open: HA/redundancy still a gap — single Postgres instance (see A.8.14), PITR + off-site storage pending |
| A.5.31 | Legal, statutory, regulatory and contractual requirements | Partially implemented | Regulatory mapping `docs/08_COMPLIANCE_MATRIX.md` with `[VERIFY]` policy (`docs/00` §5); LOPDP alignment `docs/09` §8. Open: counsel confirmation |
| A.5.32 | Intellectual property rights | Implemented | Apache-2.0 `LICENSE` + `NOTICE`; reuse/license register `docs/05_REUSE_AND_SOURCE_STRATEGY.md`; compatibility rule `docs/00` §7 |
| A.5.33 | Protection of records | Partially implemented | Hash-chained, immutable-by-convention events (`apps/traceability/domain/hashing.py`); evidence manifests FR-SFT-27. Open: retention schedule (`docs/09` §7 `[VERIFY]`) + backup (A.8.13) |
| A.5.34 | Privacy and protection of PII | Partially implemented | LOPDP design `docs/09` §8; no personal data on public journey (`apps/portal/views.py::_REDACT_KEYS`); AI stores prompt digests only (`apps/ai/models.py::prompt_digest`); scans opt-in (FR-SFT-15). Open: data-subject-rights process `[VERIFY]` P4 |
| A.5.35 | Independent review of information security | Gap | No independent security review performed. External auditor read access defined (`docs/00` §8). Remediation: external review/certification audit |
| A.5.36 | Compliance with policies, rules and standards for information security | Partially implemented | CI enforcement (`check`, `makemigrations --check`, `pytest`, `pip-audit` — `.github/workflows/ci.yml`); ruff configured (`pyproject.toml`). Open: periodic compliance review |
| A.5.37 | Documented operating procedures for information security | Partially implemented | Run material: `README.md`, `docs/foodtraze-network-LOCAL-FIXES.md`, `scripts/init_secrets.py` usage docstring. Open: backup/restore & secret-rotation runbooks |

## 4. A.6 — People controls (8)

Note: employment-level evidence (contracts, HR records) may exist outside this repository and
cannot be verified here; all eight are therefore reported as gaps until such evidence is
attached.

| # | Control | Status | Evidence / remediation |
|---|---|---|---|
| A.6.1 | Screening | Gap | No documented background-check procedure. Remediation: screening policy proportional to data access |
| A.6.2 | Terms and conditions of employment | Gap | No terms/security clauses on file. Remediation: add confidentiality & security responsibilities |
| A.6.3 | Information security awareness, education and training | Gap | No training program. Remediation: onboarding security briefing + annual refresh |
| A.6.4 | Disciplinary process | Gap | No disciplinary process. Remediation: define aligned with employment terms |
| A.6.5 | Responsibilities after termination or change of employment | Gap | No offboarding procedure. Remediation: checklist incl. `APICredential.is_active=False` (`apps/identity/models.py`) and secrets-file removal |
| A.6.6 | Confidentiality or non-disclosure agreements | Gap | No NDAs on file. Remediation: NDAs for all with data access (incl. agent operators) |
| A.6.7 | Remote working | Gap | No remote-work policy although development happens on endpoint machines. Remediation: policy + endpoint requirements (ties to A.7.9) |
| A.6.8 | Information security event reporting | Gap | No published reporting channel. Remediation: security contact + internal reporting path |

## 5. A.7 — Physical controls (14)

Justification for exclusions: SFT operates no office or data center — the workload runs on a
managed container runtime and any hosted environment is provider-managed. Physical controls are
the hosting provider's responsibility under shared responsibility. These "Not applicable"
decisions must be revisited if SFT procures dedicated premises or equipment.

| # | Control | Status | Evidence / remediation |
|---|---|---|---|
| A.7.1 | Physical security perimeters | Not applicable | Provider-managed facility (see justification above) |
| A.7.2 | Physical entry | Not applicable | Provider-managed facility; no operated premises |
| A.7.3 | Securing offices, rooms and facilities | Not applicable | No operated offices |
| A.7.4 | Physical security monitoring | Not applicable | Provider-managed |
| A.7.5 | Protecting against physical and environmental threats | Not applicable | Provider-managed |
| A.7.6 | Working in secure areas | Not applicable | No secure areas operated |
| A.7.7 | Clear desk and clear screen | Gap | No policy for remote workplaces (screens/passwords on shared spaces). Remediation: short clear-desk rule for remote work |
| A.7.8 | Equipment siting and protection | Not applicable | Provider-managed |
| A.7.9 | Security of assets off-premises | Partially implemented | Mandatory endpoint baseline (FDE, ≤ 5-min screen lock, firewall, updates) with per-requirement verification commands + secrets hygiene for `somafoodtracking/secrets.json`: `docs/19_ENDPOINT_AND_ACCEPTABLE_USE_POLICY.md` §3; remote-work rules §5. Open: per-machine attestation records |
| A.7.10 | Storage media | Not applicable | Provider/host-managed volumes (e.g. Docker volume `somafoodtracking-pgdata`); disposal handled at host level |
| A.7.11 | Supporting utilities | Not applicable | Provider-managed |
| A.7.12 | Cabling security | Not applicable | Provider-managed |
| A.7.13 | Equipment maintenance | Not applicable | Provider-managed |
| A.7.14 | Secure disposal or re-use of equipment | Gap | No media-sanitization procedure for endpoints that held secrets. Remediation: disposal checklist (crypto-erase / secure wipe) |

## 6. A.8 — Technological controls (34)

| # | Control | Status | Evidence (verified) / remediation for gaps |
|---|---|---|---|
| A.8.1 | User endpoint devices | Gap | No endpoint management for machines holding `somafoodtracking/secrets.json`. Remediation: endpoint policy/MDM (ties to A.7.9) |
| A.8.2 | Privileged access rights | Partially implemented | Admin gated by `is_superuser` (`apps/identity/models.py::has_perm`); admin account seeded with hashed password (`apps/core/management/commands/seed_demo.py`). Open: break-glass procedure (`docs/09` SEC-SFT-04 `[VERIFY]`), privilege review |
| A.8.3 | Information access restriction | Implemented | `IsAuthenticated` default (`somafoodtracking/settings.py`), tenant binding via `apps/identity/authentication.py` (auth result carries tenant), per-farm membership checks `apps/farm/services.py`; negative tests `tests/test_farm.py`, `tests/test_compliance.py`, `tests/test_api_events.py` |
| A.8.4 | Access to source code | Partially implemented | Repository access control via GitHub ACLs (outside repo); CI test gate on PRs (`.github/workflows/ci.yml`). Open: documented branch-protection requirement `[VERIFY]` |
| A.8.5 | Secure authentication | Partially implemented | Hashed passwords (1M-iter PBKDF2), constant-time key verification (`hmac.compare_digest`, `apps/identity/models.py::verify`), session/CSRF cookie hardening + CSRF token in forms (`apps/farm/templates/farm/login.html`), brute-force lockout `apps/core/ratelimit.py` (tested `tests/test_login_rate_limit.py`). Open: MFA (G-SEC-05) |
| A.8.6 | Capacity management | Gap | No capacity/monitoring thresholds; REQ-26 performance unverified (`docs/14` §7). Remediation: metrics + load testing |
| A.8.7 | Protection against malware | Partially implemented | Dependency CVE gate (`pip-audit` in CI), locked installs (`uv.lock`). Open: endpoint AV/EDR |
| A.8.8 | Management of technical vulnerabilities | Implemented | `uv run pip-audit` dev dependency + CI gate (`.github/workflows/ci.yml`); result recorded in `docs/17_SECURITY_TEST_PLAN.md` §5 (0 known vulnerabilities, 2026-12-05) |
| A.8.9 | Configuration management | Partially implemented | Fail-closed settings (`somafoodtracking/secrets_loader.py` raises on missing keys), `manage.py check` CI gate, strict DB config. Open: documented hardening baseline for host & images |
| A.8.10 | Information deletion | Gap | No deletion/retention-disposal policy or code path. Remediation: retention schedule + deletion jobs (ties to A.5.33) |
| A.8.11 | Data masking | Implemented | Public journey redacts personnel KDEs (`apps/portal/views.py::_REDACT_KEYS`, tested `tests/test_api_events.py::test_journey_redacts_personnel_kdes`); fiscal access keys redacted (`apps/interop/bridge/mapping.py`); AI stores digests only (`apps/ai/models.py`) |
| A.8.12 | Data leakage prevention | Gap | No DLP; secret scanning not in CI (G-SEC-03). Remediation: gitleaks + SAST gates; egress policy |
| A.8.13 | Information backup | Gap | Dev DB is a single Docker volume (`somafoodtracking-pgdata`) with no automated backup (G-SEC-04). Remediation: PITR + object storage + restore drill per `docs/09` §9 |
| A.8.14 | Redundancy of information processing facilities | Gap | Single-instance deployment (one Postgres container). Remediation: replica/HA per REQ-28 |
| A.8.15 | Logging | Implemented | Correlation-ID + structured access log on every request (`apps/interop/middleware.py::InspectMiddleware`), Django request logging; tested `tests/test_middleware.py` |
| A.8.16 | Monitoring activities | Partially implemented | Logs + correlation IDs exist (A.8.15). Open: alerting/monitoring stack and log review process |
| A.8.17 | Clock synchronization | Partially implemented | UTC storage/comparison (`somafoodtracking/settings.py` `TIME_ZONE="UTC"`, `USE_TZ=True`; `docs/07` §2). Open: host NTP attestation (provider OS default) |
| A.8.18 | Use of privileged utility programs | Not applicable | No privileged utility use in scope; same justification as A.5.17 |
| A.8.19 | Installation of software on operational systems | Partially implemented | See A.5.18 (CI-pinned installs). Open: prod image change control |
| A.8.20 | Networks security | Implemented | `ALLOWED_HOSTS` allowlist (`somafoodtracking/settings.py`); hardening headers incl. CSP + `frame-ancestors 'none'` (`apps/core/security_middleware.py`, tested `tests/test_security_headers.py`); DB port loopback-only (127.0.0.1:5433); zone ingress rules `docs/09` §2 |
| A.8.21 | Security of network services | Partially implemented | Verified TLS to external services (`apps/ai/adapters.py` + `certifi`); internal services loopback-bound. Open: TLS/mTLS between internal services (`docs/09` SEC-SFT-07) |
| A.8.22 | Segregation of networks | Partially implemented | Dedicated container + volume per stack (`somafoodtracking-postgres` / `somafoodtracking-pgdata`, provisioned 2026-12-05); trust zones `docs/09` §2. Open: host firewall/network segmentation `[VERIFY]` |
| A.8.23 | Web filtering | Not applicable | No user web-browsing infrastructure in scope (server has no interactive browsing) |
| A.8.24 | Use of cryptography | Implemented | Password hashing PBKDF2-SHA256 1M iter; API secrets salted PBKDF2-HMAC-SHA256 200k iter; SHA-256 hash chain; `secrets.token_urlsafe` generation; TLS via `certifi` CA bundle — `apps/identity/models.py`, `apps/traceability/domain/hashing.py`, `scripts/init_secrets.py`, `apps/ai/adapters.py`; all asserted in `tests/test_credential_security.py`, `tests/test_domain_hashing.py`, `tests/test_secrets_config.py` |
| A.8.25 | Secure development life cycle | Partially implemented | TDD discipline + CI gates + change control (`docs/00` §6, `docs/11_TEST_STRATEGY.md`); security requirements in `docs/02`. Open: threat modeling per feature, SAST |
| A.8.26 | Application security requirements | Implemented | `SEC-SFT-*` controls `docs/09` §3; NFRs `docs/02_SRS.md`; schema-first validation (`schemas/`, FR-SFT-51); RFC 9457 problem+json errors (`apps/core/api.py::problem_exception_handler`, wired `somafoodtracking/settings.py::EXCEPTION_HANDLER`) |
| A.8.27 | Secure system architecture and engineering principles | Partially implemented | Bounded contexts + trust zones (`docs/03_SYSTEM_ARCHITECTURE.md`, `docs/09` §2), ADRs `docs/adr/`, defense in depth (headers, CSP, lockout, fail-closed config). Open: CSP `'unsafe-inline'` residual (G-SEC-08) |
| A.8.28 | Secure coding | Partially implemented | Django ORM parameterization only (no `.raw()`/`.extra()` in `apps/`), DRF serializer validation, constant-time secret comparison, fail-closed config. Open: SAST gate, CSP nonce migration (G-SEC-08) |
| A.8.29 | Security testing in development and acceptance | Implemented | Security suites: `tests/test_security_headers.py` (6), `tests/test_login_rate_limit.py` (8), `tests/test_credential_security.py` (7), `tests/test_secrets_config.py` (16), `tests/test_middleware.py` (3) + isolation/redaction tests `tests/test_api_events.py`; CI gate runs them every push; plan `docs/17_SECURITY_TEST_PLAN.md` |
| A.8.30 | Outsourced development | Not applicable | Development is in-house (Platform Owner + first-party AI agents); no outsourced supplier writes code |
| A.8.31 | Separation of development, test and production environments | Partially implemented | `SOMA_ENV` topology switch (`somafoodtracking/settings.py`); per-deployment `secrets.json`; CI uses an isolated `postgres:16` service DB (`.github/workflows/ci.yml`); tests use a separate test database (pytest-django). Open: production environment not yet deployed |
| A.8.32 | Change management | Partially implemented | Version control + required CI checks + documented change-control rules (`docs/00` §6). Open: recorded change approvals per release |
| A.8.33 | Test information | Implemented | All fixtures synthetic (`tests/conftest.py`, demo tenant in `apps/core/management/commands/seed_demo.py`); no production data in tests (`docs/11` §8) |
| A.8.34 | Protection of information systems during audit testing | Partially implemented | Auditors get read-only access (`docs/00` §8); no production system exists yet to protect during testing. Open: audit-testing rules once prod is live |

## 7. Gap remediation roadmap

Security-relevant gaps are tracked as **G-SEC-01..09** in `docs/09_SECURITY_AND_PRIVACY.md` §11;
the people/physical/organizational gaps above (A.5.5–A.5.7, A.5.10, A.5.20, A.5.22, A.5.24–27,
A.5.35, A.6.*, A.7.7, A.7.9, A.7.14) are policy deliverables recommended for the P3–P6 phases
(`docs/12_ROADMAP.md`). Priority order:

1. **G-SEC-02/G-SEC-01** — audit-log write path and scope enforcement (evidence integrity).
2. **G-SEC-04** — backups + restore drill (data availability).
3. **G-SEC-06** — incident-response runbook + security contact (A.5.5/A.5.24–27 cluster).
4. **G-SEC-05** — OIDC + MFA (A.8.5).
5. **G-SEC-03/G-SEC-08** — secret scanning/SAST gates and CSP nonce migration.
6. Policy pack: AUP, NDAs, training, screening, remote-work/endpoint rules (A.6 cluster).
