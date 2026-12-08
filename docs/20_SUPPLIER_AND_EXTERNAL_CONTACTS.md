# SFT-20 — Supplier Security & External Contacts

**Document ID:** SFT-20 · **Version:** 1.0 · **Date:** 2026-12-05
**Status:** In force · **Owner:** Security Owner (holder: Platform Owner, `docs/00_QUALITY_MANUAL.md` §8)
**Next review:** 2027-06-04
**Normative:** ISO/IEC 27001:2022 **A.5.5** (contact with authorities), **A.5.6** (contact with
special interest groups), **A.5.7** (threat intelligence), **A.5.20** (security in supplier
agreements), **A.5.22** (monitoring/review of supplier services); cross-ref A.5.19/A.5.21/A.5.23
**Evidence rule:** every organization named here is real and public; every contact detail is either
cited to its official public source (with the date it was verified, 2026-12-05) or explicitly
marked **contact to be confirmed**. No contact data is invented. This document is not legal advice
(`[VERIFY]` counsel items are marked).

---

## 1. Purpose & scope

Defines how SomaFoodTracking interacts with external parties on security matters: regulatory and
sector authorities, national incident-response teams, vulnerability reporters, security
communities, and suppliers (Odoo ERP / bridge, SOMA AI agent, hosting, tooling). Companion
documents: `docs/18_INCIDENT_RESPONSE_RUNBOOK.md` (when to contact), `docs/19_ENDPOINT_AND_ACCEPTABLE_USE_POLICY.md`
(personnel obligations).

## 2. Authority contacts procedure (A.5.5)

**Procedure.** Only the Security Owner (or Platform Owner) contacts authorities. Before reporting:
capture the facts per `docs/18` §3 and §7 (timeline, affected assets, exposure window — never send
secret values). The report states: who we are, what happened, when detected, scope, actions taken,
contact person (`security@somatech.dev`). Log the contact in the incident register
(`docs/18` §9). Re-verify every contact channel before use and record the verification date.

| Authority (official name) | Role | Verified public contact | Source / status (2026-12-05) |
|---|---|---|---|
| **EcuCERT** — Centro de Respuesta a Incidentes Informáticos de ARCOTEL (Agencia de Regulación y Control de las Telecomunicaciones) | Sector CERT (telecom); incident coordination & information exchange | `incidente@ecucert.gob.ec` · www.ecucert.gob.ec | Verified: official RFC 2350 page (ecucert.gob.ec/rfc2350/, v1.2, 2026-05-21) · Phone: **to be confirmed** |
| **CSIRT Ecuador** — national CSIRT, Ministerio de Telecomunicaciones y de la Sociedad de la Información (MINTEL) | National CSIRT (scope: all sectors); created by Acuerdo Ministerial MINTEL-MINTEL-2023-0009; member of CSIRT Américas since 2023-11-06 | **Contact to be confirmed** (no verified channel as of 2026-12-05) | Verified identity: MINTEL official bulletin (telecomunicaciones.gob.ec, 2023-11-08) |
| **AGROCALIDAD** — Agencia de Regulación y Control Fito y Zoosanitario | Sector authority: phytosanitary/animal health and food safety in primary production (food-traceability regulator) | Atención: `atencionalusuario@agrocalidad.gob.ec` · Tel. 1800 247600 / (02) 3828 860 · www.agrocalidad.gob.ec | Verified: agrocalidad.gob.ec + gob.ec official services portal (2024-07-18) · **Dedicated security-incident channel: to be confirmed** |
| **ARCSA** — Agencia Nacional de Regulación, Control y Vigilancia Sanitaria | Sector authority: sanitary control of processed food products and related goods | Channels published by gob.ec (2024-07-18): Tel. 593 04 3727 440; `Vigilancia.alimentos@controlsanitario.gob.ec` — **re-verify before use** | Verified listing: gob.ec official services portal · **Dedicated security-incident channel: to be confirmed** |
| **SPDP** — Superintendencia de Protección de Datos Personales | Ecuador's data-protection authority (LOPDP arts. 4, 75–77; supervises/sanctions LOPDP compliance) | **Contact to be confirmed** · www.spdp.gob.ec | Verified identity/role: spdp.gob.ec · LOPDP breach-notification duties & timeline: `[VERIFY]` counsel |

