# SomaFoodTracking — Farm-to-Fork Food Traceability Platform

> **by [somatech.dev](https://somatech.dev)** · Apache License 2.0 · AI-powered by the SOMA AI agent

## 🟢 Running locally (demo)

| URL | What |
|---|---|
| **http://localhost:8000/** | Landing page (links to everything) |
| **http://localhost:8000/t/DEMO-LOT-001** | TrustQR consumer journey — full farm-to-fork timeline + SOMA AI story |
| **http://localhost:8000/t/DEMO-LOT-002** | Second product story |
| **http://localhost:8000/api/docs** | SomaCommon API — OpenAPI docs (interactive) |
| **http://localhost:8000/admin/** | Django admin |
| **http://localhost:8080** | TypeScript PWA client — `soma-ts/` monorepo (React 18 + Vite, screens Home/Capture/Scan/Journey, light/dark) |

### Demo credentials

| Credential | Value |
|---|---|
| Django admin | user `somaadmin` · password `SomaAdmin!2026` |
| API key (machine) | `Authorization: Bearer soma_61c5a3ee.PN8hDGFfEWQgmxcCc2e36Sv5gXQYRwgZmARSeaRqi8g` + header `X-Tenant: soma-farms` |

```bash
# one-time setup: secrets file + PostgreSQL 16 (the only supported database)
uv run python scripts/init_secrets.py --ai-key "<agent-zero key>"   # writes somafoodtracking/secrets.json (mode 0600, git-ignored)
docker volume create somafoodtracking-pgdata
docker run -d --name somafoodtracking-postgres -e POSTGRES_DB=somafoodtracking \
  -e POSTGRES_USER=somafoodtracking \
  -e POSTGRES_PASSWORD="$(python3 -c "import json;print(json.load(open('somafoodtracking/secrets.json'))['DATABASE']['PASSWORD'])")" \
  -v somafoodtracking-pgdata:/var/lib/postgresql/data -p 127.0.0.1:5432:5432 \
  --restart unless-stopped postgres:16
uv run python manage.py migrate

# start everything
uv run uvicorn somafoodtracking.asgi:application --port 8000 &
cd soma-ts && npm ci && npm run build && cd ..      # TypeScript PWA (npm workspaces monorepo)
python3 scripts/serve_web.py 8080 &                # serves soma-ts/apps/web/dist (SPA fallback)
# seed demo data (idempotent — reprints credentials)
uv run python manage.py seed_demo
```

Secrets never come from environment variables: `somafoodtracking/secrets.json` is the **only**
source of secret material (SECRET_KEY, DB credentials, REDIS_URL, AI key, bridge webhook) — the
settings layer fails closed if it is missing (SFT-09 §5.2). `scripts/init_secrets.py` never
overwrites an existing file. If port 5432 is already taken on your machine, publish another host
port and set `DATABASE.PORT` in `secrets.json` accordingly.

**Document ID:** SFT-README-00 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** IN DEVELOPMENT — SomaFoodTracking (Django) is the traceability engine and the
single source of truth for all flows (farms, crops, harvest, CTE/KDE events, GS1, QR, labs,
cannabis). The FoodTraze stack was evaluated and **fully removed** on 2026-12-09 (DEC-L33 —
upstream has no LICENSE; nothing from it is preserved).
**Owner:** Somatech.dev · **Next review:** 2027-06-04

---

## 1. What SomaFoodTracking Is

SomaFoodTracking is a **food traceability platform** that connects — and does not replace — the
software a food & agri business already runs:

| Layer | Existing asset | Role in SomaFoodTracking |
|---|---|---|
| ERP (system of record) | **Odoo 18 + `l10n_ec*`** (`odoo_saas_ecuador`) | Products, lots (`stock.lot`), partners, stock moves, purchases, sales, electronic invoicing (SRI), quality |
| Integration layer | **SOMATECH-ODOO-BRIDGE** (SRS-BRIDGE-2026-001) | The *only* channel between SomaFoodTracking and Odoo (D-08/D-09) |
| Traceability engine | **SomaFoodTracking Traceability Core** (Django — CTE/KDE event store, hash-chained) | CTE/KDE event recording, immutable audit trail |
| Interoperability layer (built here) | **OpenTHC feature set, re-implemented in Django** — common API & data models, Directory, SSO, VDB/PDB reference DBs, BONG normalization gateway, PIPE payload inspector, P2P/Pub | One neutral, modern contract in front of all systems |
| Build (the glue SomaFoodTracking must own) | — | Event gateway, TrustQR consumer portal, recall engine, compliance packs, sustainability data, vendor trust network, DPP |

**Core principle (operator directive, 2026-12-04):** *use the existing software — do not reuse or
reinvent the wheel. Combine all software in one platform.* Every capability below carries a
**reuse-first decision** in `docs/05_REUSE_AND_SOURCE_STRATEGY.md` (FoodTraze was the reuse
candidate for traceability — evaluated and removed, DEC-L33; ADR-SFT-002 superseded).

**Technology directive (operator, 2026-12-04):** OpenTHC's *features* are adopted, its *technology*
is not. Everything SomaFoodTracking builds runs on a **modern Django stack** with best-practice
design patterns (clean/hexagonal architecture, DDD tactical patterns, ports & adapters). See
`docs/03_SYSTEM_ARCHITECTURE.md` §2 and `docs/adr/ADR-004-django-stack.md`.

**Crop-type scoping (operator, 2026-12-04):** the **OpenTHC feature set applies ONLY to the
cannabis crop type** in the system (cannabis vertical overlay: seed-to-sale stages, strain/variety
catalog, license directory, cannabis track-and-trace normalization — e.g. the CANNACHAIN reference
tenant). **All other crop/food categories follow the CTE/KDE event model** documented in
`docs/06_DATA_MODEL_CTE_KDE.md` (CTE/KDE events, TrustQR, compliance packs). Shared infrastructure (SSO,
Directory, gateway, inspector) serves every tenant; only its cannabis-specific semantics are
scoped to tenants whose crop type is cannabis (data/config scoping per FR-SFT-07, never schema).

### OpenTHC feature → SomaFoodTracking implementation map (cannabis crop-type overlay only)

| OpenTHC feature | SomaFoodTracking implementation | Doc |
|---|---|---|
| Common API + JSON-Schema data models | **SomaCommon API** — one neutral contract (versioned, schema-validated) | SFT-07 |
| CRE (core registry) | **Traceability Core** — CTE/KDE event store (hash-chained, Postgres) | SFT-02 §5.1 |
| Directory (contact / company / license) | **SomaDirectory** — orgs, facilities, licenses, contacts; feeds Vendor Trust Network | SFT-02 §5.6 |
| SSO | **SomaID** — OpenID Connect single sign-on across all platform services | SFT-09 §5 |
| VDB (variety database) | **SomaVDB** — open cultivar/variety reference catalog (crop-agnostic) | SFT-06 §7 |
| PDB (product database) | **SomaPDB** — product interchange profiles (GTIN, attributes) | SFT-06 §7 |
| BONG (normalization gateway) | **SomaNexus** — normalizes the common API to Odoo bridge / traceability engine / future backends | SFT-03 §4 |
| PIPE (proxy w/ payload examination) | **SomaInspect** — integration traffic capture, diff, replay, debug | SFT-03 §4 |
| P2P/Pub (direct connect) | **SomaLink** — webhook subscriptions + event streams between softwares | SFT-07 §7 |
| Seed-to-sale App | CTE capture (field/process/logistics) + genealogy | SFT-02 §5.1 |
| POS retail | Deferred — Odoo POS already covers retail; bridge integration in P5+ | SFT-01 §4.2 |
| Wiki / knowledge base | This documentation set + generated developer portal | this repo |

### Runtime workspace

| Path | Purpose |
|---|---|
| `somafoodtracking/`, `apps/` | SomaFoodTracking platform code (Django, ADR-SFT-004) |
| `soma-ts/` | TypeScript client platform (React + Vite PWA) |
| `foodtraze-network/`, `foodtraze-explorer/` | **REMOVED** 2026-12-09 (DEC-L33 — nothing preserved from FoodTraze) |
| `soma-ui/`, `soma-console/`, `soma-pwa/` | Frontend workspace — Vue 3 + Vite (DEC-L34, SFT-38) |

**Tooling & agent identity (do not "fix" this):** code in this repository is produced by
**Xiaomi MiMo (MiMo Code)** agents. **OpenCode** is the open-source **agent harness** (a CLI
shell, like a terminal) that runs the model — it is **not OpenAI and not a model**. No OpenAI
or other external LLM APIs are used anywhere. Disk paths containing `opencode/` refer to this
harness only.

## 2. Documentation Set (this repository)

| File | Code | Content |
|---|---|---|
| `docs/00_QUALITY_MANUAL.md` | SFT-00 | Document control, hierarchy, roles, ISO coverage (rector document) |
| `docs/01_PROJECT_CHARTER.md` | SFT-01 | Vision, scope, stakeholders, constraints, success criteria |
| `docs/02_SRS.md` | SFT-02 | Software Requirements Specification (ISO/IEC/IEEE 29148) — FR-SFT-xx / NFR-SFT-xx |
| `docs/03_SYSTEM_ARCHITECTURE.md` | SFT-03 | Architecture views, components, deployment, blockchain option |
| `docs/04_INTEGRATION_ODOO_BRIDGE.md` | SFT-04 | Everything needed to connect to the existing Odoo ERP |
| `docs/05_REUSE_AND_SOURCE_STRATEGY.md` | SFT-05 | Build-vs-reuse matrix (FoodTraze evaluated + removed, DEC-L33; OpenTHC, Odoo) + licensing |
| `docs/06_DATA_MODEL_CTE_KDE.md` | SFT-06 | CTE/KDE catalog, lot genealogy, GS1/GTIN, event schemas |
| `docs/07_API_SPECIFICATION.md` | SFT-07 | SomaFoodTracking API surface (common contract) |
| `docs/08_COMPLIANCE_MATRIX.md` | SFT-08 | ISO 22000/22005, HACCP, GlobalG.A.P., FSMA 204, EUDR, DPP, ARCSA/AGROCALIDAD |
| `docs/09_SECURITY_AND_PRIVACY.md` | SFT-09 | ISO/IEC 27001 controls, Ecuador LOPDP, RBAC, secrets |
| `docs/10_RISK_REGISTER.md` | SFT-10 | ISO 31000 risk register R-SFT-001.. |
| `docs/11_TEST_STRATEGY.md` | SFT-11 | ISO/IEC/IEEE 29119 test plan and acceptance |
| `docs/12_ROADMAP.md` | SFT-12 | Phases P1..P6, milestones, dependencies |
| `docs/13_GLOSSARY.md` | SFT-13 | Terms, acronyms, ID conventions |
| `docs/adr/ADR-001-ledger-choice.md` | ADR-SFT-001 | Blockchain vs immutable audit trail (decision matrix, deferred decision) |
| `docs/38_UI_UX_AND_I18N_STANDARD.md` | SFT-38 | UI/UX & i18n normative standard (zero hardcoded strings, es-LA default, centralized design) — BINDING |
| `AGENTS.md` | — | Agent rules digest — binding for every agent |
| `docs/adr/ADR-002-reuse-foodtraze.md` | ADR-SFT-002 | Reuse FoodTraze OSS network vs build own traceability engine — **SUPERSEDED** (FoodTraze removed, DEC-L33) |
| `docs/adr/ADR-003-bridge-only-integration.md` | ADR-SFT-003 | All Odoo access funnels through SOMATECH-ODOO-BRIDGE |
| `docs/adr/ADR-004-django-stack.md` | ADR-SFT-004 | Modern Django stack + design patterns; OpenTHC features re-implemented, not adopted as code |

## 3. Documentation Conventions (inherited from `odoo_saas_ecuador/docs/ISO/README.md`)

- Every document carries: **Document ID, Version, Date, Status, Owner, Next review, Normative references**.
- Cross-references use stable control/requirement IDs: `FR-SFT-*`, `NFR-SFT-*`, `R-SFT-*`, `CM-SFT-*`,
  `KPI-SFT-*`, `ADR-SFT-*`.
- **`[VERIFY]`** marks any statement that is not yet confirmed against a live system or a primary
  source. Nothing marked `[VERIFY]` may be treated as fact.
- Normative standards used: ISO 9001:2015, ISO/IEC 27001:2022, ISO 22301, ISO 31000,
  ISO/IEC/IEEE 29148:2018, ISO/IEC/IEEE 29119:2022, ISO 22005:2007 (traceability),
  ISO/IEC/IEEE 42010 (architecture descriptions).

## 4. Coordination (multi-agent work in progress)

- A parallel agent (**MiMo Code**) is **auditing the Odoo ERP localization** (`odoo_saas_ecuador`).
  Audit findings feed `docs/04` (integration), `docs/08` (compliance) and `docs/10` (risks).
- This repository **reads** `odoo_saas_ecuador` but never writes to it. Integration assumptions are
  sourced from its `docs/srs/` and `docs/ISO/` collections and marked `[VERIFY]` where the audit has
  not yet confirmed them.

## 6. Software Stack & Clients — TypeScript client platform (ADR-SFT-008; ADR-SFT-005 superseded by DEC-L24)

| Layer | Choice |
|---|---|
| Backend | Django 5 LTS + DRF (`somafoodtracking/`, `apps/*`) — SomaCommon API, the single contract |
| Ledger baseline | Postgres hash-chained events (`apps/core` + `apps/traceability/domain/hashing.py`) — anchored per event via `apps/interop/adapters/ledger.py` (`baseline:` markers, ADR-SFT-001 track A) |
| Ledger option | External immutable ledger (ADR-SFT-001 track B) — **deferred**: a future self-owned clean-room network, never FoodTraze (DEC-L33) |
| Clients | **TypeScript — `soma-ts/` npm-workspaces monorepo** (`packages/api-client`, `packages/sync`, `packages/branding`, `apps/web` = React 18 + Vite PWA). PWA-first on :8080; iOS/Android/desktop exports later from the same base |
| Personalization | **Data, not code**: `portal.BrandingConfig` → `GET /api/v1/config/branding` → TS branding package (`packages/branding`) + web CSS variables |
| Offline capture | `soma-ts/packages/sync` — IndexedDB outbox of queued events with stable `Idempotency-Key` |
| Forms | Generated from the server CTE/KDE catalog (`GET /api/v1/config/event-types`) — one form engine, all 17 CTE types |

Build/verify (Node 22):

```bash
# backend (first run: generate secrets + start Postgres — see "Running locally" above)
uv sync && uv run python manage.py migrate && uv run pytest -q
# TypeScript client — npm workspaces (typecheck · lint · vitest · build; CI runs the same gates)
cd soma-ts && npm ci && npm run typecheck && npm run lint && npm run test && npm run build
```

## 7. SOMA AI — intelligence everywhere (ADR-SFT-006)

The platform is powered by the **real SOMA AI agent** (an Agent Zero agent with
tools, internet and memory) at `https://agente.soma.lat/api` — no stubs, no
simulated answers. Capabilities (`/api/v1/ai/*`):

| Capability | Endpoint | What it does |
|---|---|---|
| Assisted capture | `POST /api/v1/ai/assist-capture` | Operator free text → proposed CTE envelope |
| Product story | `POST /api/v1/ai/lot-story` | Consumer narrative grounded in real events (TrustQR) |
| Recall risk | `POST /api/v1/ai/recall-risk` | Blast radius + ranked next actions |
| Traceability Q&A | `POST /api/v1/ai/ask` | Multi-turn natural-language questions (context_id continuity) |

- If the agent is unreachable the API answers **503 problem+json** — never
  fabricated content.
- Every call is audited (`ai.AIInteraction`: actor, prompt digest, context id,
  latency, outcome).
- Live verification: `SOMA_AI_LIVE=1 uv run pytest -m live`.

## 8. Ground Rules (inherited)

- New dependencies require a change record (ISO-EC-04 equivalent, SFT-00 §7) —
  recorded in `pyproject.toml` / `soma-ts/package-lock.json` and the relevant ADR.
- Multi-tenant: **1 database = 1 tenant** (ISO-EC-09 TEN-01 pattern).
- All production credentials are per-tenant secrets (`identity.APICredential`, salted-hashed);
  never literals in code or docs (SEC-01 pattern). Runtime secrets live **only** in
  `somafoodtracking/secrets.json` — never in environment variables (SFT-09 §5.2). The demo
  credentials above are dev-only seeds.
- Implementation status: **phase P1 delivered** — ISO doc set, SomaCommon API,
  TrustQR portal, TypeScript PWA client (`soma-ts/`), Odoo bridge slice, SOMA AI layer, CI.

## 9. License

Apache License 2.0 — see [LICENSE](LICENSE) and [NOTICE](NOTICE).
Copyright 2026 [somatech.dev](https://somatech.dev).
