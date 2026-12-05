# SFT-18 — Incident Response Runbook

**Document ID:** SFT-18 · **Version:** 1.0 · **Date:** 2026-12-05
**Status:** Approved for use · **Owner:** Security Owner (holder: Platform Owner, `docs/00_QUALITY_MANUAL.md` §8)
**Next review:** 2027-06-04, and after every SEV-1/SEV-2 incident (whichever is sooner)
**Normative:** ISO/IEC 27001:2022 **A.5.24–A.5.27** (incident planning, assessment, response, learning);
cross-ref A.5.28 (evidence), A.5.29/A.5.30 (disruption/continuity), LOPDP (personal-data breaches)
**Closes:** G-SEC-06 (`docs/09_SECURITY_AND_PRIVACY.md` §11); supplies the break-glass procedure
referenced by SEC-SFT-04
**Verified against code:** 2026-12-05 — every file path and command below was checked against the
repository and executed where marked.

---

## 1. Scope & objectives (A.5.24)

In scope: the SomaFoodTracking platform (SomaCore APIs, portal, console, SomaInspect), the
PostgreSQL 16 data store (`somafoodtracking-postgres` container), the SOMA AI / Agent Zero
integration (`agente.soma.lat`), the SOMATECH-ODOO-BRIDGE channel, `somafoodtracking/secrets.json`
on developer/ops hosts, and the SomaFoodTracking git repository.

Objectives, in priority order:

