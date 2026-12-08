# 28 — Features to Implement · Implementation Register (source of truth)

**Date:** 2026-12-07 · **Project:** SomaFoodTracking (Django 5 + TypeScript PWA client + Odoo bridge) ·
**Goal:** the best open-source farm-to-fork platform connected to an ERP.

**How to read this:** Section 1 = decisions locked in. Section 2 = architecture/division of
capacity. Section 3 = **the complete feature register** (every feature, its ID, status, priority,
and where it lives). Section 4 = build order. Section 5 = blockers & needs-verification.

**Status legend:** ✅ done & tested · 🔨 to build (active) · ⏳ planned (later) · 🚧 in progress ·
🐛 bug to fix · 📋 spec-only · ⛔ blocked.

**Cross-refs:** requirements live in `docs/02_SRS.md` (FR-SFT-###) · design/plans in
`docs/plans/` · labour law in `docs/27_HR_LABOUR_COMPLIANCE_PACKS.md` · benchmark in
`docs/plans/2026-12-07-agri-software-benchmark.md` · agronomy algorithms in
`docs/plans/2026-12-07-openagri-algorithm-reference.md` · Odoo contract in
`docs/integration/ODOO_FINANCE_POS_CONTRACT.md`.

---

## 1. Decisions (locked)

| # | Decision | Detail |
|---|---|---|
| D1 | **Division of capacity** | **Odoo** = company + ALL finance + inventory + post-harvest + Ecuadorian law + SRI + payroll. **SomaFood** = crop/farm management flow, trace, farm/POS UX, multi-tenant SaaS. |
| D2 | **OpenAgri = descope the platform, cherry-pick the math** | We will **NOT** deploy OpenAgri's 7 microservices (over-engineering: own DBs, Keycloak/GateKeeper auth, OCSM layer; won't fit 8 GB budget). We **build the missing agronomy capabilities as thin native Django modules**, and adapt OpenAgri's **open algorithms** (Penman-Monteith ETo, GDD phenology, pest-risk rules) as reference — Apache-2.0, license-clean. Adopt **OCSM/GS1 as an export/interop standard**, not their stack. |
| D3 | **HR lives in SFT, Odoo optional** | Workforce (people, contracts, hours, tasks) managed in SomaFood. Odoo = payroll/IESS/liquidaciones/accounting **only when a farm enables it** (FR-SFT-130). Three engagement types: employee / occasional / hourly. |
| D4 | **Labour law = country compliance packs** | Config-driven rules (benefits, contribution %, contract caps, workday limits, tax hooks). **Ecuador first** (complete), any country switchable. Benefits are **data, not code**. |
| D5 | **Farm areas are TYPED** | 10 `AreaType`s (crop, greenhouse, barn, livestock_pasture, input_production, processing_plant, post_harvest, storage, water, infrastructure), each with its own map colour + icon, all on ONE map. |
| D6 | **RUC via live SRI lookup** | Farm RUC filled through Odoo `detect_taxpayer`/`get_client_data`; mod-10/11 validation, SRI status badge; anchor to `Organization.erp_ref`. Test farm = **CADENA PEÑA, RUC 1713488185001** (medicinal plants), set as default. |
| D7 | **Reality rule** | Real data/APIs only — no mocks/fakes/shims/TODOs. Master data before processes. TDD (test-first). English only. Apache-2.0. |
| D8 | **Brand** | `#FF4D00` brand · `#050505` ink · `#121212` dark cards · `#f5f5f5/#fafafa/#fff` light · Geist (display 900) / Inter (body) / JetBrains Mono (amounts). |
| D9 | **Commit identity** | Author `somaplanet <cannachaincosta@gmail.com>`. **No AI attribution** on commits/PRs. |
| D10 | **Integration boundary w/ Odoo (A2A)** | Locked contract (2026-12-06). SomaFood = master data + management flow + UX + trace. Odoo = finance + inventory + legal/SRI + payroll. Seams: `Facility→agro.plot` 1:N, `Organization.erp_ref→res.partner`, contract/hours→payroll, `pos.order`/`account.move`. |

---

## 2. Architecture & division of capacity

