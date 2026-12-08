# SPDX-License-Identifier: Apache-2.0
# 30 — Locked Technology Architecture & Resilience Strategy

**Document ID:** SFT-30 · **Version:** 1.0 · **Date:** 2026-12-08
**Author:** SomaFoodTracking architecture (project team) · **Owner:** Platform Owner
**Status:** Approved-for-use · **Review cycle:** every 6 months (next review 2027-06-08)
**Normative:** ISO/IEC 27001:2022 Annex A · ISO 22000 §8.9 / ISO 22005 (traceability event
integrity) · VOYANT-INT-SOMAFOOD-1.0 (sensor-data seam contract)
**Related:** SFT-03 · SFT-09 · SFT-16 · SFT-18 · SFT-28 ·
`docs/integration/ODOO_FINANCE_POS_CONTRACT.md` · `voyant/docs/INTEGRATION_SOMAFOOD.md`

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 1.0 | 2026-12-08 | SomaFoodTracking architecture (project team) | Initial issue — locked technology stack; layered trust model; failsafe & replication (dev vs production); event-sourced flow; Voyant telemetry integration (seam confirmed by completed survey, VOYANT-INT-SOMAFOOD-1.0); ISO 27001 mapping; non-goals |

---

**Scope:** this controlled document records the **LOCKED** technology architecture of the
SomaFoodTracking platform: what it is built on, why, how it fails safely, and how each
mechanism maps to ISO 27001:2022. The dev topology is in use ✅; the production topology is
specified here as **deployment configuration only — zero code change** ⏳ (not yet deployed).
Resilience targets and failure drills are defined but not yet measured ⏳.

**Status legend:** ✅ done & tested · 🔨 building (active) · ⏳ planned (later) · ⛔ blocked.
**Honesty rule:** anything not yet deployed or measured is ⏳. No aspirational ✅.

**Audience:** architects, auditors, future engineers.

**Cross-refs:** control register `docs/16_ISO_27001_ANNEX_A_CONTROLS.md` · architecture views
`docs/03_SYSTEM_ARCHITECTURE.md` · security model `docs/09_SECURITY_AND_PRIVACY.md` ·
incident/backup runbooks `docs/18_INCIDENT_RESPONSE_RUNBOOK.md` · Odoo contract
`docs/integration/ODOO_FINANCE_POS_CONTRACT.md` · feature register
`docs/28_FEATURES_TO_IMPLEMENT.md` (D1–D10 decisions) · hash chain
`apps/traceability/domain/hashing.py` · Voyant seam contract
`voyant/docs/INTEGRATION_SOMAFOOD.md` (VOYANT-INT-SOMAFOOD-1.0).

---

## 1. Technology stack (locked — best-in-class open source)

Every row is a deliberate "best-in-class open source" choice. The stack is identical on a
developer laptop and in production; **only deployment configuration differs** (§3).

| Role | Technology | Locked decision |
|---|---|---|
| Event / transaction backbone | **Apache Kafka (KRaft)** | Every domain event and cross-system transaction flows through Kafka. Ordered partitions keyed by **tenant/RUC**. Exactly-once semantics via transactional producers + idempotent consumers. A **transactional outbox in Postgres** makes DB-write + event-publish atomic. |
| Object + vector storage | **MinIO** (S3 API, versioned + object-lock WORM) | Lab COAs, RIDE/factura PDFs, photos, certificates stored as **immutable evidence** (object-lock). Vector embeddings for the AI assistant's retrieval live here too. |
| Secrets / security | **HashiCorp Vault** | Dynamic secrets, rotation, audit trail. `secrets.json` is **LOCAL DEV ONLY** (§7). |
| System of record / queries | **PostgreSQL** | Relational master data + read models projected from Kafka by consumers. Partition-ready by tenant/time. |
| Notary | **FoodTraze / Hyperledger Fabric** | Periodic **Merkle-root anchors** of the event log (tamper-proofing). Adopted, not reinvented (§7). |
| ERP / finance + company truth | **Odoo 18** (Ecuador `l10n_ec_*`) + **MCP gateway** | RUC/company identity, SRI fiscal documents. Company and fiscal truth lives in Odoo. |
| App tier | **Django 5 ASGI** (API + console + portal) + **TypeScript PWA client (`soma-ts/`)** | Stateless; scale by replicas. |
| Sensor data (telemetry) | **Voyant** (PostgreSQL + DuckDB + Iceberg/Trino + Kafka 3.7 + MQTT bridge) | **Voyant = THE sensor-data AND algorithm/computation platform of record (all calculations incl. pricing, proximity, matching, predictions, economic equilibrium)** — ALL sensor data is consumed and saved in Voyant. SFT keeps only simple data — sensor registry, shared `metric_key` catalog, thresholds/alerts — and consumes Voyant's versioned results (§5). Master stack + algorithm contract: `docs/36_MASTER_STACK_DEFINITION.md`. |
| Redis | **DEMOTED** | Optional cache / rate-limit only. **Never in the trust or transaction path. Droppable** at any time without correctness impact (§7). |