1. Protect the **integrity of traceability evidence** (the hash chain and CTE/KDE records are the
   product's core promise).
2. Protect **tenant data confidentiality** (multi-tenant; treat any cross-tenant exposure as SEV-1).
3. Restore **trusted service** within RTO ≤ 24 h (targets in `docs/09` §9).
4. Preserve **evidence** for PIR and, where required, for authorities (`docs/20_SUPPLIER_AND_EXTERNAL_CONTACTS.md` §2).

## 2. Roles & contacts

| Role | Holder / address | Responsibility during an incident |
|---|---|---|
| Incident Commander (IC) | Security Owner (holder: Platform Owner) | Declares severity, owns the response, approves containment |
| Communications | Platform Owner | Internal updates; authority/vendor contact per `docs/20` §2 |
| Technical lead | Platform Owner | Containment/eradication/recovery execution |
| Vulnerability intake | `security@somatech.dev` | External reports (coordinated disclosure, `docs/20` §3) |
| Evidence custodian | Security Owner | Log/backup preservation (§7) |

Escalation: any team member who suspects an incident notifies the IC immediately (do not wait for
certainty — mis-triage is acceptable, silence is not). The IC opens an incident register entry
(§9) at first suspicion.

External notification duties (details and verified contacts: `docs/20_SUPPLIER_AND_EXTERNAL_CONTACTS.md` §2):

| Trigger | Notify | Deadline |
|---|---|---|
| Incident affecting telecom/Internet infrastructure or requesting national-CERT assistance | EcuCERT (ARCOTEL) `incidente@ecucert.gob.ec` | As agreed with IC |
| Incident requiring national coordination | CSIRT Ecuador (MINTEL) — contact to be confirmed (`docs/20` §2) | As agreed with IC |
| Food-safety / traceability data integrity affecting regulated product | Sector authority AGROCALIDAD / ARCSA (`docs/20` §2) | Per regulatory obligation `[VERIFY]` counsel |
| Personal-data breach (LOPDP) | SPDP (data-protection authority) + affected data subjects `[VERIFY]` counsel-defined timeline | Per LOPDP |

## 3. Event classification & triage (A.5.25)

Severity is the **worst credible** impact, upgraded as facts emerge; downgrading requires IC approval.

| Severity | Definition (platform-specific examples) | Response time |
|---|---|---|
| **SEV-1** | Confirmed tampering with the event hash chain or evidence store; confirmed DB compromise/exfiltration; cross-tenant data exposure; leaked production credential in active use | Immediate (≤ 15 min ack) |
| **SEV-2** | API key leak (not yet observed in use); agent/webhook compromise; unauthorized admin/break-glass use; backup failure discovered during restore need | ≤ 1 h |
| **SEV-3** | Single-machine malware/EDR alert on a dev host holding `secrets.json`; dependency CVE with available fix (CVSS ≥ 7.0); phishing attempt against staff | ≤ 4 h |
| **SEV-4** | Policy violations (AUP, `docs/19`), failed CI security gate, informational reports to `security@somatech.dev` | Next business day |

Triage decision tree (answer in order; the first "yes" sets the playbook):

```
Is the event hash chain integrity in doubt (verify_chain fails / unexpected event_hash)?
├── YES -> SEV-1 -> PB-2 (hash-chain tamper)
└── NO
    Is a machine credential (soma_* API key), DB password, AI key or webhook secret exposed?
    ├── YES -> SEV-1/2 -> PB-1 (credential leak); add PB-3 if the agent/webhook channel is involved
    └── NO
        Is the SOMA AI agent, the bridge, or BRIDGE_WEBHOOK_URL endpoint behaving unexpectedly?
        ├── YES -> SEV-2 -> PB-3 (agent/webhook compromise)
        └── NO
            Is the database host/volume or its credentials suspected to be compromised?
            ├── YES -> SEV-1 -> PB-4 (database compromise)
            └── NO
                Is personal data exposed (LOPDP)? -> raise severity one level; add §2 notification duties
                Otherwise classify per the table above and handle as a tracked SEV-3/4 event.
```

During triage, capture (§7): timestamp, correlation IDs (`apps/interop/middleware.py` emits one per
request), affected tenant slug, `APICredential.prefix` (public key part — never the secret), and the
first/last suspicious `last_used_at` on the credential (`apps/identity/models.py`).

## 4. Response lifecycle

1. **Detect & triage** (§3) — open a register entry (§9).
2. **Contain** — stop the bleeding (playbook-specific; credential revocation first, never "patch later").
3. **Eradicate** — remove the root cause (rotate secrets, purge malware, close the access path).
4. **Recover** — restore trusted state from known-good backups (§10) and verify (hash chain, tests).
5. **Learn** — PIR (§10) within 5 business days of closure.

Ordering rule: **preserve evidence before eradication** whenever the SEV-1/SEV-2 evidence might be
needed (snapshot the DB — `scripts/backup_db.sh` — before any destructive step).

## 5. Playbooks (A.5.26)

### PB-1 — API key / machine credential leak

*Code of record:* `apps/identity/models.py::APICredential` (`create_key`, `_hash_secret`,
`verify`), `apps/identity/authentication.py::BearerTokenAuthentication`.

Verified semantics (read from code, 2026-12-05):

- Key format `soma_<prefix>.<secret>`; `prefix` is the public lookup part, `secret` is shown **once**
  at `create_key` and only its salted PBKDF2-HMAC-SHA256 (200,000 iterations) hash is stored.
- Authentication loads `APICredential.objects.get(prefix=prefix, is_active=True)` — so
  **`is_active=False` revokes instantly**; `last_used_at` is updated on every successful call, which
  makes exposure-window triage possible.

Steps:

1. Contain — revoke the leaked key (immediate):
   `uv run python manage.py shell` then
   ```python
   from apps.identity.models import APICredential
   c = APICredential.objects.get(prefix="<public-prefix-from-the-leaked-key>")
   c.is_active = False
   c.save(update_fields=["is_active"])
   print("revoked", c.id, "last_used_at:", c.last_used_at)  # exposure window
   ```
2. Rotate — issue a replacement for the same principal (secret printed once; deliver via a secret
   channel, never in chat/e-mail/tickets):
   ```python
   new, plaintext = APICredential.create_key(
       name=c.name + " (rotated)", tenant=c.tenant, user=c.user, scopes=c.scopes)
   print(plaintext)  # soma_<prefix>.<secret> — store where the client keeps it, then forget
   ```
3. Scope review — check `c.scopes` and `c.tenant` for over-privilege; widen/narrow via a new key
   rather than editing in place (key contents are immutable by design).
4. Eradicate — find where the secret was exposed (git history: `git log -p -S '<prefix>.'`; CI logs;
   chat). If it reached git history, rotate **and** purge history (history rewrite is a maintainer
   action; see `docs/20` §6 for the standing incident on file).
5. Verify — a request with the old key returns 401 (`tests/test_credential_security.py` covers the
   hashing/verification contract).
6. Human passwords (console logins) are a separate asset: PBKDF2-SHA256 1M iterations
   (`docs/09` §5.3); reset via the console admin, never by editing hashes ad hoc.

### PB-2 — Hash-chain tamper / traceability evidence integrity

*Code of record:* `apps/traceability/domain/hashing.py` (the canonical implementation; the former
duplicate at `apps/core/hashing.py` is being removed under F-17 — **verify with
`domain/hashing.py` only**). Chain is **per tenant**, genesis = 64 zeros; each event
stores `prev_hash`, `event_hash`, `chain_index` with a DB uniqueness constraint on
`(tenant, chain_index)` (`apps/traceability/models.py`).

Steps:

1. Snapshot first — `bash scripts/backup_db.sh` (evidence, §7).
2. Verify every chain (read-only):
   `uv run python manage.py shell` then
   ```python
   from apps.traceability.domain.hashing import GENESIS_HASH, event_hash, verify_chain
   from apps.traceability.models import Event

   for tenant_id in Event.objects.values_list("tenant_id", flat=True).distinct():
       events = list(Event.objects.filter(tenant_id=tenant_id).order_by("chain_index"))
       linked = verify_chain([(e.prev_hash, e.raw_envelope) for e in events])
       recomputed_ok = all(
           e.prev_hash == (events[i-1].event_hash if i else GENESIS_HASH)
           and e.event_hash == event_hash(e.prev_hash, e.raw_envelope)
           for i, e in enumerate(events))
       print(tenant_id, "chain:", len(events), "linked:", linked, "recomputed:", recomputed_ok)
   ```
   (The recompute form is the same one asserted by `tests/test_api_events.py` —
   `e2.event_hash == event_hash(e1.event_hash, e2.raw_envelope)` — so the snippet matches production
   semantics.) A `False` on either flag = suspected tampering → SEV-1.
3. Contain — treat the DB account/host as untrusted (follow PB-4 in parallel); stop writers to the
   affected tenant (disable its `APICredential`s per PB-1, hold intake).
4. Identify the extent — first failing `chain_index` per tenant; compare against ledger anchoring
   (`Event.fabric_tx_id`/`fabric_status`, `apps/interop/adapters/ledger.py`) and any external
   manifests (`docs/08` §5, FR-SFT-27). Anchored hashes are the external witness.
5. Eradicate/repair — **never rewrite history to "fix" a chain.** Restore the affected range from a
   verified backup (§10) into a scratch DB, diff, and rebuild the live chain only via recorded
   events (`apps/traceability/application/record_event.py` re-links `prev_hash`/`chain_index`
   serially per tenant). A break discovered after legitimate restores is logged as such.
6. Recover & verify — re-run step 2 to `True/True` for all tenants; re-enable intake.
7. External notification — a confirmed evidence-integrity incident is a regulatory-reporting
   candidate (§2 table).

### PB-3 — Agent (SOMA AI / Agent Zero) or webhook/bridge compromise

*Code of record:* `apps/ai/adapters.py` (outbound HTTPS to `agente.soma.lat` with `AI_API_KEY`
from `secrets.json`, TLS verified against `certifi`); `apps/interop/tasks.py` (bridge webhook
posts to `BRIDGE_WEBHOOK_URL` with correlation IDs); `somafoodtracking/secrets_loader.py`
(fail-closed secret loading).

Steps:

1. Contain — disconnect the channel: set `BRIDGE_WEBHOOK_URL` and `AI_API_KEY` to `""` in
   `somafoodtracking/secrets.json` (empty is a valid value; the loader has no fallback) and restart
   the app process. Outbound traffic stops; queued work accumulates harmlessly in the outbox
   (`apps/interop/` — replay after recovery).
2. Rotate — with the provider (Agent Zero project `somafoodtracking`, `settings.SOMA`), revoke the
   old key and issue a new one; update `secrets.json` in place (`docs/09` §5.2).
3. Review — pull the agent's conversation/tool logs for the exposure window; the platform stores
   only prompt **digests** (`apps/ai/models.py::prompt_digest`), so provider-side logs are the
   primary evidence.
4. Bridge-specific — if a webhook payload was forged, treat downstream Odoo fiscal data as suspect
   and reconcile against SRI references (never stored here — `docs/09` §4).
5. Recover — re-enable one channel at a time; watch `apps/interop/middleware.py` access logs for
   anomalies (correlation IDs let you trace every replayed call).
6. Verify — one end-to-end test event per channel (non-prod first; replay is non-prod only,
   FR-SFT-49).

### PB-4 — Database compromise / suspected exfiltration

*Code of record:* PostgreSQL 16 container `somafoodtracking-postgres` (volume
`somafoodtracking-pgdata`, port published on loopback `127.0.0.1:5433` only); credentials in
`somafoodtracking/secrets.json` → `DATABASE.{HOST,PORT,NAME,USER,PASSWORD}`.

Steps:

1. Evidence snapshot before anything destructive: `bash scripts/backup_db.sh` (also the recovery
   point, §10).
2. Contain — stop accepting API traffic (block at the reverse proxy; do **not** `docker stop` shared
   hosts without the IC's approval — the host runs other stacks). Rotate the DB password:
   `ALTER ROLE somafoodtracking PASSWORD '<new>';` inside the container, then update
   `secrets.json` and restart the app.
3. Assess scope — check `pg_stat_activity` history/logs, `identity_apicredential.last_used_at`,
   access logs (`apps/interop/middleware.py`). Personal data in scope? → §2 LOPDP duties.
4. Eradicate — rebuild the database from a verified backup (§10) if integrity is doubted; apply
   PB-2 verification to the restored data before returning it to service.
5. Recover — restore, run the full test suite (`uv run pytest`), run PB-2 step 2, then re-enable.
6. Secrets beyond the DB (SECRET_KEY, AI key, webhook URL) rotate too — a host-level compromise
   exposes all of `secrets.json`.

## 6. Ransomware / destructive malware (endpoint → platform)

Dev machines hold `somafoodtracking/secrets.json` (`docs/19`). If a dev host is compromised:
assume `secrets.json` contents exposed → PB-1/PB-3/PB-4 rotations for every key in the file;
follow the offboarding-style containment in `docs/19` §4 for the host itself.

## 7. Evidence handling (A.5.28)

- Correlation IDs: every request carries one, mirrored on the response and in the access log
  (`apps/interop/middleware.py`) — record them in the incident entry.
- Preserve, in order: `scripts/backup_db.sh` snapshot → container/host logs → access logs →
  relevant `secrets.json` **key names** (never values).
- The hash chain is itself tamper-evident evidence (`apps/traceability/domain/hashing.py`);
  anchor references (`fabric_tx_id`) are the external witness where the ledger track is enabled.
- Store incident evidence restricted to the IC; retention for the incident file: ≥ 7 years for
  traceability-related evidence (`docs/09` §7 `[VERIFY]` legal retention).
- Known limitation: the `AuditLog` write path is not yet wired (G-SEC-02) — until it is, mutating
  actions during an incident are reconstructed from access logs, DB `recorded_at` values and this
  runbook's timeline. Record manual dual-logs for anything privileged (§8 break-glass).

## 8. Break-glass access (supplies SEC-SFT-04)

Verified current state (2026-12-05): `docs/09` §3 SEC-SFT-04 reads *"Break-glass admin access:
time-boxed, dual-logged | Ops runbook `[VERIFY]` at P6"* — i.e. **no procedure existed before this
document**. This section is that procedure.

- What it is: use of a `SomaUser` with `is_superuser=True` (only permission gate —
  `apps/identity/models.py::has_perm`) or of host/container access to the database, outside normal
  change paths.
- When allowed: SEV-1/SEV-2 response, or total loss of normal access; never for routine work.
- Procedure: (1) IC approval — before use if reachable, otherwise post-hoc notification ≤ 4 h;
  (2) **time-box** — the access window ≤ 24 h; (3) **dual-log** — every break-glass session is
  recorded in the incident register (§9) *and* as a manual entry in the access log trail
  (correlation IDs / commands used), because the `AuditLog` write path is not yet automated
  (G-SEC-02); (4) credentials used are rotated at the end of the window (PB-1/PB-4); (5) PIR (§10
  template) is mandatory for every break-glass use, even without an incident.

## 9. Incident register

One entry per incident (file: keep as YAML/CSV rows in the incident log maintained by the IC —
schema is normative, the storage is deliberately plain so it survives platform outages):

| Field | Type | Notes |
|---|---|---|
| `id` | string | `INC-YYYYMMDD-NN` |
| `opened_at` / `closed_at` | ISO 8601 UTC | |
| `severity` | SEV-1..4 | with downgrade/upgrade history in `timeline` |
| `category` | credential · chain-integrity · agent-webhook · database · endpoint · other | maps to PB-1..4 |
| `status` | open · contained · eradicated · recovered · closed | |
| `summary` | text | one paragraph, no secrets/values |
| `affected_assets` | list | tenants, keys (by `prefix`), hosts, tables |
| `exposure_window` | ISO interval | from `last_used_at` / logs |
| `timeline` | list of `{ts, actor, action}` | append-only |
| `notifications` | list | authorities/vendors contacted (§2) + timestamps |
| `pir_ref` | string | PIR document id (§8 template below) |

## 10. Post-incident review (PIR) — template (A.5.27)

Blameless. Due within 5 business days of incident closure; owner: Security Owner; attendees: IC,
technical lead, affected component owner. Template:

```
# PIR — INC-YYYYMMDD-NN
- Severity / dates (detect, contain, recover):
- Impact: (tenants, records, data classes per docs/09 §4)
## Timeline
(append-only list of ts + action + actor)
## Root cause
(technical + process; "unknown" is an acceptable interim value, never a guess)
## What went well / what didn't
## Detection
(How was it found? How could it have been found 1x earlier?)
## Corrective actions
| # | Action | Owner | Due | Tracking (G-SEC/F-xx/REQ) |
(Each action must land in a tracked register — no orphan TODOs.)
## Evidence attached
(snapshots, logs, verification outputs — references only)
```

## 11. Database backup & disaster recovery (G-SEC-04)

Operational runbooks: `scripts/backup_db.sh` and `scripts/restore_db.sh` (created 2026-12-05,
Apache-2.0). Backup artifacts go to `backups/` (git-ignored) as
`<db>_<UTC-timestamp>.sql.gz` + `.sha256`; treat them as Business confidential (`docs/09` §4).

- Backup: `bash scripts/backup_db.sh` — `pg_dump` inside the `somafoodtracking-postgres` container
  (credentials read from `somafoodtracking/secrets.json`, never printed), gzip + SHA-256 sidecar,
  `gzip -t` integrity check, optional retention `--keep N`.
- Restore: `bash scripts/restore_db.sh <dump> [--target-db NAME] [--drop-existing] [--yes]` —
  refuses to target the live database without `--yes`; drills use a scratch DB.
- Recovery targets (`docs/09` §9): RPO ≤ 6 h, RTO ≤ 24 h. **Residual gap:** backups are currently
  manual and on-host only — no scheduler and no off-site copy yet (tracked G-SEC-04 residual in
  `docs/09` §11); PITR/object storage remains the target end-state.

### Restore drill record — 2026-12-05 (real run, PostgreSQL 16.16 in `somafoodtracking-postgres`)

Commands and verbatim results:

```
== DRILL STEP 1: backup ==
$ bash scripts/backup_db.sh
Backing up database 'somafoodtracking' from container 'somafoodtracking-postgres' -> .../backups/somafoodtracking_20261205T144223Z.sql.gz
OK: backup complete
  file:    .../backups/somafoodtracking_20261205T144223Z.sql.gz
  size:    20165 bytes (gzip)
  sha256:  f5d4d7e0a23ed70f227afef7568266fc183914745d20185cbe3f00e9f3567836
  created: Dec 5 09:42

== DRILL STEP 2: restore into scratch DB ==
$ bash scripts/restore_db.sh backups/somafoodtracking_20261205T144223Z.sql.gz \
      --target-db somafoodtracking_restore_test --drop-existing
Creating empty database 'somafoodtracking_restore_test' (owner: 'somafoodtracking') ...
Restoring backups/somafoodtracking_20261205T144223Z.sql.gz -> 'somafoodtracking_restore_test' ...
OK: restore complete
  dump:    backups/somafoodtracking_20261205T144223Z.sql.gz
  target:  somafoodtracking_restore_test (container: somafoodtracking-postgres)
  tables:  36
  rows:    traceability_event=21 core_tenant=1

== DRILL STEP 3: integrity comparison (live vs restored) ==
core_tenant: live=1 restored=1
traceability_event: live=21 restored=21
traceability_eventlot: live=25 restored=25
identity_apicredential: live=1 restored=1
identity_somauser: live=6 restored=6

== DRILL STEP 4: drop scratch DB ==
DROP DATABASE
```

Additionally verified: the restore script's safety gate refuses to target the live database without
`--yes` (exit 1, message: *"target database 'somafoodtracking' is the LIVE database"*).

**Drill verdict: PASS** — dump → restore → identical row counts on all populated tables.
Next drill: schedule with the annual DR test (ISO 22301 discipline, `docs/09` §9) and after any
change to backup tooling. Recommendation: run `scripts/backup_db.sh` on a cron (e.g. daily) and
copy `backups/*.sql.gz` + `.sha256` to off-site storage to move RPO from "manual" to ≤ 6 h.

## 12. Maintenance

This runbook is exercised by every incident and reviewed at minimum every 12 months or after any
SEV-1/SEV-2 (§ header). Changes require the Security Owner; version history lives in git.