```
                        ┌─────────────────────────────────────────┐
                        │            SomaFood (Apache-2.0)         │
                        │  Django 5 · multi-tenant · PostgreSQL     │
  Farm / POS UX  ──────▶│  crop flow · areas map · trace · HR flow  │
  TS PWA client  ──────▶│  POS flow (FIFO) · GS1/CTE/KDE · QR       │
                        └───────────┬─────────────────┬────────────┘
                                    │ MCP bridge       │ REST (native agronomy)
                                    ▼                  ▼
                        ┌───────────────────┐   ┌──────────────────────┐
                        │  Odoo (ERP)       │   │ Native agronomy apps │
                        │  finance·inventory│   │ weather·pest·irrig.  │
                        │  SRI·payroll·RUC  │   │ rotation·reporting   │
                        └───────────────────┘   └──────────────────────┘
```

- **SomaFood owns:** Organization (farm), Facility (parcel), Sector, AreaType, Personnel,
  Resource, Sensor, Crop, Lot, trace events, POS flow, GS1/QR, farm settings, HR flow.
- **Odoo owns:** `res.partner` (RUC/legal), `product.product`, inventory lots, `account.move`
  (SRI e-invoices), payroll/IESS/liquidaciones, `l10n_ec.agro.plot` (legal predio).
- **Native agronomy apps** (new, in SomaFood): weather, pest-risk, irrigation, rotation, reporting.

---

## 3. Complete feature register

### WS0 — POS domain engine (`apps/pos`) — ✅ DONE
| ID | Feature | Status | Notes |
|---|---|---|---|
| POS-1 | FIFO lot allocation engine (`fifo.py`) | ✅ | availability = `Lot.quantity` − Σ allocations; `created_at` asc; `status=active`; atomic refusal `InsufficientStockError` |
| POS-2 | Sales engine (`sales.py`) + models (PosSale/Line/LotAllocation) | ✅ | migration 0001–0003 |
| POS-3 | Payments engine (`payments.py`, PosPayment) | ✅ | 15 POS tests green |

### WS1 — Core farm-record CRUD + map (P0/P1) — ✅ P0+P1 DONE (2026-12-07)
| ID | Feature | FR | Status | Where |
|---|---|---|---|---|
| FIX-1 | **Fix map shape-save (CSRF)** | — | ✅ | `csrftoken()` DOM-first (`<meta name=csrf-token>` / hidden input), cookie stays HttpOnly. Regression: `test_farm_crud.py` with `enforce_csrf_checks` |
| FIX-2 | **Fix `membership_for()` None crash** | — | ✅ | None-safe `_can_manage(user, org)` guard at all 4 call sites; `test_farm_crud.py` |
| CRUD-1 | **Update + soft-delete Sector** | FR-SFT-111 | ✅ | `sector_update`/`sector_delete` + edit/delete panels in `land.html` |
| CRUD-2 | **Update + soft-delete Facility/parcel** | FR-SFT-111 | ✅ | `parcel_update`/`parcel_delete`; keeps `area_type`, sector link |
| CRUD-3 | **Update + soft-delete Personnel** | FR-SFT-111 | ✅ | `person_update`/`person_delete` + `people.html` panels |
| CRUD-4 | **Update + soft-delete Resource** | FR-SFT-111 | ✅ | `resource_update`/`resource_delete` + `resources.html` panels |
| CRUD-5 | **Update + soft-delete Sensor** | FR-SFT-111 | ✅ | `sensor_update`/`sensor_delete` + `SensorEditForm` (name/facility/status; device id & metric immutable); readings kept |
| CRUD-6 | **Soft-delete = `is_active=False` + reason + audit** | FR-SFT-65/66 | ✅ | `_soft_delete()` helper: reason recorded in `AuditLog` payload; lists scoped `is_active=True`; `test_farm_crud.py` |
| MAP-1 | **AreaType catalog (10 types)** | FR-SFT-112 | ✅ | `apps/directory/area_types.py` — 10 types, distinct map colour + icon; single source of truth for choices/map/legend/forms |
| MAP-2 | **Facility.area_type field** | FR-SFT-112 | ✅ | `apps/directory/models.py` + migration 0004; default `crop`; forms expose the picker |
| MAP-3 | **Typed, colour-coded areas on ONE map** | FR-SFT-113 | ✅ | land map colours every shape by type; legend + show/hide filter per type; typed dot markers + popups |
| MAP-4 | **Area geometry save (working)** | FR-SFT-113 | ✅ | draw (Leaflet.draw) + vertex edit + whole-shape translate (drag body) + geodesic hectares from the real geometry; `test_area_types.py` |

