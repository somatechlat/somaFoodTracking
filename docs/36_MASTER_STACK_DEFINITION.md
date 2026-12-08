# SPDX-License-Identifier: Apache-2.0
# 36 — Normative Master Stack Definition

**Document ID:** SFT-36 · **Version:** 1.0 · **Date:** 2026-12-08
**Author:** SomaFoodTracking project team · **Owner:** Platform Owner
**Status:** **Approved — owner-locked** (owner decisions 2026-12-08) · **Review cycle:** every
6 months (next review 2027-06-08), or immediately on any owner ruling that touches a locked row
**Normative:** owner decisions 2026-12-08 (locked stack) · VOYANT-INT-SOMAFOOD-1.0 (sensor-data
seam contract) · ISO/IEC 27001:2022 Annex A (control mapping in `docs/30` §6) ·
ISO 22000 §8.9 / ISO 22005 (traceability event integrity)
**Related:** SFT-30 · SFT-31 · SFT-32 · SFT-33 · SFT-34 · SFT-35 ·
`docs/integration/ODOO_FINANCE_POS_CONTRACT.md` · `voyant/docs/INTEGRATION_SOMAFOOD.md`

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 1.0 | 2026-12-08 | SomaFoodTracking project team | Initial issue — the NORMATIVE MASTER STACK DEFINITION: governing rule ("Voyant computes · Soma decides & records · Odoo charges · Fabric proves"); layer model L0–L9 (locked table + diagrams); language/runtime policy (Python / TypeScript / Rust seams); API framework policy (DRF kept, Django Ninja for core + AI tool boundary, OpenAPI→TypeScript codegen); the **Voyant algorithm contract** (§4 — the centerpiece); ownership boundary table (§5); data-flow walk-throughs (§6); environment matrix (§7); tracking register STACK-1…STACK-5 (§8); cross-reference map (§9) |

---

**Scope:** this controlled document is the **single normative definition of the whole
technology stack** of the Soma platform (SomaFoodTracking and every vertical product on
SomaNetworkCore). Where an engineering document, code comment or conversation contradicts
this document, **this document wins** — except where a named seam contract
(VOYANT-INT-SOMAFOOD-1.0, the Odoo finance/POS contract) governs a specific seam; those
contracts govern their seam only. Everything else in the stack is defined here.

**Status legend:** ✅ done & tested · 🔨 building (active) · ⏳ planned (later) ·
📋 specification only · ⛔ blocked (external party).
**Honesty rule:** anything not yet deployed or measured is ⏳. No aspirational ✅.

**Audience:** architects, auditors, future engineers, and every coding agent working in this
repository. This document is the onboarding entry point for the stack.

---

## 1. Governing rule

> **"Voyant computes · Soma decides & records · Odoo charges · Fabric proves."**

Four verbs, four systems, one responsibility each. The rule is normative:

| Verb | System | Meaning |
|---|---|---|
| **computes** | **Voyant** | Every calculation — sensor aggregation, pricing, proximity/matching, predictions, economic-equilibrium calibration — is computed in Voyant and published as a versioned result. Nothing is computed twice. |
| **decides & records** | **SomaNetworkCore** | Soma applies computed results to transactions, records them (with rate version + effective date), owns the transactional truth and the audit trail. A human (or an audited AI action) makes every decision — a computation is a recommendation until accepted. |
| **charges** | **Odoo 18** | Money, invoices and fiscal documents live in Odoo (SRI 01/06/07, IVA/ICE/retentions, ATS). **Money never moves inside Soma.** |
| **proves** | **FoodTraze / Hyperledger Fabric** | Merkle-root anchors of the hash-chained event log make tampering externally detectable. The chain is adopted, never self-built. |

Any proposed feature that assigns a verb to the wrong system is **out of compliance with this
document** until the Platform Owner re-rules it.

---

## 2. Layer model (locked)

Every layer has exactly one job and exactly one technology family. The stack is identical on a
developer laptop and in production — **only deployment configuration differs** (§7).