---

## 2. Layered trust model

Each layer has exactly one job. No layer trusts another to do its job.

| Layer | Job | Mechanism |
|---|---|---|
| **PostgreSQL** | **query** | Relational master data + read models. Truth for "what is the current state". |
| **Kafka** | **history** | The ordered, partitioned event log. Truth for "what happened, in order, per tenant". |
| **MinIO** | **evidence** | Object-lock (WORM) files. Truth for "show me the document/COA/photo behind the event". |
| **Fabric (FoodTraze)** | **proof** | Merkle-root anchors. Truth for "nobody silently rewrote history". |
| **Odoo** | **fiscal / company truth** | RUC identity, SRI documents, accounting. Truth for the legal and fiscal record. |

**Tamper-evidence chain (three reinforcing mechanisms):**

1. CTE events are **hash-chained** — each event commits to its predecessor
   (`apps/traceability/domain/hashing.py`, tested `tests/test_domain_hashing.py`). Tampering
   is evident within the log.
2. **Fabric anchors** — Merkle roots over batches of events (and their Kafka offsets) are
   anchored periodically on FoodTraze/Hyperledger Fabric. Tampering becomes **externally
   detectable**: an altered log cannot reproduce the anchored roots.
3. **MinIO object-lock** — evidence files are immutable once written (WORM). The documents
   behind the events cannot be swapped.

**Verification UX:** "Verify chain" per lot reports (a) hash-chain integrity across the lot's
events and (b) the on-chain anchor status. If anchoring lags, the UI says "anchor pending" —
it never claims proof it does not have.

**RUC boundary (tenant isolation at every layer):**
- **Kafka:** partition key = tenant/RUC → per-tenant ordering, per-tenant consumption.
- **Queries:** every query is org-scoped (tenant binding on the auth result;
  `apps/identity/authentication.py`, `apps/farm/services.py::membership_for`).
- **Odoo write guard:** every ERP call carries `db` + `company_id (RUC)` + tenant; the guard
  refuses calls with a missing or mismatched RUC (contract:
  `docs/integration/ODOO_FINANCE_POS_CONTRACT.md`).

---

## 3. Failsafe & replication strategies (core)

**Invariant:** the dev-machine topology and the production topology run the **same images and
the same code paths**. Promoting to production changes **deployment configuration only**
(broker counts, replication factors, HA settings, probes) — zero code change.

> **External prerequisite (Voyant seam, §5):** SFT's consumption of windowed aggregates rides
> on Voyant's Kafka. Voyant's dev posture is a **single broker (RF 1)**; the production Voyant
> topology (**RF 3 / min.insync.replicas 2**) is a **shared prerequisite** for the SFT↔Voyant
> seam's RPO target (§3.5) — seam durability cannot exceed Voyant's log durability.

### 3.1 Per-component strategy

#### 3.1.1 Apache Kafka (KRaft)

| Aspect | Dev machine (docker compose, single node) | Production (config only) |
|---|---|---|
| Topology | 1 broker, KRaft single node, same image as prod | 3+ brokers across failure domains |
| Replication | RF=1, `min.insync.replicas=1` (local convenience) | **RF=3, `min.insync.replicas=2`, unclean leader election OFF** — a stale replica can never become leader and lose acknowledged writes |
| Failsafe | Transactional producers enabled | Exactly-once via transactional producers (`enable.idempotence`, `transactional.id`) + idempotent consumers; producers `acks=all`; if ISR < 2, writes **fail visibly** (no silent loss) |
| Data protection | Local volume | Log retention + compaction **per topic class** (3.4); DR mirror ⏳ (MirrorMaker 2, target defined, not deployed) |

