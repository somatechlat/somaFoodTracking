# ADR-SFT-004 — Modern Django Stack; OpenTHC Features Re-Implemented, Not Adopted

**Document ID:** ADR-SFT-004 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Accepted (operator directive, 2026-12-04) · **Decider:** Platform Owner
**Related:** SFT-02 §5.8, SFT-03, SFT-05, ADR-SFT-002, ADR-SFT-003

---

## 1. Context

SomaFoodTracking needs an interoperability layer with proven feature precedents: OpenTHC defines
the exact feature set for multi-vendor interoperability in a regulated seed-to-sale domain
(common API + JSON-Schema data models, Directory, SSO, VDB/PDB reference databases, BONG
normalization gateway, PIPE payload-inspection proxy, P2P/Pub direct connect). However, OpenTHC's
implementation is built on older technology (legacy PHP stack, aging conventions) that we do not
want to inherit.

## 2. Decision

**We adopt OpenTHC's features and design ideas. We do not adopt OpenTHC's code.**

All Soma-owned services are implemented on a **modern Django stack**:

| Concern | Choice | Notes |
|---|---|---|
| Language / runtime | Python 3.12+ | Type hints everywhere; `mypy` strict on domain layer |
| Web framework | **Django 5 LTS** | Batteries-included admin, ORM, auth, security defaults |
| API | **Django REST Framework** + `drf-spectacular` | OpenAPI 3 contract generated from code; JSON-Schema validation layer on top (FR-SFT-51) |
| Architecture | **Clean / hexagonal** with DDD tactical patterns | Domain core free of framework imports; ports & adapters at the edges (§4) |
| Async jobs / outbox | **Celery** + transactional **outbox pattern** | Reliable event publishing to SomaLink/Fabric |
| Data store | **PostgreSQL 16** | System of record + append-only event store (hash-chained) |
| Cache / broker | **Redis** | Cache, Celery broker, rate limiting |
| SSO | **OpenID Connect** (SomaID) | Django as RP; standard OIDC for partner federation |
| Frontend | Django templates + **HTMX** (portal & admin), no SPA unless needed | Fast, accessible, SEO-friendly TrustQR pages |
| Packaging / ops | Docker, Nginx, ASGI (Uvicorn) | Fits the ≈8 GB class envelope (SFT-01 C-4) |

**Design patterns mandated** (best practice of the stack, SFT-03 §3):

- Ports & Adapters (anti-corruption layers at Odoo bridge, traceability engine, IdP)
- DDD: bounded contexts, aggregates, value objects, domain events, repositories, Unit of Work
- CQRS-lite read models (genealogy graph, portal views)
- Transactional Outbox for event publication
- Gateway pattern (SomaNexus = BONG feature), Decorator/middleware pipeline (SomaInspect = PIPE feature)
- Strategy + Registry for CTE types and compliance packs; Specification for KDE validation

## 3. Alternatives Considered

| Option | Why rejected |
|---|---|
| Adopt/fork OpenTHC code (PHP) | Legacy tech, divergent conventions, double maintenance; contradicts operator directive |
| Node/Java/Go services | Viable, but team velocity and admin/ORM ecosystem favor Django; one stack for one team |
| Odoo module-only implementation | Couples traceability to ERP internals; contradicts standalone-platform decision (SFT-01 §4.1) and D-08/D-09 bridge rule |
| Microservices from day one | Operational overhead vs ≈8 GB envelope; we start as a **modular monolith** with extractable bounded contexts |

## 4. Consequences

- Positive: one modern stack, one convention set, generated API contract, strong security defaults,
  fast feature delivery; OpenTHC's battle-tested *feature scope* is captured without legacy debt.
- Negative: we own the interoperability layer's implementation effort (mitigated by SFT-05: reuse
  FoodTraze where complete, keep our code thin).
- Guardrail: any Soma service must remain replaceable behind its port; the common API (SFT-07) is
  the only contract external systems may rely on.
- Compliance: dependency rule SFT-00 §7 applies to every new Python package.

## 5. OpenTHC Feature → Implementation Conventions

| OpenTHC feature | Soma implementation | Django-level home |
|---|---|---|
| Common API + schemas | SomaCommon API `/api/v1` | `interop/api` + `schemas/` (JSON-Schema sources) |
| CRE registry | Traceability Core | `traceability/` app |
| Directory | SomaDirectory | `directory/` app |
| SSO | SomaID (OIDC) | `identity/` app |
| VDB / PDB | SomaVDB / SomaPDB | `catalog/` app |
| BONG gateway | SomaNexus | `interop/gateway/` + `adapters/*` |
| PIPE inspector | SomaInspect | `interop/inspect/` (middleware + UI) |
| P2P/Pub | SomaLink | `interop/link/` (webhooks, subscriptions) |