### WS2 — Farm management + RUC + multi-farm (P2) — ✅ 2026-12-08
| ID | Feature | FR | Status | Notes |
|---|---|---|---|---|
| FARM-1 | Farm (Organization) screen | FR-SFT-114 | ✅ | `farms_registry` + `FarmForm` + `farms.html` (create/edit/soft-delete, role-gated, audited) |
| FARM-2 | **RUC via live SRI lookup** | FR-SFT-115 | ✅ | `apps/directory/sri.py`: mod-10/11 validation + live Odoo `l10n_ec.sri.ruc.service` consult; SRI status badge; honest 422/502 failures |
| FARM-3 | Unlimited multi-farm / multi-tenant | FR-SFT-116 | ✅ | per-user farm scoping + `Tenant.default_organization` console default (`?org=` override) |
| FARM-4 | CADENA PEÑA default test farm | FR-SFT-115 | ✅ | `seed_cadena_pena` (RUC 1713488185001, live SRI verified) + `purge_demo_data` removes all synthetic records |

### WS3 — Security + roles + farm settings (P3) — 🔨
| ID | Feature | FR | Status | Notes |
|---|---|---|---|---|
| SEC-1 | Role-perfect RBAC (owner/manager/worker) | FR-SFT-117 | 🔨 | `FarmMembership.can_manage`; gate every mutation |
| SEC-2 | Multi-tenant isolation | FR-SFT-118 | ✅/🔨 | verify every query is org-scoped |
| SEC-3 | **Farm Settings / admin panel** | FR-SFT-131 | 🔨 | per-farm toggles: People/HR, Contracts, Payroll & accounting, each **SFT-native vs Odoo-sourced**, + jurisdiction |
| SEC-4 | Settings tenant-scoped + audited | FR-SFT-132 | 🔨 | who/what/when/reason; drives module visibility |
| SEC-5 | MFA / OIDC | G-SEC-05 | ⛔ | needs external IdP |

### WS4 — HR + labour compliance (FR-SFT-127…130) — 🔨
| ID | Feature | FR | Status | Notes |
|---|---|---|---|---|
| HR-1 | Workforce managed in SFT (3 engagement types) | FR-SFT-127 | 🔨 | employee · occasional/contingent · hourly/day |
| HR-2 | **Country compliance packs** | FR-SFT-128 | 📋→🔨 | Ecuador pack sourced in `docs/27`; schema ready; engine reads pack data |
| HR-3 | Contract lifecycle + hours/piece-rates | FR-SFT-129 | 🔨 | create/assign, renewals/expiry, hours & destajo per person/task, soft-delete+audit |
| HR-4 | Optional Odoo tie-in (payroll) | FR-SFT-130 | 🔨 | ON → post contract/hours to Odoo payroll/IESS/liquidaciones; OFF → SFT standalone, no accounting |
| HR-5 | Rol de pagos / payslip lines | FR-SFT-128 | ⏳ | per §3 of doc 27 (identity/earnings/benefits/deductions/totals) |