#### 3.1.2 PostgreSQL

| Aspect | Dev machine | Production (config only) |
|---|---|---|
| Topology | 1 container (`postgres:16`), volume `somafoodtracking-pgdata`, host port loopback-only (127.0.0.1:5433) | Streaming replication: primary + **synchronous standby** (`synchronous_commit=on`, ≥1 sync standby) + **automatic failover** (Patroni-style or managed service); **read replicas** for reporting |
| Replication | n/a (single node) | Sync standby = zero committed-write loss on primary failure; read replicas offload reporting/exports |
| Failsafe | Fail-closed settings (`secrets_loader.py` raises on missing keys) | Health checks + readiness gates on the app; connection retry with backoff; partitioning by tenant/time ready (declared, applied at scale-out) |
| Data protection | `scripts/backup_db.sh` / `scripts/restore_db.sh`; **restore drill PASS 2026-12-05** (`docs/18` §11) | **PITR** (WAL archiving to object storage) + scheduled base backups + **quarterly restore tests** (3.4) |

#### 3.1.3 MinIO (evidence + vectors)

| Aspect | Dev machine | Production (config only) |
|---|---|---|
| Topology | 1 node (single drive), same image | Distributed, **erasure coding EC:4** across nodes + **site replication** to a DR site |
| Replication | n/a | EC:4 tolerates node/drive loss without data loss; site replication for site-level disaster |
| Failsafe | Retried writes | Evidence writes are **content-addressed and idempotent** (retries cannot duplicate); consumers retry evidence upload before completing their event handling |
| Data protection | Versioning on | **Versioning + object-lock (WORM) + lifecycle** on evidence buckets; hashes published into the event chain so file substitution is detectable |

#### 3.1.4 HashiCorp Vault

| Aspect | Dev machine | Production (config only) |
|---|---|---|
| Topology | `secrets.json` (LOCAL DEV ONLY) / single-node Vault for integration checks | **HA Raft cluster** (3 nodes) + **auto-unseal** (KMS) |
| Replication | n/a | Raft-replicated secrets store; every secret operation audited |
| Failsafe | Fail-closed loader | **Seal-on-failure** (fail closed, never fall open); dynamic DB credentials with rotation and short TTLs; workload auth via AppRole/JWT; on outage, existing leases survive until expiry and new-credential requests fail loudly |
| Data protection | File mode 0600 on dev machine | Audit device persisted off-box; Raft snapshots; **`secrets.json` must never exist in production** (§7). Includes custody of Voyant device tokens `vdt_…` (TEL-1, §5.4) |

#### 3.1.5 App tier (Django 5 ASGI + TypeScript PWA client)

| Aspect | Dev machine | Production (config only) |
|---|---|---|
| Topology | `sft-api` + `sft-worker` + `sft-beat` + `sft-web` behind `sft-edge` (nginx), one instance each | **Stateless replicas behind the edge (nginx)**; scale horizontally by replica count |
| Replication | n/a | N identical replicas; no session affinity required (stateless) |
| Failsafe | Health checks in compose | **Health-gated rolling deploys** — a new revision must pass readiness (`/readyz`) before receiving traffic; failed revision rolls back automatically; **graceful shutdown**: finish in-flight requests, commit offsets, then exit |
| Data protection | Code in git | No state on the tier; recovery = redeploy (RTO seconds–minutes) |

#### 3.1.6 Consumers + transactional outbox relay

| Aspect | Dev machine | Production (config only) |
|---|---|---|
| Topology | Same consumer code runs in `sft-worker` | Consumer groups with replicas per topic class (incl. the `voyant.sensor.aggregates` consumer, TEL-2) |
| Replication | n/a | Outbox relay publishes **at-least-once**; consumers **dedup by `event_id`** (idempotency keys) → effective exactly-once on read models |
| Failsafe | Short retry | **Bounded retries with exponential backoff + jitter**; **dead-letter queues** per consumer with inspection/replay tooling; poison messages quarantined, never dropped silently; **circuit breakers** on Odoo / SRI / email calls with **honest degradation** (3.3) |
| Data protection | Outbox table in Postgres (backed up with it) | Outbox rows retained until anchor + consumer acknowledgement (retention ⏳ to be fixed with topic retention) |

