# SFT-03 — System Architecture

**Document ID:** SFT-03 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Draft for approval · **Owner:** Platform Owner · **Next review:** 2027-06-04
**Normative:** ISO/IEC/IEEE 42010:2011 · **Related:** ADR-SFT-001..004, SFT-02, SFT-04, SFT-06, SFT-07

---

## 1. Architecture Views (42010 stakeholders/concerns)

| View | Stakeholder | Concern | Section |
|---|---|---|---|
| Context | Everyone | What connects to what | §2 |
| Component | Developers | Modules, responsibilities, patterns | §3, §4 |
| Data | Data/compliance | Where truth lives, immutability | §5, SFT-06 |
| Deployment | Operations | Runtime topology, sizing | §6 |
| Security | Security owner | Boundaries, trust zones | SFT-09 |

## 2. System Context

```
                       ┌──────────────────────────────┐
  Consumers ──QR──────▶│  SomaStory / TrustQR portal  │ (public, read-only)
                       └──────────────┬───────────────┘
  Field/Process/Logistics ──events───▶│
  Auditors ──exports────────────────▶ │   ┌────────────────────────────────────┐
  Partner softwares ──SomaLink──────▶ │   │  SOMAFOODTRACKING PLATFORM         │
                                      └──▶│  Django modular monolith (SomaCore)│
                                          │  ┌──────────────────────────────┐  │
                                          │  │ interop: SomaNexus (BONG) ·   │  │
                                          │  │ SomaInspect (PIPE) · SomaLink │  │
                                          │  ├──────────────────────────────┤  │
                                          │  │ traceability · recall ·       │  │
                                          │  │ compliance · sustainability · │  │
                                          │  │ directory · catalog(VDB/PDB)  │  │
                                          │  │ trust(DPP) · identity (SSO)   │  │
                                          │  └──────────────────────────────┘  │
                                          └───┬──────────────┬────────────────┘
                              adapters/odoo  │              │ adapters/fabric
                              (ACL)          │              │ (ACL, optional)
                              ▼              ▼              ▼
                  ┌───────────────────────┐   ┌─────────────────────────┐
                  │ SOMATECH-ODOO-BRIDGE  │   │ Traceability engine      │
                  │ (SRS-BRIDGE-2026-001) │   │ (FoodTraze OSS network,  │
                  └───────────┬───────────┘   │  Hyperledger Fabric)     │
                              ▼               │  [ADR-SFT-001/002]       │
                  ┌───────────────────────┐   └─────────────────────────┘
                  │ Odoo 18 + l10n_ec*    │
                  │ (system of record)    │
                  └───────────────────────┘
```

**Non-negotiable boundary (ADR-SFT-003):** only `adapters/odoo` may speak to the bridge; only the
bridge speaks to Odoo. Feature code never reaches the ERP directly.

## 3. Technology Stack & Design Patterns

Stack per ADR-SFT-004: Python 3.12 · Django 5 LTS · DRF + drf-spectacular · PostgreSQL 16 ·
Redis · Celery · HTMX · Docker · Nginx · ASGI.

### 3.1 Layering (clean/hexagonal, pragmatic Django form)

```
apps/<context>/domain/        pure Python: entities, value objects, domain events,
                              repository & service interfaces   (no Django imports)
apps/<context>/application/   use-cases / application services  (orchestration, UoW)
apps/<context>/infrastructure/ Django models, ORM repositories, bridge clients, serializers
apps/<context>/api/           DRF views/controllers — thin, schema-validated
```

### 3.2 Patterns and where they apply

| Pattern | Applied to |
|---|---|
| Ports & Adapters / Anti-Corruption Layer | Odoo bridge client, Fabric gateway, IdP, object storage — legacy/vendor models never leak into domain |
| DDD aggregates | `Lot` (with genealogy edges), `EventBatch`, `RecallCase`, `CompliancePack`, `SupplierProfile`, `ProductProfile` |
| Value objects | `KDEValue`, `LotRef`, `GTIN`, `GeoPoint/PlotGeometry`, `CertificateRef` |
| Domain events | `LotCreated`, `CTERecorded`, `TransformationRecorded`, `RecallOpened`, `ClaimPublished` |
| Repository + Unit of Work | interfaces in domain, Django ORM impl in infrastructure, `transaction.atomic()` as UoW |
| Transactional Outbox | domain events → outbox table → Celery dispatcher → SomaLink webhooks / Fabric anchoring |
| CQRS-lite | materialized read models: lot genealogy graph, portal journey timeline, recall impact set |
| Gateway (BONG feature) | **SomaNexus**: common API façade → per-backend adapters (OdooBridgeAdapter, FabricAdapter, future METRC-like adapters) |
| Decorator / middleware (PIPE feature) | **SomaInspect**: capture/diff/replay middleware wrapping every adapter call |
| Strategy + Registry | CTE type handlers; compliance pack checks; KDE validators |
| Specification | KDE completeness & cross-field rules (FR-SFT-02), pack-specific rules |
| Idempotency keys | all event ingestion endpoints (retry-safe sync from bridge) |