| Layer | Name | Technology (locked) | Responsibility (locked) |
|---|---|---|---|
| **L0** | Edge / devices | **TypeScript agents** (MQTT.js, serialport, WebSerial/USB) | POS peripherals (ESC/POS printers, scales, scanners); sensor gateways pushing telemetry to Voyant (`voyant/sensors/<id>/telemetry`). Edge agents are dumb pipes + peripheral drivers — no business logic at the edge. |
| **L1** | Clients | **TypeScript** (PWA now; iOS/Android/desktop exports later, one `soma-ts` monorepo) | All user-facing clients. **Flutter REMOVED** (owner decision 2026-12-08; migration landed — `somaflutter/` deleted, `:8080` serves the PWA). |
| **L2** | API | **Django 5.2 LTS · DRF + drf-spectacular** (existing APIs — kept) + **Django Ninja** (new SomaNetworkCore public API + Yachaq AI tool boundary) | HTTP boundary. OpenAPI → TypeScript client codegen (`openapi-typescript`) so the client is **generated from the server contract**. Ninja Pydantic schemas double as AI tool JSON schemas. |
| **L3** | Domain kernel | **SomaNetworkCore** (Python/Django, extracted as its own package per DEC-23; cf. DEC-L8) | Identity/SpiceDB integration, membership/billing, master data, traceability kernel, market TRANSACTIONS, audit, AI tool boundary. Vertical products = Django apps on top (zero vertical logic in the core). |
| **L4** | Events | **Apache Kafka (KRaft) + transactional outbox** | Every domain event and cross-system transaction. Partition keys = tenant/RUC. DLQ per consumer. Exactly-once semantics (transactional producers + idempotent consumers). |
| **L5** | Algorithms / compute | **Voyant — THE calculation platform of record** | ALL algorithms managed in Voyant: pricing, proximity/matching/ranking (real Facility GPS geometry), quality/price matching, predictions (PRED-1…: yield, harvest windows, irrigation, pest/disease risk, quality, demand/price, delivery time), economic-equilibrium calibration, sensor aggregation (`voyant.sensor.aggregates`, `voyant.windowed_aggregation.v1`). Results published as **versioned artifacts** (Kafka topic / API with `version` + `effective_from`). Full contract: §4. |
| **L6** | Data | **PostgreSQL** (system of record + read models) · **MinIO** (WORM evidence + vector embeddings) · **Voyant analytics stores** (DuckDB/Iceberg/Trino) | Query layer (Postgres), evidence layer (MinIO), analytical/sensor history (Voyant). SFT stores **no raw telemetry** (docs/30 §5). |
| **L7** | Trust | **Hash-chained CTE event log → FoodTraze / Hyperledger Fabric anchors** (adopted chaincode, never self-built) | Tamper-evident history (hash chain), externally detectable tampering (Merkle-root anchors), Verify-chain UI. Layered trust: PG=query · Kafka=history · MinIO=evidence · Fabric=proof · Odoo=fiscal. |
| **L8** | Fiscal | **Odoo 18 + MCP gateway** | Money, SRI documents (01/06/07), IVA/ICE/retentions, ATS. **Money never moves inside Soma.** |
| **L9** | Identity / ops | **HashiCorp Vault** (secrets; `secrets.json` dev-only) · **Keycloak** (authn) · **SpiceDB** (relationship-based authz) | Secrets, authentication, authorization. SpiceDB checks at the API boundary **and** at the AI tool boundary; ZedTokens; the RUC boundary is a namespace rule. |