#### 3.1.7 Fabric (FoodTraze / Hyperledger)

| Aspect | Dev machine | Production (config only) |
|---|---|---|
| Topology | Local FoodTraze network (Docker, local CA) — `foodtraze-network/`, fixes in `docs/foodtraze-network-LOCAL-FIXES.md` | Multi-org network: orderer **Raft** (3+), ≥2 peers per org, external MSP/CAs |
| Replication | n/a (local) | Raft orderer + replicated peers across orgs |
| Failsafe | Anchoring job retries | Anchoring is **asynchronous and non-blocking**: if Fabric is unavailable, events continue in Kafka (history unaffected); anchor jobs retry until success; "Verify chain" degrades to "hash chain OK, anchor pending" — never claims an anchor it does not have |
| Data protection | Local ledger | Anchors are cheap to re-derive (Merkle roots over Kafka batches + offsets); the authoritative history stays in Kafka, so ledger loss = re-anchor, not data loss |

### 3.2 Cross-cutting failsafe patterns

| Pattern | Where it applies | Behavior |
|---|---|---|
| Idempotency keys + dedup | Every consumer | `event_id` dedup → redelivery is harmless |
| Dead-letter queues | Every consumer | Failed messages quarantined after bounded retries; replayable |
| Outbox + at-least-once relay | Every DB write that emits an event | DB-write and event-publish are atomic (transactional outbox); relay retries; consumers dedup |
| Circuit breakers | Odoo, SRI, email (all external calls) | Open on failure; queue work; **honest user-visible degradation — never fabricate data** (e.g. an SRI-unreachable invoice shows "pending fiscal emission", never a fabricated access key) |
| Retry policy (seam calls) | SFT↔Voyant HTTP calls | Per contract §10.6: exponential backoff on 5xx, **never retry 4xx** (TEL-6, §5.4) |
| Health checks + readiness gates | App tier, Postgres, Kafka, MinIO | Unready instances receive no traffic; probes gate deploys |
| Graceful shutdown | App tier, consumers | Finish in-flight work, commit offsets, then exit — no lost or double-counted work |
| RUC tenant isolation | Every layer | Partition keys · org-scoped queries · Odoo write guard (§2) |

### 3.3 Honest degradation contract

When an external dependency (Odoo, SRI, email) is unreachable, the platform **queues and
retries**, and the UI states the real condition ("pending emission", "notification queued").
It **never invents** fiscal documents, access keys, delivery confirmations, or sensor values.
Degradation is visible, timestamped, and recoverable.

### 3.4 Data protection & backup discipline

| Data class | Mechanism | Retention / lifecycle |
|---|---|---|
| Event history (Kafka) | RF=3 + DR mirror ⏳ | Per topic class: **compacted** (entity state, latest-per-key) vs **time+size retention** (raw event log); anchored batches remain verifiable regardless of retention (Merkle roots in Fabric + evidence in MinIO) |
| Relational state (Postgres) | WAL archiving (**PITR**) + base backups | Point-in-time recovery; monthly full + continuous WAL; **off-site copy** ⏳ |
| Evidence (MinIO) | Versioning + **object-lock WORM** + lifecycle | Evidence buckets: no deletion while under legal hold; lifecycle rules only for non-evidence tiers |
| Secrets (Vault) | Raft snapshots + audit log | Audit log immutable, shipped off-box ⏳ |
| Anchors (Fabric) | Replicated ledger | Indefinite (small) |
| Sensor telemetry | **Voyant's responsibility** (its PostgreSQL/DuckDB/Iceberg stores) | SFT stores **no** raw telemetry (§5); seam durability bounded by Voyant's log (see §3 prerequisite note) |