### WS5 — Native agronomy modules (NEW — cherry-pick OpenAgri math) — ⏳🔨
| ID | Feature | FR | Status | Notes |
|---|---|---|---|---|
| AGRO-1 | **Weather module** | FR-SFT-133 | ⏳ | GDD (base temp + formula), chilling hours, THI heat-stress, forecast, spray-window/UAV-flight; ingest OpenWeather/agromonitoring; per-farm |
| AGRO-2 | **Pest & disease risk engine** | FR-SFT-134 | ⏳ | rules/thresholds over weather + scouting + GDD phenology → 0–100 daily risk + forecast; Django rules engine |
| AGRO-3 | **Irrigation analytics** | FR-SFT-135 | ⏳ | FAO Penman-Monteith ETo + soil-moisture balance (field capacity, wilting point, irrigation-event detection) |
| AGRO-4 | **Crop-rotation & season planning board** | FR-SFT-136 | ⏳ | planning view over crops/sectors/seasons |
| AGRO-5 | **Reporting suite** | FR-SFT-137 | ⏳ | GlobalGAP, organic, PDO, CAP/SAIO, field notebook — "collect once, use many" |
| AGRO-6 | **Agronomy interop export (OCSM/GS1/JSON-LD)** | FR-SFT-138 | ⏳ | map FarmParcel/Activity/Observation ↔ our models for export compatibility |
| AGRO-7 | Scouting & observations (structured) | FR-SFT-139 | ⏳ | feeds pest-risk engine |

### WS6 — POS channel binding + Odoo seam (P4) — ⏳
| ID | Feature | FR | Status | Notes |
|---|---|---|---|---|
| POSCH-1 | POS drives Odoo POS (ADR-SFT-007) | FR-SFT-52 (superseded) | ⏳ | `pos.order`/`account.move` seam |
| POSCH-2 | CADENA PEÑA default-farm POS data | — | ⏳ | seed real POS channel config |
| POSCH-3 | Payment-code table fix (Odoo side) | R-SFT-POS-06 | ⛔ | with MiMoCode (wrong `<formaPago>` risk) |

### WS7 — Odoo integration seams — 🚧
| ID | Seam | Status | Notes |
|---|---|---|---|
| ODOO-1 | `Organization.erp_ref` → `res.partner` (RUC/legal) | 🚧 | via `detect_taxpayer`/`get_client_data`/`create_partner` |
| ODOO-2 | `Facility` → `l10n_ec.agro.plot` 1:N | 🚧 | Facility.plot_ref → agro.plot id (data-driven) |
| ODOO-3 | Contract/hours → Odoo payroll | ⏳ | only when farm enables accounting |
| ODOO-4 | `ProductProfile.erp_ref` → `product.product` | ✅ | SomaPDB anchor |
| ODOO-5 | Harvest/production → Odoo inventory (`register_production_lot`) | ✅ | MCP live |
| ODOO-6 | Inputs/purchases (incl. JADAM) → Odoo finance + SRI | ✅ | division of capacity |
| ODOO-7 | Lab results → `record_lab_analysis` | ✅ | Voyant telemetry stays separate (NOT agro.analysis) |

### WS8 — Crop process packs (banana · coffee · cacao · any crop) — ✅ 2026-12-08
| ID | Feature | FR | Status | Notes |
|---|---|---|---|---|
| PACK-1 | Process-pack catalogue, any crop | FR-SFT-140 | ✅ | `apps/agri/crop_packs.py` — 16 banana / 21 coffee / 17 cacao research-sourced stages + `generic_pack()` builder; `docs/29` is source of truth |
| PACK-2 | Instantiate pack on a crop season | FR-SFT-141 | ✅ | `CropStageSchedule` + one `CropStageRecord` per stage, idempotent per (crop, pack, version) |
| PACK-3 | Stage records with control parameters | FR-SFT-142 | ✅ | observed values stored as measured (cacao fermentation turning/temperature etc.), never fabricated |
| PACK-4 | Stage work writes real CTE events | FR-SFT-143 | ✅ | every record links to `traceability.record_event` (hash chain) — no simulated progress |
| PACK-5 | Roles per stage | FR-SFT-144 | ✅ | pack `roles` + farm-membership gate (`StagePermissionError`) |
| PACK-6 | Seed packs as master data | FR-SFT-145 | ✅ | `manage.py seed_crop_packs` — verifies catalogue, additive schedule instantiation |
| PACK-7 | Post-harvest process records | FR-SFT-146 | ✅ | fermentation/drying/ripening parameter capture in stage observations |
| PACK-8 | Pack versioning | FR-SFT-147 | ✅ | stage keys stable (never renamed); new pack versions supersede |

---

## 4. Build order (roadmap)