Notification triggers and deadlines live in `docs/18` §2. Personal-data breaches additionally
require notifying affected data subjects per LOPDP `[VERIFY]` counsel-defined timeline.

## 3. Vulnerability reporting & security communities (A.5.6)

**Our security contact:** `security@somatech.dev` (somatech.dev, our own company). Published in
this document and in `docs/18` §2. Intake rules:

- Acknowledge within 2 business days; triage per `docs/18` §3 within 5 business days.
- Coordinated disclosure: we agree a publication date with the reporter (default ≤ 90 days),
  credit the reporter unless anonymity is requested, and never pursue legal action against
  good-faith research conducted within these rules.
- Reports must never include live secret values — reference the location (commit SHA, file, URL
  path) instead.

**Groups and feeds we follow (special-interest contacts):**

| Group / feed | Use | Contact status |
|---|---|---|
| GitHub Advisory Database (advisories.github.com) | dependency advisories (also surfaced by Dependabot on the repo) | public feed |
| PyPI / OSV advisories via `pip-audit` | our dependency CVE gate (§5) | public feed |
| Django security releases (docs.djangoproject.com/security) | framework patches | published process · PSIRT e-mail **to be confirmed before use** |
| Odoo security policy (www.odoo.com/security) | ERP-side vulnerabilities affecting the bridge seam | vendor policy page · security contact **to be confirmed before use** |
| Agent Zero / `agente.soma.lat` provider | AI-agent channel vulnerabilities | vendor contact **to be confirmed** |

Rule (no invented data): never guess a vendor security address — look it up on the vendor's
official security page at the time of reporting and record where it was found.

## 4. Supplier security annex (A.5.20) & service review (A.5.22)

### 4.1 When the annex is required

Any external party that (a) processes SomaFoodTracking/tenant data, (b) holds credentials for our
systems, or (c) connects to the platform (API/bridge/agent): at minimum the **Odoo ERP & bridge**
operator, the **SOMA AI agent** provider, **hosting/cloud** providers, and any tooling vendor with
repository or production access. Suppliers without data/access (e.g. pure OSS libraries) are
covered by the dependency process (§5) instead.

### 4.2 Annex template (attach to the supplier agreement)

```markdown
## Information Security Annex — SomaFoodTracking (somatech.dev)

1. Scope & data: which SFT data classes (docs/09 §4) the supplier handles; purpose limitation.
2. Subprocessors: full list; written notice ≥ 30 days before changes; flow-down of this annex.
3. Credentials & secrets: per-party credentials only (no sharing); secrets stored hashed/encrypted;
   rotation on personnel change or suspected exposure; SFT API keys are scoped and revocable.
4. Security baseline: ISO/IEC 27001 certification or equivalent controls; encryption in transit
   (TLS ≥ 1.2, verification never disabled) and at rest for confidential data; FDE on endpoints
   holding SFT data (docs/19 §3).
5. Vulnerability management: documented process; critical CVEs affecting SFT patched ≤ 7 days.
6. Incident notification: supplier notifies security@somatech.dev ≤ 24 h after becoming aware of
   an incident affecting SFT data or systems; full cooperation in triage/PIR (docs/18).
7. Personnel: confidentiality obligations (NDA) for everyone with access; screening proportional
   to data sensitivity (A.6.1).
8. Audit & assurance: right to receive current attestations (SOC 2 / ISO certificate) and to
   assess on reasonable notice; findings tracked to closure.
9. Availability: backup/DR commitments consistent with RPO ≤ 6 h / RTO ≤ 24 h (docs/09 §9).
10. Exit: data return/export in open format + certified deletion ≤ 30 days after termination;
    credential revocation on the last day (docs/19 §4).
11. Review: annual (semi-annual for critical suppliers — §4.3); material change triggers out-of-band review.
```