> **The restore rule:** *a backup without a tested restore is not a backup.* Every backup
> class has a scheduled restore test (quarterly minimum). The dev DB restore drill is
> recorded **PASS 2026-12-05** (`docs/18_INCIDENT_RESPONSE_RUNBOOK.md` §11); production
> restore drills are ⏳ and gate the production go-live checklist.

### 3.5 Objectives — RPO / RTO per tier (targets ⏳, measured at first production deployment)

| Tier | RPO target | RTO target | Achieved by |
|---|---|---|---|
| Event log (Kafka) | **≈ 0** | **minutes** | `acks=all` + RF=3 + min.ISR=2 → no acknowledged write lost; leader election / broker failover is automatic |
| System of record (Postgres) | **≈ 0** (committed writes) | **minutes** | Synchronous standby; automatic failover (Patroni-style/managed). PITR covers logical corruption at WAL granularity |
| Evidence (MinIO) | **0** | **minutes** (site failure: hours) | Object-lock + versioning + EC:4; site replication for site disaster |
| Secrets (Vault) | **0** | **minutes** | Raft replication + auto-unseal; fail-closed seal means no silent exposure |
| App tier | n/a (stateless) | **seconds–minutes** | Replica replacement / rollback of a health-gated deploy |
| Fabric anchors | n/a (history lives in Kafka) | **minutes–hours** | Missing batches re-derived and re-anchored; no source data at risk |
| Sensor aggregates (Voyant seam) | bounded by Voyant log durability (**shared prerequisite**: Voyant prod RF 3 / min.ISR 2, see §3 note) | **minutes** (consumer lag) | Stable consumer group on `voyant.sensor.aggregates` + backfill/verification client (TEL-2/TEL-5) |
| External (Odoo/SRI/email) | not controlled | queue-and-retry | Circuit breaker + bounded retries + honest "pending" states (3.3) |

### 3.6 Failure drills (defined ⏳ — to be run on production-like topology and recorded in `docs/18`)

| Drill | Expected behavior | Status |
|---|---|---|
| **Kill a Kafka broker** | Producers continue against remaining ISR (min.ISR=2); automatic leader election; zero acknowledged-write loss. If ISR drops below 2, producers fail **visibly** — pause, not silent loss | ⏳ |
| **Kill a consumer** | Group rebalances; in-flight messages redelivered; idempotency keys prevent duplicate read models; DLQ catches poison messages | ⏳ |
| **Fail the DB primary** | Automatic failover to sync standby (target ≤ 30 s); app reconnects via readiness gates; outbox relay resumes; committed events intact (RPO ≈ 0) | ⏳ |
| **Odoo / SRI outage** | Circuit breaker opens; fiscal work queued; UI shows honest "pending" states; no fabricated fiscal data; automatic replay on recovery | ⏳ |
| **Email outage** | Notifications queued and retried; in-app notification remains the fallback; no silent drop | ⏳ |
| **Vault seal / node loss** | Fail-closed: new-credential requests error loudly; existing leases run to expiry; cluster re-elects; auto-unseal restores service | ⏳ |
| **Restore from backup** | PITR + evidence restore executed end-to-end and **timed** against §3.5 targets. Dev drill PASS 2026-12-05 (`docs/18` §11); production drills gate go-live | ✅ dev / ⏳ prod |

---

## 4. Event-sourced flow (write path)

```
domain write ──▶ Postgres transaction
                   ├─ state change (system of record)
                   └─ outbox row (domain event)     ← atomic: one transaction
                          │
                          ▼ outbox relay (at-least-once)
                   Kafka — partition key = tenant/RUC (ordered per tenant)
                          │
                          ▼ consumer group (idempotent, DLQ-backed)
        ┌─────────────┬───┴────────┬───────────────┬──────────────────┐
        ▼             ▼            ▼               ▼                  ▼
   Odoo writes    Emails /    Provisioning    AI assistant      Chain anchoring
   (RUC-guarded)  notifications               actions           (Merkle batches)
        │             │            │               │                  │
        ▼             ▼            ▼               ▼                  ▼
   read models ◀── consumers project ──▶ MinIO evidence (object-lock) + Fabric anchors
   (Postgres)                                       │
                                                    ▼
                                     "Verify chain" per lot: hash-chain OK + on-chain anchor
```