**Layer independence rule:** no layer trusts another layer to do its job (docs/30 §2). In
particular, L3 never computes an algorithm result (that is L5's job), L5 never records a
transaction (L3's job), L3/L5 never move money (L8's job), and nothing ever writes "proof"
except L7.

### 2.1 Diagram — Mermaid

```mermaid
flowchart TB
    subgraph L0["L0 Edge/devices — TypeScript agents (MQTT.js, serialport, WebSerial/USB)"]
        POS_PER["POS peripherals: ESC/POS printers, scales, scanners"]
        GW["Sensor gateways → voyant/sensors/&lt;id&gt;/telemetry"]
    end
    subgraph L1["L1 Clients — TypeScript (soma-ts monorepo): PWA now, iOS/Android/desktop later"]
        PWA["PWA (React + Vite)"]
    end
    subgraph L2["L2 API — Django 5.2 LTS"]
        DRF["DRF + drf-spectacular (existing APIs)"]
        NINJA["Django Ninja (core public API + AI tool boundary, Pydantic = tool JSON schema)"]
        CODEGEN["OpenAPI → openapi-typescript client"]
    end
    subgraph L3["L3 Domain kernel — SomaNetworkCore (Python/Django package)"]
        CORE["identity/SpiceDB · membership/billing · master data · traceability kernel · market transactions · audit · AI tool boundary"]
        VERT["Vertical products = Django apps on top"]
    end
    subgraph L4["L4 Events — Apache Kafka (KRaft) + transactional outbox"]
        KAFKA["tenant/RUC partitions · DLQ · exactly-once"]
    end
    subgraph L5["L5 Algorithms/compute — Voyant: THE calculation platform of record"]
        ALG["pricing · proximity/matching/ranking (Facility GPS) · quality/price matching · predictions PRED-1… · equilibrium calibration · sensor aggregation voyant.windowed_aggregation.v1"]
        VER["Versioned artifacts: version + effective_from"]
    end
    subgraph L6["L6 Data"]
        PG["PostgreSQL — SoR + read models"]
        MINIO["MinIO — WORM evidence + vectors"]
        VST["Voyant analytics: DuckDB / Iceberg / Trino"]
    end
    subgraph L7["L7 Trust"]
        CHAIN["Hash-chained CTE event log → Fabric Merkle anchors (adopted chaincode) · Verify-chain UI"]
    end
    subgraph L8["L8 Fiscal — Odoo 18 + MCP gateway"]
        ODOO["SRI 01/06/07 · IVA/ICE/retentions · ATS — money never moves inside Soma"]
    end
    subgraph L9["L9 Identity/ops"]
        VAULT["Vault (secrets; secrets.json dev-only)"]
        KC["Keycloak (authn)"]
        SPICE["SpiceDB (authz: API + AI tool boundary, ZedTokens, RUC namespace)"]
    end
    PWA --> DRF
    PWA --> CODEGEN
    CODEGEN --> NINJA
    DRF --> CORE
    NINJA --> CORE
    VERT --> CORE
    CORE --> KAFKA
    CORE <-->|"compute requests/subscriptions ↔ versioned results"| ALG
    ALG --> VER
    GW --> ALG
    POS_PER --> PWA
    CORE --> PG
    KAFKA --> MINIO
    CORE --> CHAIN
    CORE -->|"RUC-guarded writes"| ODOO
    CORE --> SPICE
    NINJA --> SPICE
    CORE --> VAULT
    PWA --> KC
```

### 2.2 Diagram — ASCII

```
 ┌──────────────────────────────────────────────────────────────────────────────────┐
 │ L9 Identity/ops   Vault (secrets) · Keycloak (authn) · SpiceDB (authz)           │
 │                    checks at API boundary AND AI tool boundary · RUC namespace    │
 └──────────────────────────────────────────────────────────────────────────────────┘
 ┌──────────────────────────────────────────────────────────────────────────────────┐
 │ L8 Fiscal         Odoo 18 + MCP gateway — SRI 01/06/07, IVA/ICE/ret., ATS        │
 │                    MONEY NEVER MOVES INSIDE SOMA                                  │
 └──────────────────────────────────────────────────────────────────────────────────┘
 ┌──────────────────────────────────────────────────────────────────────────────────┐
 │ L7 Trust          hash-chained CTE log → Fabric Merkle anchors · Verify-chain UI │
 │                    PG=query · Kafka=history · MinIO=evidence · Fabric=proof       │
 └──────────────────────────────────────────────────────────────────────────────────┘
 ┌──────────────────────────────────────────────────────────────────────────────────┐
 │ L6 Data           PostgreSQL (SoR + read models) · MinIO (WORM evidence+vectors) │
 │                    Voyant analytics stores (DuckDB / Iceberg / Trino)             │
 └──────────────────────────────────────────────────────────────────────────────────┘
 ┌──────────────────────────────────────────────────────────────────────────────────┐
 │ L5 Algorithms     VOYANT — THE calculation platform of record                    │
 │                    pricing · proximity/matching/ranking (Facility GPS geometry)  │
 │                    quality/price matching · predictions PRED-1… · equilibrium    │
 │                    calibration · sensor aggregation (voyant.windowed_aggregation │
 │                    .v1) → VERSIONED artifacts (version + effective_from)         │
 └────────────────────────────────┬─────────────────────────────────────────────────┘
                                  │ versioned results (topic/API)
 ┌────────────────────────────────┴─────────────────────────────────────────────────┐
 │ L4 Events         Apache Kafka (KRaft) + transactional outbox                    │
 │                    partition = tenant/RUC · DLQ · exactly-once                   │
 └────────────────────────────────┬─────────────────────────────────────────────────┘
 ┌────────────────────────────────┴─────────────────────────────────────────────────┐
 │ L3 Domain kernel  SomaNetworkCore (Python/Django package, DEC-23)                │
 │                    identity/SpiceDB · membership/billing · master data ·         │
 │                    traceability kernel · market TRANSACTIONS · audit ·           │
 │                    AI tool boundary   [verticals = Django apps on top]           │
 └────────────────────────────────┬─────────────────────────────────────────────────┘
 ┌────────────────────────────────┴─────────────────────────────────────────────────┐
 │ L2 API            Django 5.2 LTS — DRF + drf-spectacular (existing, kept)        │
 │                    + Django Ninja (new core API + Yachaq AI tool boundary)       │
 │                    OpenAPI → openapi-typescript → client generated from contract │
 └────────────────────────────────┬─────────────────────────────────────────────────┘
 ┌────────────────────────────────┴─────────────────────────────────────────────────┐
 │ L1 Clients        TypeScript — PWA now; iOS/Android/desktop later (soma-ts)      │
 │                  Flutter REMOVED (owner decision — migration landed)             │
 └────────────────────────────────┬─────────────────────────────────────────────────┘
 ┌────────────────────────────────┴─────────────────────────────────────────────────┐
 │ L0 Edge/devices   TypeScript agents — MQTT.js · serialport · WebSerial/USB       │
 │                    POS peripherals (ESC/POS, scales, scanners) · sensor gateways │
 │                    → voyant/sensors/<id>/telemetry                                │
 └──────────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Language, runtime & API framework policy

### 3.1 Language/runtime policy (locked)

| Language | Domain (locked) | Rationale (brief) |
|---|---|---|
| **Python** | Server domain (Django: SomaNetworkCore + vertical apps) + data/ML tooling | Django 5.2 LTS + DRF is the existing, tested code base (`pyproject.toml`: `django>=5.2,<5.3`, `djangorestframework`, `drf-spectacular`, `celery`, `psycopg`, `uvicorn`). The domain is business-rule-heavy and audit-heavy — one language for domain + data tooling keeps the kernel extractable as one package (DEC-23). |
| **TypeScript** | All clients (L1) + all edge/device agents (L0) | POS and sensor hardware ecosystems are TypeScript-first (Epson ePOS JS SDK, ESC/POS, WebSerial/WebUSB, MQTT.js, serialport — DEC-L24). One `soma-ts` monorepo exports PWA now and iOS/Android/desktop later from the same base. |
| **Rust** | **Measured seams only** (§3.2) | Performance and integrity-critical code where a benchmark or a proof obligation justifies a second language. Everything not listed in §3.2 is Python or TypeScript. |

**Flutter is REMOVED** (owner decision 2026-12-08, DEC-L24/DEC-L10 supersession): no new
Flutter/Dart code; `somaflutter/` was deleted when the TypeScript migration landed (DEC-L24) and is not part of the stack.

### 3.2 Rust seam policy (locked — exhaustive)

Rust is permitted in **exactly three** places:

1. **Hash-chain / Merkle verification engine** — PyO3/maturin extension, **conformance-tested
   to equal the Python reference** (`apps/traceability/domain/hashing.py`). The Python
   reference remains normative; the Rust engine is a performance seam, verified by a
   differential/conformance test suite before it may serve any request.
2. **Kafka stream hot paths — WHEN MEASURED** only. A Rust consumer/processor may replace a
   Python one **only after** a measurement shows the Python path misses a defined latency or
   throughput target. The measurement (before/after, method, numbers) is recorded before the
   seam is accepted. No speculative Rust.
3. **Edge firmware** (L0 device-side firmware where an MCU or bare-metal target requires it).

Explicitly **not Rust:** Fabric chaincode (**Go/TypeScript** — adopted chaincode, never
self-built and never rewritten in Rust); everything else in the stack is **Python or
TypeScript**. Introducing Rust outside these three seams requires a Platform Owner ruling and
a revision entry in this document.

### 3.3 API framework policy (locked)

| Surface | Framework (locked) | Rationale (brief) |
|---|---|---|
| **Existing APIs** | **DRF + drf-spectacular** (kept) | They are built, tested and in use; rewriting them delivers no value. drf-spectacular keeps their OpenAPI current. |
| **New SomaNetworkCore public API** | **Django Ninja** | Pydantic schemas give typed, validated contracts and generate OpenAPI for free. |
| **Yachaq AI tool boundary** | **Django Ninja** | A Ninja/Pydantic schema **is** the AI tool JSON schema — one definition, three consumers: HTTP API, TypeScript client codegen, AI tool registry (DEC-L16). |
| **Client bindings** | **Generated, never hand-written:** OpenAPI → TypeScript via `openapi-typescript` | The server contract is the single source of truth; the `soma-ts` client is regenerated on contract change (STACK-3). |

**Rule:** no hand-maintained duplicate of a server contract in TypeScript. The codegen
pipeline is the only way a client learns the API. ⏳ (pipeline not yet in place — STACK-3).

---

## 4. The Voyant algorithm contract (CENTERPIECE — normative)

> **"Algorithms for pricing, proximity and so forth are managed in Voyant."** This section is
> the normative expansion of that owner requirement. The sensor-data seam details (registry
> sync, telemetry ingest, windowed aggregates) remain governed by VOYANT-INT-SOMAFOOD-1.0
> (`voyant/docs/INTEGRATION_SOMAFOOD.md`, summarized in `docs/30` §5); this section governs
> **algorithm services** — the compute seam.

### 4.1 Algorithm services live in Voyant

Every algorithm in the platform is a **Voyant service**, computed over Voyant's data
repository + calculation tools. The catalog (locked):

| Algorithm family | What Voyant computes | Consumed by (Soma side) |
|---|---|---|
| **Pricing** | Computed rates/price signals per member/plan/market | Market listings, contracts, Odoo invoicing inputs, transparency ledger, Yachaq answers |
| **Proximity / matching / ranking** | Match & rank candidates over **real Facility GPS geometry** (facilities, farms, buyers, transport) | Soma Market matching, work-marketplace proximity, logistics bidding |
| **Quality / price matching** | Quality-scored, price-aware counterpart matching | Market listings, order suggestions |
| **Predictions (PRED-1…)** | Yield, harvest windows, irrigation, pest/disease risk, quality, market demand/price, delivery time | Farm console advisories (advisory-with-provenance), economic engine, logistics ETAs |
| **Economic-equilibrium calibration** | Commission/allocation rates calibrated toward financial equilibrium (within governance bounds — §4.3) | PlanConfig rate application, settlement, commission invoicing |
| **Sensor aggregation** | Windowed aggregates `voyant.sensor.aggregates` (schema `voyant.windowed_aggregation.v1`) and derived metrics | SFT threshold engine (TEL-4), read models, advisories |

SomaNetworkCore **computes none of these**. Soma may do trivial presentation formatting and
arithmetic that merely applies a published rate (e.g. `amount × published_rate`); any
*derivation of a rate, score, rank, prediction or calibration* is Voyant's, without exception.

### 4.2 Versioned results — computed once, consumed everywhere

1. **Every** computed rate, ranking, score or prediction is published as a **versioned
   artifact**: a Kafka topic message and/or an API record carrying at minimum
   **`version`** (monotonic per artifact kind/scope) and **`effective_from`** (date/time from
   which the value applies), plus provenance (inputs/dataset window, algorithm id, computed_at).
2. **Computed ONCE, consumed everywhere.** The same published artifact feeds: market listings,
   contracts, Odoo invoices, the public transparency ledger, and Yachaq AI answers.
   **Architectural rule: no divergent values in two places.** If any consumer shows a value
   that differs from the published artifact, that is a defect — the artifact is the truth, and
   the consumer is wrong.
3. Artifacts are **immutable once published**; a correction is a **new version** with a new
   `effective_from`, never an edit of an old one. History stays auditable.

### 4.3 SomaNetworkCore consumes + enforces

1. **Apply & record.** SomaNetworkCore applies the published rate/rank to a transaction and
   **RECORDS the rate `version` + `effective_from` on every order and invoice** it causes.
   Historical transactions therefore remain explainable against the exact value that was in
   force — historical auditability is a hard requirement, not a nicety.
2. **Governance values Voyant may NEVER touch** (engine exclusion list):
   - **commission FLOORS** (the only hard-set economic values — changed only by platform
     governance, never by the engine: docs/31 §6.6/§6.3, BILL-5);
   - **accepted transaction prices** (a price agreed by counterparties is a decision, not a
     computation);
   - **fixed sponsorship contract prices**;
   - **plan configuration** (PlanConfig: `billing_mode`, `fixed_amount`, tier gates).
   Voyant may *recommend* changes to any parameter outside this list; it may never write or
   silently alter the values in it.
3. **Recommendation ≠ decision.** A Voyant output (rank, price proposal, calibration) is a
   **recommendation** until a **human — or an audited AI action explicitly delegated by a
   human — accepts it**. Acceptance is recorded in Soma's audit trail with actor, timestamp
   and the artifact version accepted.

### 4.4 Seam mechanics (Soma ↔ Voyant)

| Direction | Mechanism | Rules |
|---|---|---|
| **Soma → Voyant** | Compute requests / subscriptions (HTTP per the Voyant contract; subscription to result topics) | Request carries scope (tenant, entities, artifact kind, window). Tenancy via **`X-Tenant-ID`** (and `tenant_id` field). |
| **Voyant → Soma** | Versioned result topics (Kafka) and/or versioned read APIs | Every payload carries `version` + `effective_from` + provenance (§4.2). |
| **Retry policy** | Per **Voyant contract §10.6** | Exponential backoff on **5xx**; **never retry 4xx** (a 4xx is a caller defect — retrying hides it). Circuit breaker + honest degradation on exhaustion (docs/30 §3.2–3.3). |
| **Tenancy** | `X-Tenant-ID` header / `tenant_id` field on every call and every artifact | RUC boundary respected end-to-end; artifacts are tenant-scoped unless explicitly published as network-level (e.g. equilibrium calibration). |
| **Auth** | Service credentials (Keycloak/Vault on Voyant's side; SpiceDB RBAC per docs/30 §5.3) | Least privilege: compute-request role ≠ registry-write role. |

### 4.5 Failure posture (honest degradation)

**If Voyant is unavailable, transactions use the LAST PUBLISHED rate version (recorded with
its `version` + `effective_from` on the transaction) — never an invented one.** The UI and
the records state the real condition (e.g. "rate: version 7, effective 2026-12-01 — live
refresh unavailable"). If **no** rate version has ever been published for the scope, the
transaction **fails visibly** (⛔ no rate) rather than guessing. This is the honest
degradation contract of `docs/30` §3.3 applied to computation: **never fabricate a computed
value.** Sensor side: existing posture unchanged (docs/30 §5 — SFT stores no raw telemetry;
aggregates degrade to "consumer lag / anchor pending" style truthfulness).

---

## 5. Ownership boundary table — who owns what

One row per concern. "Owner" = the single system of record for that concern. A second system
may **consume** the concern's output but never **originate** it.

| # | Concern | Owner (system of record) | What it does | What it must never do | Seam / enforcement |
|---|---|---|---|---|---|
| 1 | **Identity** (authentication, users, RUC/company identity) | **Keycloak** (authn) + **Odoo** (RUC/company truth) | Authenticates users/services; Odoo holds legal RUC/company masters | Soma must never mint fiscal identity; Keycloak must never hold business roles | OIDC at L2; Odoo write guard (docs/30 §2) |
| 2 | **Secrets** | **HashiCorp Vault** | Dynamic secrets, rotation, audit trail (incl. Voyant `vdt_…` device tokens) | `secrets.json` in production — **never** (dev-only convenience) | Fail-closed loader; Vault custody TEL-1 (docs/30 §3.1.4) |
| 3 | **Authorization** | **SpiceDB** | Relationship-based authz: checks at the **API boundary** and the **AI tool boundary**; ZedTokens; RUC boundary as a **namespace rule** | No permission decision may be hard-coded in a view, task or AI tool outside a SpiceDB check | API middleware + tool-boundary check (DEC-L16, §6.3) |
| 4 | **Sensor data** | **Voyant** | ALL sensor data is ingested and saved in Voyant (MQTT `voyant/sensors/<id>/telemetry`, HTTP push/batch/webhook); analytics stores | SFT must **never** store raw telemetry or grow a telemetry store (docs/30 §5/§7) | Seam contract VOYANT-INT-SOMAFOOD-1.0; SFT keeps registry + metric catalog + thresholds only |
| 5 | **Algorithms** | **Voyant** (THE calculation platform of record) | All computations (§4.1), published as versioned artifacts | Never touch governance values (floors, accepted prices, fixed sponsorship prices, plan config); never record transactions | §4 (this doc); contract §10.6 retries; `X-Tenant-ID` |
| 6 | **Transactions** (market orders, listings, settlement state) | **SomaNetworkCore** | Market TRANSACTIONS, orders, membership/billing state, traceability events | Never compute the rates it applies (consume Voyant artifacts only); never move money | Transactional outbox → Kafka (L4); rate version recorded per §4.3 |
| 7 | **Money / taxes** | **Odoo 18** (+ MCP gateway) | Invoices, SRI documents (01/06/07), IVA/ICE/retentions, ATS, payments | **Money never moves inside Soma** — no wallet balances, no payment ledger in Soma; no fabricated fiscal documents | RUC-guarded ERP calls; frozen contract `docs/integration/ODOO_FINANCE_POS_CONTRACT.md` |
| 8 | **Evidence** (COAs, factura/RIDE PDFs, photos, certificates) | **MinIO** | Immutable WORM evidence + vector embeddings for AI retrieval; content-addressed, idempotent writes | Never mutable after object-lock; never authoritative for *state* (that is Postgres/Kafka) | Object-lock + versioning; hashes published into the event chain (docs/30 §2) |
| 9 | **Proof** (tamper-evidence) | **FoodTraze / Hyperledger Fabric** | Periodic Merkle-root anchors of hash-chained event batches; Verify-chain UI truth | **Never self-build a chain** (adopted chaincode, Go/TS — never Rust); never claim an anchor that is not there ("anchor pending" instead) | Hash chain `apps/traceability/domain/hashing.py` → anchor jobs (docs/30 §2/§4) |
| 10 | **Audit** | **SomaNetworkCore** (audit log + hash-chained CTE event log) | Who/what/when/before/after/reason on every mutation; rate-version provenance on transactions | Never silent mutation (soft-delete + audit everywhere); never an unaudited AI action | `apps/core.models.AuditLog` ✅; audit rows ride the L7 chain for proof; fiscal audit trail lives in Odoo |

**Cross-cutting rule:** when two rows could both claim a concern, the row with the *narrower*
mechanism wins (e.g. SpiceDB owns *authorization decisions*, the API layer owns *where checks
happen*). Where a seam contract names an owner explicitly (Odoo contract, Voyant contract),
that contract's split governs.

---

## 6. Data-flow walk-throughs

### 6.1 (a) Sensor reading → Voyant → prediction consumed by Soma

```
 [sensor device / gateway (L0, TS agent)]
        │  MQTT  voyant/sensors/<id>/telemetry   (or HTTP push/batch/webhook)
        ▼
 [VOYANT — sensor-data SoR (L5/L6)]
        │  raw readings saved (its PostgreSQL/DuckDB/Iceberg)   ← SFT stores NONE of this
        │
        ├─ windowed aggregation voyant.windowed_aggregation.v1
        │        → Kafka topic voyant.sensor.aggregates ──────────────┐
        │                                                             │
        ├─ prediction services (PRED-1…: yield, harvest window,      │
        │   irrigation, pest/disease risk, quality, demand/price,    │
        │   delivery time) → versioned artifacts                     │
        │        (version + effective_from + provenance) ──────────┐  │
        ▼                                                          │  │
 [SomaNetworkCore (L3)] ◀─────────────────────────────────────────┘  │
        │  consumes PRED rows READ-ONLY (advisory-with-provenance)    │
        │  consumes aggregates (stable consumer group, TEL-2) ◀──────┘
        │  threshold evaluation over consumed values (TEL-4, thresholds live in SFT)
        ▼
 [read models / farm console / Yachaq answers] — every advisory shows its
   provenance (artifact version + effective_from). Soma computes nothing over raw telemetry.
```

Rules enforced in this flow: raw telemetry never enters SFT (docs/30 §5); predictions are
read-only consumptions with provenance (DEC-L17); on Voyant outage the last published values
are shown as-of their `effective_from` — stale-but-honest, never invented (§4.5).

### 6.2 (b) Market purchase: versioned rate → order → invoice → CTE chain → Fabric anchor

```mermaid
sequenceDiagram
    participant V as Voyant (L5)
    participant S as SomaNetworkCore (L3/L4)
    participant O as Odoo 18 (L8)
    participant M as MinIO (L6)
    participant F as Fabric / FoodTraze (L7)
    V->>S: versioned rate artifact (version + effective_from)
    Note over S: listing shows price computed ONCE from that artifact
    S->>S: buyer accepts → order created (records rate version + effective_from)
    S->>O: invoice request (RUC-guarded: 01 factura / 07 retención as applicable)
    O-->>S: fiscal document status (pending emission if SRI unreachable — never fabricated)
    S->>S: CTE events hash-chained (outbox → Kafka, partition=tenant/RUC)
    S->>M: evidence files (factura PDF, receipts) — WORM, content-addressed
    S->>F: periodic Merkle-root anchor of event batch (+ Kafka offsets)
    Note over S,F: Verify-chain: hash-chain OK + on-chain anchor (or "anchor pending")
```

ASCII summary:

```
 Voyant            SomaNetworkCore               Odoo 18              MinIO / Fabric
 ──────            ───────────────               ───────              ──────────────
 rate artifact ──▶ listing price (computed ONCE)
 (version +        │
  effective_from)  ├─ buyer accepts → ORDER (records rate version + effective date)
                   ├─ invoice request (RUC guard) ─▶ 01/06/07, IVA/ICE/ret., ATS
                   │                                 (unreachable ⇒ "pending emission",
                   │                                  NEVER a fabricated access key)
                   ├─ CTE events, hash-chained (outbox → Kafka, key=tenant/RUC)
                   ├─ evidence (factura PDF, receipts) ─────────────▶ MinIO (WORM)
                   └─ Merkle-root anchor of event batches ─────────▶ Fabric (proof)
                        commission settlement → Odoo commission factura (docs/31 §6.5/§6.8)
```

The single economic engine rule (docs/31 §6.6): the rate version on the order is the same
artifact shown in the listing, used for the Odoo invoice, published to the transparency
ledger and quoted by Yachaq — **computed once, never divergent** (§4.2).

### 6.3 (c) AI assistant action → tool boundary → domain write → audit

```
 [user asks Yachaq]
        │
        ▼
 [Yachaq tool-call request (Ninja tool boundary, L2/L3)]
        │  tool schema = Pydantic schema (one definition)
        ▼
 [SpiceDB check AT THE TOOL BOUNDARY — as the asking human]     ← DEC-L16
        │  ZedToken; RUC namespace rule; deny ⇒ tool refuses (no bypass via chat)
        ▼
 [domain write in SomaNetworkCore]  (same code path as a UI write — no AI-only write path)
        │  ├─ soft-delete + audit entry: actor=human (delegated AI action flagged),
        │  │   tool id, params, before/after, reason
        │  ├─ transactional outbox → Kafka (L4)
        │  └─ any rate applied is a versioned Voyant artifact (§4.3), recorded on the record
        ▼
 [audit trail + hash chain (L7)] — the AI action is indistinguishable from a human action
        in evidential quality: same permission check, same audit, same anchoring.
```

Rules enforced in this flow: permissions are evaluated **as the asking human** at the tool
boundary (never as a super-user agent); every AI write is a normal domain write (audited,
outboxed, anchored); a Voyant recommendation surfaced by Yachaq is still a recommendation —
acceptance is recorded (§4.3).

---

## 7. Environment matrix

**Invariant (docs/30 §3): dev and production run the same code paths and the same images.
Promoting to production changes DEPLOYMENT CONFIGURATION ONLY — zero code change.**

| Aspect | Dev (one machine, docker compose) | Production (deployment config only — ⏳ not yet deployed) |
|---|---|---|
| Topology | Single node per component (one compose file) | Replicated per docs/30 §3.1: Kafka 3+ brokers, PG primary + sync standby + failover, MinIO distributed EC:4 + site replication, Vault HA Raft 3, app replicas behind edge |
| Kafka | 1 broker KRaft, RF=1, min.ISR=1 | RF=3, min.ISR=2, unclean leader election OFF; exactly-once producers/consumers |
| PostgreSQL | Single container, local volume, loopback port | Sync standby, automatic failover, read replicas, PITR |
| MinIO | Single drive | Erasure coding EC:4 + site replication; WORM object-lock on evidence |
| Secrets | `secrets.json` (LOCAL DEV ONLY) / single-node Vault for integration checks | Vault HA + auto-unseal; **`secrets.json` must never exist in production** |
| Fabric | Local FoodTraze network (Docker, local CA) | Multi-org network: Raft orderer 3+, ≥2 peers per org, external MSP/CAs |
| Voyant | Voyant dev posture (single broker RF 1) | Voyant prod topology RF 3 / min.ISR 2 — **shared prerequisite** for seam durability (docs/30 §3 note) |
| Clients | PWA against local API (`soma-ts`) | Same PWA build served from the edge; native exports later from the same monorepo |
| Algorithms/Voyant seam | Contract calls against Voyant dev; local fallback posture = last published version | Same code; HA of Voyant bounds seam freshness (§4.5) |
| Code paths | **identical** | **identical** — config only |

Full per-component failsafe/replication detail: `docs/30` §3 (normative). Resilience targets
and drills: `docs/30` §3.5–§3.6 (targets ⏳, measured at first production deployment).

---

## 8. Tracking register (STACK rows)

Honest markers only. Row completion requires evidence (tests, measurements, or a landed
contract), folded back into this table.

| ID | Item | Description | Status | Reference |
|---|---|---|---|---|
| STACK-1 | **Voyant algorithm-services seam** | Soma→Voyant compute requests/subscriptions for pricing, proximity/matching (Facility GPS), quality/price matching, PRED-1… predictions, equilibrium calibration; tenancy via `X-Tenant-ID`; retry policy §10.6 | ⏳ | §4.1/§4.4 · VOYANT-INT-SOMAFOOD-1.0 · `docs/30` §5 (sensor side 🔨 TEL-1) |
| STACK-2 | **Rate versioning / publishing seam** | Versioned artifacts (`version` + `effective_from` + provenance) published once; consumed by listings, contracts, Odoo invoices, transparency ledger, Yachaq; rate version recorded on every order/invoice; failure posture = last published version | ⏳ | §4.2/§4.3/§4.5 · `docs/31` §6.6 (BILL-3, BILL-1…BILL-5 ⏳) |
| STACK-3 | **OpenAPI → TypeScript codegen pipeline** | `openapi-typescript` pipeline: server OpenAPI (drf-spectacular + Ninja) → generated `soma-ts` client; regeneration is the only way clients learn the API | ⏳ | §3.3 · `docs/34` DEC-L24 (`soma-ts` monorepo) |
| STACK-4 | **Django Ninja core API surface** | SomaNetworkCore public API + Yachaq AI tool boundary on Ninja; Pydantic schemas = tool JSON schemas; SpiceDB checks at both boundaries | ⏳ | §3.3 · §6.3 · `docs/32` §2.1 · `docs/34` DEC-L16 |
| STACK-5 | **Rust verify-engine seam** | Hash-chain/Merkle verification engine (PyO3/maturin) with conformance tests == Python reference (reference ✅ `apps/traceability/domain/hashing.py`, tested; Rust engine ⏳); measured-gate policy for any further Rust (§3.2) | ⏳ (Python reference ✅) | §3.2 · `docs/30` §2 |

Related registers (not duplicated here): sensor seam TEL-1…TEL-6 (`docs/30` §5.4) · economic
engine MEM-1…MEM-5 / BILL-1…BILL-5 (`docs/31` §6.9) · module work registration
`docs/35_MODULE_WORK_REGISTRATION.md` · market MT-1…MT-9 (`docs/31` §5).

---

## 9. Cross-reference map

| Document | Relation to this document |
|---|---|
| `docs/30_ARCHITECTURE_AND_RESILIENCE.md` | **Resilience & deployment normative source** (failsafe, replication, ISO mapping, TEL rows). This doc (SFT-36) is the normative source for the *stack definition* and the *algorithm contract*; SFT-30 governs *how it fails safely*. Cross-referenced from SFT-30 §1 and §5. |
| `docs/31_INDUSTRY_CAPABILITY_MATRIX.md` | Verticals, market (MT rows), monetization (DEC-16, PlanConfig), **dynamic economic engine** (§6.6) — the business rules whose *computation* is Voyant's per §4 of this doc. |
| `docs/32_SOMAFOODTRACKING_SPEC.md` | SomaFoodTracking product spec (screens, kernel services map, PRED consumption, Yachaq touchpoints) — the module built on the L3 kernel defined here. |
| `docs/33_SOMAPOS_SPEC.md` | SomaPos spec (POS domain engine, L0 peripherals, settlement) — landing/concurrent; referenced by name. |
| `docs/34_OWNER_DECISIONS_AND_SCOPE_FREEZE.md` | The owner decision register (DEC-L1…DEC-L24): locked stack (DEC-L10), kernel-vs-products (DEC-L8), Yachaq (DEC-L16), predictions on Voyant (DEC-L17), TS client migration (DEC-L24). This doc implements those rulings as one coherent stack definition. |
| `docs/35_MODULE_WORK_REGISTRATION.md` | Module work registration (incl. DEC-23, SomaNetworkCore package extraction) — landing/concurrent; referenced by name. |
| `voyant/docs/INTEGRATION_SOMAFOOD.md` (VOYANT-INT-SOMAFOOD-1.0) | Sensor-data seam contract — governs its seam; the algorithm contract (§4) governs the compute seam. |
| `docs/integration/ODOO_FINANCE_POS_CONTRACT.md` | Frozen Odoo/RUC/SRI contract — governs the fiscal seam (L8). |

**Precedence:** owner rulings (`docs/34`) > this document (SFT-36) > seam contracts for their
own seams > all other engineering documents. Code is the source of truth for *behavior*; this
document is the source of truth for *the stack's definition*. They must agree — any divergence
is a defect against this document until an owner ruling says otherwise.

---

*End of document. Change control: this is a controlled document (SFT-36). Changes to LOCKED
rows (layer table, language policy, Rust seam policy, Voyant algorithm contract, ownership
boundaries) require Platform Owner approval, a version bump and a revision-history entry.
Status changes (STACK row completions, measured values) are folded back in with honest status
markers.*