### 4.3 Supplier review cadence (A.5.22)

| Supplier class | Cadence | Review checklist |
|---|---|---|
| Critical (hosting/cloud, AI agent, bridge/Odoo operator) | Semi-annual + on renewal or material change | incidents since last review · advisories/CVEs affecting their components (`uv run pip-audit`, §5) · SLA/uptime · subprocessor changes · attestation currency · open annex findings |
| Standard (tooling with data or credential access) | Annual + on renewal | same checklist, attestations on request |

Register: one row per supplier in `docs/10_RISK_REGISTER.md` (name, class, data classes, annex
signed y/n + date, last review, next review, findings). Owner: Platform Owner. First cycle is due
2027-06; until annexes are signed, suppliers with data access are recorded as open risk rows —
this template is the remediation, not the evidence of a signed contract.

## 5. Threat-intelligence practice (A.5.7)

| Input | Tool / source | Cadence | Owner |
|---|---|---|---|
| Dependency CVEs (Python) | `uv run pip-audit` against `uv.lock` — CI gate on every push/PR (`.github/workflows/ci.yml`) | continuous (CI) + weekly local run | Platform Owner |
| Dependency CVEs (TypeScript clients) | `npm audit` / advisory feed (deps locked in `soma-ts/package-lock.json`) | on release + monthly | Platform Owner |
| Leaked credentials | gitleaks full-history scan, CI (`.github/workflows/ci.yml`, G-SEC-03) | every push/PR | Security Owner |
| Code-level weaknesses | ruff security rules (`--select S`) ratchet in CI (G-SEC-03) | every push/PR | Security Owner |
| Framework/vendor advisories | Django security releases, GitHub Advisory DB, vendor pages (§3) | weekly | Security Owner |

Triage rule: CVSS ≥ 7.0 or known exploitation → SEV-3 minimum (`docs/18` §3); critical findings in
our dependencies are fixed ≤ 7 days (KPI `docs/09` §10). Every triage decision (including "not
applicable, because …") is recorded.

**Feed run record — 2026-12-05** (`export PATH="$HOME/.local/bin:$PATH" && uv run pip-audit`,
verbatim):

```
No known vulnerabilities found
Name             Skip Reason
---------------- -------------------------------------------------------------------------------
somafoodtracking Dependency not found on PyPI and could not be audited: somafoodtracking (0.1.0)
```

Interpretation: zero known vulnerabilities in the locked dependency set; the local project package
itself is unpublished on PyPI and therefore not auditable by this tool (its code is covered by the
SAST gate instead).

## 6. Standing security issues (honest register)

| # | Issue | Status | Required action |
|---|---|---|---|
| 1 | **CRITICAL — AI API key leaked in git history.** Commit `b8e6162d` of `somafoodtracking/settings.py` contained a hardcoded dev-fallback `AI_API_KEY` for `agente.soma.lat`. Detected 2026-12-05 by the gitleaks gate (G-SEC-03). | **History purged 2026-12-05** — `git filter-repo --replace-text` rewrite force-pushed to `main`; verified: 0 occurrences in the full remote history, old commits unreachable and not served by GitHub. **Provider-side key rotation: accepted risk by the owner** (decision recorded 2026-12-05 — the agent-side key is out of scope for rotation). | Optional follow-up: rotate the key at the provider if it is ever reused outside the owner's own tooling; the CI gitleaks gate must stay green — never weaken it. |
| 2 | Documentation false positive: gitleaks flags the example UUID in `docs/07_API_SPECIFICATION.md` §4 (Idempotency-Key sample) as a generic API key. | Accepted FP | Allowlisted in the CI gitleaks config (path + exact value); no action beyond re-check if the doc sample changes. |

Contact for issue #1 and for anything in this document: `security@somatech.dev`.

## 7. Maintenance

Reviewed with `docs/18`/`docs/19` annually (next 2027-06-04) and whenever a supplier enters/leaves
or an authority contact is used (record the verification date then). Owner: Security Owner.