1. **Write** — a domain change and its event commit together (transactional outbox). No
   half-states.
2. **Publish** — the outbox relay publishes to Kafka at-least-once; partition = tenant/RUC.
3. **Consume** — idempotent consumers fan out: Odoo writes (RUC write guard), emails,
   provisioning, AI assistant actions, chain anchoring.
4. **Project** — read models in Postgres; evidence files in MinIO (object-lock); Merkle
   anchors in Fabric. The lot's "Verify chain" reflects all three.

> **Outside this write path:** raw sensor telemetry never enters SFT. It is ingested and saved
> by **Voyant** (the sensor-data system of record); SFT consumes Voyant's **windowed
> aggregates** as readings and pushes registry / metric-taxonomy configuration to it (§5).

---

## 5. Voyant telemetry integration — sensor-data system of record

> **Status: ✅ seam confirmed** — Voyant survey complete 2026-12-08. Implementation rows are
> tracked in §5.4 (TEL-1..TEL-6) with honest markers.

**Normative references:** the seam contract is `voyant/docs/INTEGRATION_SOMAFOOD.md`
(**VOYANT-INT-SOMAFOOD-1.0**). Where this document and the contract differ, the contract
governs.

> **Master stack & algorithm contract:** the full normative stack definition — including the **Voyant algorithm contract** (all calculations: pricing, proximity/matching, predictions, economic equilibrium, versioned results) — is `docs/36_MASTER_STACK_DEFINITION.md`.

### 5.1 Division of capacity (locked)

- **Voyant is THE platform where ALL sensor data is consumed and saved.** It is the sensor
  **data repository** and it has the **tools for any calculation** (aggregation, windows,
  derived metrics). All sensor calculations are delegated to Voyant; SFT computes nothing over
  raw telemetry.
- **SFT holds only SIMPLE data:** the sensor registry (devices), the metric catalog
  (`apps/sensors` SensorType `metric_key` values — the shared-key taxonomy), and
  **thresholds/alert configuration**. **SFT does not store raw telemetry and must never grow
  to do so.**
- **SFT's sensors screen stays a registry + thresholds screen** — nothing else.
- **Seam directions:** SFT **reads** Voyant's calculated results/aggregates (read side) and
  **pushes** the sensor registry (+ metric-code provisioning requests) to Voyant (config
  side). Thresholds stay in SFT — Voyant has no threshold store.

### 5.2 Voyant platform (survey-confirmed facts)

- **Storage / analytics:** PostgreSQL (readings) + DuckDB analytics (`sensor_readings` upsert
  on `(sensor_external_id, ts, metric)`) + Iceberg/Trino + Kafka (`apache/kafka` 3.7, KRaft)
  + MQTT bridge.
- **Ingest (all sensor data enters Voyant here):** HTTP device push
  `POST /v1/sensors/{external_id}/readings` · gateway batch `POST /v1/sensors/readings:batch` ·
  webhook `POST /v1/sensors/ingest/webhook` · MQTT `voyant/sensors/<external_id>/telemetry`.
- **Calculations (all delegated to Voyant):** continuous windowed aggregation
  `voyant_windowed_aggregation` — Kafka→Kafka tumbling windows (count/sum/avg/min/max)
  consuming `voyant.sensor.readings` → producing **`voyant.sensor.aggregates`** with event
  schema **`voyant.windowed_aggregation.v1`** (`job_id, window_start, window_end,
  group{external_id}, metric, aggregation, value, samples`); on-demand API
  `POST /v1/streaming/aggregation/windowed`.
- **Read APIs:** `GET /v1/sensors/{external_id}/readings{,/latest}` ·
  `GET /v1/ingestion/readings/{sync,latest,stats,rollup}`.

### 5.3 The seam (normative contract VOYANT-INT-SOMAFOOD-1.0)