1. **P0 — fix current code (✅ DONE 2026-12-07):** FIX-1 (CSRF map save) · FIX-2 (membership crash) ·
   CRUD-1…6 (full Update/soft-delete for all farm records). *19 `test_farm_crud.py` tests; full suite green;
   repo-wide `ruff` + `black -l 100` + `pyright` all clean (pyright 841 → 0 errors).*
2. **P1 — typed colour-coded area map (✅ DONE 2026-12-07):** MAP-1…4 (AreaType catalog — 10 types with
   map colours + icons, `Facility.area_type`, one-map colour-coding with legend + type filter, working
   draw/edit/translate geometry save with geodesic hectares). *15 `test_area_types.py` tests; suite
   337 passed / 1 skipped; ruff + black + pyright clean.*
3. **P2 — farm screen + RUC (✅ DONE 2026-12-08):** FARM-1…4 (farm mgmt screen, live SRI RUC lookup via
   Odoo XML-RPC, multi-farm scoping + default console farm, CADENA PEÑA real-farm seed + demo purge).
   *27 `test_farm_management.py` tests; gates clean.*
4. **P2b — crop process packs (✅ DONE 2026-12-08):** FR-SFT-140…147 (banana/coffee/cacao + any-crop
   packs, schedules, real-CTE stage records, roles, seed, versioning). *ISO doc `docs/29`;
   research `docs/plans/2026-12-07-crop-processes-benchmark-research.md` (71 sources);
   `tests/test_crop_packs.py`; P6 pre-work.*
5. **P3 — security + settings:** SEC-1…4 (RBAC hardening, tenant isolation, Farm Settings panel + audit).
6. **P4 — POS channel + Odoo seam:** POSCH-1…3, ODOO-2/3.
7. **P5 — HR:** HR-1…5 (3 engagement types, Ecuador compliance-pack engine, contracts, Odoo payroll tie-in).
8. **P6 — native agronomy:** AGRO-1…7 (weather → pest-risk → irrigation → rotation → reporting →
   OCSM/GS1 export; algorithm reference in `docs/plans/2026-12-07-openagri-algorithm-reference.md`).

---

## 5. Blockers & needs-verification

**Blockers (external):**
- ⛔ Odoo `pos.config` payment-code table (R-SFT-POS-06) — with MiMoCode, unresolved (wrong `<formaPago>` risk).
- ⛔ G-SEC-05 (MFA/OIDC) — needs external IdP.
- ⛔ FoodTraze `traze` chaincode Docker build (`docker.proxy.sock: broken pipe`); `FabricLedgerAdapter.anchor()` stub refuses to fake (R-SFT-013).

**Needs-verification before hard-coding (labour):** see `docs/27_HR_LABOUR_COMPLIANCE_PACKS.md` §5
(13 items — 2026 AM numbers, plazo-fijo re-incorporation, IECE/SECAP %, jornada-parcial floor,
finiquito deadline, décimo-cuarto proration, Seguro Campesino, maternity/paternity, SRI retention
table, 1-SBU minimum base, CT Art. 20 vs SUT duty, discount caps, décimos-IESS pending bill).

**A2A coordination:** peer = MiMoCode (Odoo personalization) in `odoo_saas_ecuador/docs/plans/a2a/`.
Boundary posted & logged (D10). Open Odoo-side asks: payment-code fix (R-SFT-POS-06), receipt/RIDE fields.

---

## 6. Testing & quality gates (apply to every feature)
- **TDD:** write failing test first, then implement (test-driven-development skill).
- **Full suite must be green** before commit: `export PATH="$HOME/.local/bin:$PATH" && SOMA_DB_HOST=127.0.0.1 SOMA_DB_PORT=5433 uv run --no-sync pytest -q -p no:env` (exit 0 = green). Baseline: 303 passed / 1 skipped.
- **Label auditor** (`tests/test_labels.py`) must stay green (`PAGES` land count = 12).
- **No mocks/fakes/shims/TODOs** in shipped code (reality rule D7).
- **Commit:** author `somaplanet`, no AI attribution; log to `docs/plans/a2a/LEDGER.md`; push to `main`.