### 3.3 SomaNexus (BONG feature) and SomaInspect (PIPE feature)

- **SomaNexus** exposes the *common* API (SFT-07) and normalizes calls to backends. Backends are
  pluggable adapters with per-backend mapping tables and quirk-isolation; clients never see vendor
  shapes. Failure policy per call class: read-through cache, write-through with outbox retry.
- **SomaInspect** intercepts every adapter request/response: stores redacted payload, correlation
  ID, timing, diff vs schema; provides filtering UI and safe replay into non-prod. This is the
  debugging backbone for all Odoo/bridge integration work (and the audit input channel).

## 4. Component Responsibilities (Django apps of SomaCore)

| App | Responsibility | Key FRs |
|---|---|---|
| `interop` | SomaNexus, SomaInspect, SomaLink, schema registry | FR-SFT-43/48/49/50/51 |
| `traceability` | CTE/KDE store, lots, genealogy, reconciliation | FR-SFT-01..10 |
| `directory` | SomaDirectory (orgs, facilities, licenses, contacts) | FR-SFT-44 |
| `catalog` | SomaVDB / SomaPDB reference data | FR-SFT-46/47 |
| `identity` | SomaID (OIDC SSO, roles/RBAC, tenant mapping) | FR-SFT-45 |
| `recall` | recall simulation/execution, notifications | FR-SFT-17..21 |
| `compliance` | packs, CCP, certificates, evidence manifests | FR-SFT-22..28 |
| `sustainability` | carbon, plots/geo, ESG aggregates, claims | FR-SFT-29..32 |
| `trust` | supplier credentials, trust profiles, DPP export | FR-SFT-33..36 |
| `portal` | SomaStory/TrustQR public pages, QR + digital link | FR-SFT-11..16 |

## 5. Data Architecture

- **PostgreSQL = system of record** for platform data and the **append-only event store** (each
  event row carries `prev_hash`/`hash` chain — tamper-evident, NFR-SFT-15).
- **Odoo = business system of record**: products, partners, fiscal documents. Soma stores
  *references* (bridge document IDs) and denormalized display data — never competing masters
  (FR-SFT-37).
- **Traceability engine (FoodTraze Fabric network)** stores/anchors events when the blockchain
  track is enabled (ADR-SFT-001): engine-agnostic event IDs, hash of event batch anchored on-chain.
- Evidence files: S3-compatible object storage, referenced by hash from event rows.

## 6. Deployment View

| Environment | Topology | Notes |
|---|---|---|
| Dev | docker-compose: SomaCore (web+worker), Postgres, Redis, MinIO, bridge → Odoo dev | Fabric optional profile |
| Staging | Same + Fabric network profile, SomaInspect enabled in capture mode | parity target |
| Prod | Nginx → ASGI (Uvicorn/Gunicorn) ×2, Celery worker ×2, Postgres (managed/HA), Redis, object storage | ≈8 GB class without Fabric; documented larger envelope with Fabric (ADR-SFT-001) |

Sizing/continuity targets: NFR-SFT-04..06. DR: Postgres PITR + object-storage versioning; RPO ≤ 6 h
minimum (NFR-SFT-06).

## 7. Architecture Decision Records

| ADR | Decision |
|---|---|
| ADR-SFT-001 | Ledger strategy: hash-chained immutable store baseline + optional Fabric anchoring (matrix, deferred final call to P1 spike) |
| ADR-SFT-002 | Reuse FoodTraze OSS network/explorer where complete; integrate behind `adapters/fabric` |
| ADR-SFT-003 | All Odoo access via SOMATECH-ODOO-BRIDGE only |
| ADR-SFT-004 | Modern Django stack; OpenTHC features re-implemented as Soma services (§3.2/§3.3) |

## 8. Evolution Rules

1. Start as a **modular monolith**; a bounded context may be extracted to its own service only
   with an ADR (deployment cost must fit the envelope).
2. The common API (SFT-07) is the only external contract; internal module APIs are free to change.
3. Adapters are the only place vendor/legacy shapes may exist (anti-corruption rule).
4. Every new integration backend requires: adapter + mapping table + SomaInspect coverage + row in
   SFT-05 reuse matrix.