| Direction | Mechanism | Notes |
|---|---|---|
| **SFT READS** | Kafka topic **`voyant.sensor.aggregates`** (schema `voyant.windowed_aggregation.v1`) via a **stable-consumer-group** consumer | Window values feed SFT's threshold engine (TEL-4); backfill/verification via the read APIs (TEL-5) |
| **SFT WRITES** | Sensor registry via **`POST /v1/sensors`** (requires `external_id`, `sensor_type`, `farm_ref`, `section_ref` — SFT farm/section IDs stored verbatim as opaque bindings) | Device tokens **`vdt_…`** shown once (PBKDF2-hashed in Voyant); rotation `POST /v1/sensors/{external_id}/rotate-token`; SFT stores tokens in **Vault** (§3.1.4) |
| **Thresholds** | **Live in SFT** (Voyant has no threshold store) | Threshold/alert evaluation over consumed window values is **SFT's job** (TEL-4) |

- **Auth / tenancy:** service credential with `write:sensors` + `read:*` (RBAC via SpiceDB;
  Keycloak + Vault on Voyant's side); tenancy via `X-Tenant-ID` header / `tenant_id` field.
- **Retry policy (contract §10.6):** exponential backoff on 5xx, **never retry 4xx** (TEL-6).
- ⚠️ **Catalog gap (tracked as TEL-3):** SFT key `soil_pH` maps to Voyant code `soil_ph`;
  `rainfall`, `wind_speed`, `light_intensity`, `leaf_wetness` are **NOT** in Voyant's shipped
  catalog and must be provisioned by Voyant operators (its docs state codes may be provisioned
  on request).

### 5.4 Roadmap / tracking register

| ID | Item | Description | Status | Reference |
|---|---|---|---|---|
| TEL-1 | **Registry sync via `POST /v1/sensors` + Vault token custody** | Register devices (`external_id`, `sensor_type`, `farm_ref`, `section_ref`); custody of `vdt_…` tokens in Vault; rotation via `POST /v1/sensors/{external_id}/rotate-token` | 🔨 | Contract registry section · `apps/sensors/voyant.py::VoyantClient` (fail-closed, idempotent registration ✅) · Vault custody ⏳ (§3.1.4) |
| TEL-2 | **Aggregates consumer on `voyant.sensor.aggregates`** | Stable-consumer-group consumer of `voyant.windowed_aggregation.v1` window values; feeds the threshold engine | ⏳ | Contract read side · §5.3 |
| TEL-3 | **Metric-key mapping layer incl. `soil_pH`→`soil_ph` + provisioning request for the 4 missing codes** | SFT↔Voyant metric-code mapping; request Voyant operators provision `rainfall`, `wind_speed`, `light_intensity`, `leaf_wetness` | 🔨 mapping · ⛔ 4 codes blocked on Voyant operators | `apps/sensors/migrations/0002_seed_sensor_type_catalog.py` (shared keys) · §5.3 catalog gap |
| TEL-4 | **Threshold engine in SFT** | Threshold/alert evaluation over consumed window values (thresholds live in SFT; Voyant has no threshold store) | ⏳ | §5.3 · SFT sensors screen = registry + thresholds |
| TEL-5 | **Backfill/verification client** | Read-API client (`GET /v1/sensors/{external_id}/readings{,/latest}`, `GET /v1/ingestion/readings/{sync,latest,stats,rollup}`) for backfill and verification of consumed aggregates | ⏳ | Contract read APIs · §5.2 |
| TEL-6 | **Retry policy §10.6** | Exponential backoff on 5xx, **never retry 4xx**, on every seam HTTP call; circuit-breaker + honest degradation per §3.2–3.3 | ⏳ | Contract §10.6 |

---

## 6. ISO 27001:2022 / standards mapping

Control register: **`docs/16_ISO_27001_ANNEX_A_CONTROLS.md`** (statement of applicability).
Numbers below are taken from that register; where the register records a **Gap**, this
architecture is the **designed remediation** and the control status must be re-verified (and
the register updated) after production deployment. Any theme not listed must be verified
against `docs/16` before citing a control ID — never invent one.

| Architecture mechanism (this doc) | Annex A theme / control (per `docs/16`) | What this architecture implements |
|---|---|---|
| Kafka RF=3 / min.ISR=2, Postgres sync standby + auto-failover, MinIO EC:4 + site replication, app replicas | **Redundancy of information processing facilities (A.8.14)** — Gap in register → this is the remediation; **ICT readiness for business continuity (A.5.30)** | Single-instance gaps closed by design; RPO/RTO targets §3.5; drills §3.6 |
| Hash-chained CTE events + Fabric Merkle anchors + MinIO object-lock | **Collection of evidence (A.5.28)** · **Protection of records (A.5.33)** · **Use of cryptography (A.8.24)** | Tamper-evident log, externally detectable tampering (anchors), immutable evidence files; food-traceability event integrity per **ISO 22000 §8.9 / ISO 22005** (event + lot linkage) |
| PITR (WAL archiving), MinIO versioning/object-lock/lifecycle, Kafka retention/compaction, **tested restores** | **Information backup (A.8.13)** — Gap in register → this is the remediation | 3.4: every backup class has a scheduled restore test; "untested restore = no backup" |
| Vault dynamic secrets, rotation, audit device (incl. Voyant `vdt_…` token custody); `secrets.json` dev-only | **Use of cryptography (A.8.24)** · **Authentication information (A.5.16)** · **Privileged access rights (A.8.2)** | Dynamic, rotated, audited credentials; fail-closed seal; no long-lived shared secrets in production |
| Structured logging + correlation IDs (existing); sensor-domain monitoring computed by Voyant and consumed as windowed aggregates (§5) | **Logging (A.8.15)** · **Monitoring activities (A.8.16)** | Request/event correlation across Kafka consumers; monitoring telemetry stays in its system of record (Voyant), consumed read-only |
| RUC boundary: partition keys, org-scoped queries, Odoo write guard | **Information access restriction (A.8.3)** · **Access control (A.5.14)** | Tenant isolation enforced at storage, query and integration layers (§2); Voyant tenancy via `X-Tenant-ID` / `tenant_id` (§5.3) |
| Circuit breakers + honest degradation on Odoo/SRI/email; retry policy §10.6 on the Voyant seam; TLS to external services; MCP gateway contract | **Security of network services (A.8.21)** · **Supplier relationships (A.5.19–A.5.22)** · **Information security during disruption (A.5.29)** | External integrations fail safely and visibly; supplier/integration behavior pinned by contracts (`docs/integration/ODOO_FINANCE_POS_CONTRACT.md`, `voyant/docs/INTEGRATION_SOMAFOOD.md`) |
| Health-gated rolling deploys, graceful shutdown, readiness gates | **Secure system architecture (A.8.27)** · **Change management (A.8.32)** | Failed revisions never receive traffic; deploy rollback is automatic |

Food-traceability alignment (honest): the hash chain + anchors + evidence model implements the
ISO 22000 §8.9 / ISO 22005 traceability requirement that lot-linked events be complete,
consistent and protected against unauthorized alteration. Certification scope and audit
evidence remain with the certification process — this document claims mechanism, not
certification.

---

## 7. Explicit non-goals & demoted technology

| Decision | Rationale |
|---|---|
| **No raw telemetry in SFT** | **Voyant is the sensor-data system of record** (repository + calculation tools, §5). SFT stores only the sensor registry, metric catalog and thresholds/alert config — and must never grow a telemetry store. The SFT sensors screen is a registry + thresholds screen. |
| **Redis is DEMOTED** | Optional cache / rate-limit only. **Never in the trust or transaction path.** Droppable at any time: correctness must not depend on it. (The dev compose still runs `sft-redis` as a cache; removing it is permitted and must change no behavior.) |
| **No custom blockchain** | **FoodTraze / Hyperledger Fabric is adopted, not reinvented.** We anchor Merkle roots; we do not build a chain. |
| **`secrets.json` is dev-only** | A developer-machine convenience. Production secrets live in **Vault** (dynamic, rotated, audited) — including Voyant device tokens. `secrets.json` must never reach a production host — enforced by endpoint policy (`docs/19` §3) and go-live checklist. |
| **No microservice sprawl** | The Django modular monolith scales by stateless replicas (§3.1.5). Component boundaries (Kafka consumers) give isolation where isolation matters — at the integration edges. |

---

*End of document. Change control: this is a controlled document (SFT-30). Changes to LOCKED
decisions require Platform Owner approval, a version bump and a revision-history entry.
Deployment outcomes (drills, measured RPO/RTO, TEL row completions) are folded back in with
honest status markers.*
