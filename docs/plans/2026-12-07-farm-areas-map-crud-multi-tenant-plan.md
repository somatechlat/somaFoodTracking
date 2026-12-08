# Plan — Farm Areas, Map, CRUD & Multi-Tenant Farm Management

**Status:** design draft for validation · **Date:** 2026-12-07 · **Owner:** SomaFood (SFT)

This plan consolidates **every** requirement asked in this thread (POS, CRUD, map,
multi-tenant, RUC, security) into one buildable design. Nothing below is invented —
all RUC/SRI data comes from Odoo's SRI system (SFT-24 §A6), all areas are drawn from
real stored geometry (docs/22), no mocks.

---

## 0. Domain model — what an "area" is (answers "parcel and sector are what?")

A farm is not just crop land. A farm contains **typed AREAS**. Examples given:
**barn**, **input-creation area**, **crop area**. All must render **on the map, each in
a distinct color / modern UI**.

New concept: **`AreaType`** (a typed area of a farm). `Sector` stays as a *grouping*,
`Facility` becomes a **typed area** (renamed conceptually to "area/parcel"). One area has
exactly one type; every area is drawn on the map with its type's color + icon.

### Proposed `AreaType` catalog (enum) — CONFIRMED (10 types)
| Code | Meaning | Map color (brand-consistent) |
|------|---------|------------------------------|
| `crop` | Open-field cultivation plots | green `#2E7D32` |
| `greenhouse` | Protected / controlled cultivation | teal `#00897B` |
| `barn` | Livestock / animal structures | amber `#FF8F00` |
| `livestock_pasture` | Grazing / pasture land | lime `#9E9D24` |
| `input_production` | JADAM / compost / bio-input making | purple `#7B1FA2` |
| `processing_plant` | Dedicated processing building | deep purple `#5E35B1` |
| `post_harvest` | Wash / dry / grade / pack | orange `#FF4D00` (brand) |
| `storage` | Warehouse / cold storage | blue `#1565C0` |
| `water` | Reservoir / irrigation / water infra | cyan `#00ACC1` |
| `infrastructure` | Roads, buildings, utilities, other | grey `#607D8B` |

Map = **color by `AreaType`**, with a modern legend, hover/lock cards, and the existing
whole-farm boundary + real OSM tiles + Nominatim search (kept).

---

## 1. Consolidated requirements (EVERYTHING asked — do not lose any)

### A. Correctness / bugs to fix first ("make them perfect, no errors")
- **A1. Map shape-save is broken.** Root cause found: `CSRF_COOKIE_HTTPONLY=True` but the
  map JS reads `csrftoken` from `document.cookie` (which JS cannot read when HttpOnly) →
  empty `X-CSRFToken` → **403**. Fix: read the token from the `{% csrf_token %}` hidden
  input / a `<meta>` tag (keeps HttpOnly secure), with cookie as fallback. Verify
  `geo_save`, `geo_clear`, `sensor_clear_pos` all work.
- **A2. CRUD is only Create+Read.** Add **Update + Delete** (soft-delete + reason + audit)
  for: **Sector, Facility/area, Personnel (people), Resource, Sensor**. Currently missing
  entirely.
- **A3. All CRUD + all map functions** must pass tests with **zero errors**.

### B. Farm management screen ("a screen to create farms…")
- **B1. Create/Edit/Delete a Farm (`Organization`)** — name, kind, description.
- **B2. Assign a RUC to a farm** using the **real SRI lookup** (Odoo
  `detect_taxpayer`/`get_client_data`): auto-fill legal name / taxpayer type by RUC or
  cédula, live mod-10/mod-11 validation, SRI status badge. The farm's `erp_ref` anchors to
  the Odoo partner/company. Reference/test farm: **RUC 1713488185001 = CADENA PEÑA**
  (medicinal plants).
- **B3. Everything belonging to the farm** managed on/through the farm: areas (sectors +
  typed parcels), crops, people, resources, sensors, inputs, POS config.

### C. Multi-tenant / multi-user / security ("all must be multi-tenant…")
- **C1. Unlimited farms** (`Organization`) per tenant; unlimited tenants. No hard caps.
- **C2. Multi-tenant isolation** — every row already carries `tenant` (+ `organization`);
  enforce tenant scoping on every query (already the pattern). A user only ever sees farms
  they are a member of.
- **C3. Multi-user, profile-driven, role-based access** — `FarmMembership.role`
  (`owner` / `manager` / `worker` / + `viewer`) + `can_manage`. Every action (create/edit/
  delete area, edit farm, assign RUC, POS ops) is gated by role. Security perfect: no
  privilege escalation, tenant pinning, CSRF, audit log on every mutation.

### D. Map / UX ("all must be graphic in the map… modern and perfect")
- **D1.** Every area drawn as its polygon/point on the map, **color-coded by `AreaType`**.
- **D2.** Modern legend + type filter + hover/lock cards + area in hectares computed from
  the real drawn geometry (never invented).
- **D3.** Draw/edit/delete shapes with the Leaflet toolbar; **saving works** (A1). Whole
  farm boundary + per-area boundaries + sensor pins all on one map.

### E. POS tie-in (from the POS spec)
- **E1.** A farm's saleable items are **channel-tagged** (`pos` / `wholesale` / `internal`)
  → drives Odoo `available_in_pos`. POS belongs to / operates on a chosen farm.

### F. Data operation ("tie all tenants to that farm for now")
- **F1.** Make **CADENA PEÑA (RUC 1713488185001)** the **default test farm**: create/normalize
  it and set it as the default `Organization` for existing tenants/memberships so the
  console opens on it. NON-destructive; existing farms kept (unlimited multi-farm).

---

## 2. Data model changes (Django)

- `AreaType` choices added to `Facility` (`area_type` field) — default `crop`.
- `Organization`: add `ruc`/`taxpayer_type`/`legal_name` (populated from SRI via Odoo;
  `erp_ref` remains the Odoo anchor). Add `is_default` or per-tenant default-farm pointer.
- Keep `Tenant`, `Sector`, `Facility`, `FarmMembership`, `SomaUser` and their constraints
  (unique codes, tenant pinning).
- Soft-delete: `deleted_at` + `deleted_reason` + `deleted_by` on mutable farm records
  (Sector, Facility, Personnel, Resource, Sensor), plus `AuditLog` entries.

## 3. Screens / views (Django templates, brand tokens `#FF4D00`/`#050505`, Geist/Inter/JetBrains Mono)

1. **Farms** (`/farm/farms`) — list + create/edit/delete farm; assign RUC (SRI lookup card);
   set default farm; link POS config.
2. **Land & Map** (`/farm/land`) — color-coded typed areas; add/edit/delete area with type
   picker; draw/save boundary (fixed); legend + filter; whole-farm boundary.
3. **People / Resources / Sensors / Inputs** — full CRUD (create/edit/archive).
4. **POS** — operates on the selected farm; channel-tagged products (POS spec).

## 4. Security (all perfect)
- Role gate helper reused across every mutation (`require_manage` / `require_owner`).
- Tenant pinning: never trust a posted `org_id`/`tenant` — always resolve via the session
  user's memberships.
- CSRF: token via DOM for `fetch` (A1); `SameSite=Lax`, HttpOnly cookies kept.
- Audit log on every create/update/delete (who/what/when/reason).
- Idempotency + submission-id on double-submit (already present on crop/activity forms).

## 5. Testing (TDD, real data only)
- Unit tests per model constraint + service.
- View tests: role gating (worker cannot manage), tenant isolation (user of farm A cannot
  touch farm B), CRUD create/update/delete round-trips, SRI RUC auto-fill (against a real
  Odoo client, no mocks).
- Map action tests: `geo_save`/`geo_clear`/`sensor_clear_pos` incl. an **enforce_csrf_checks**
  regression test that reproduces A1.
- Map UX: label audit already enforces labeled controls (kept green).

## 6. Build order (phased)
1. **P0 — Fix A1 (map save CSRF) + A2 (CRUD update/delete).** Make existing screens work.
2. **P1 — AreaType + color-coded map (D).**
3. **P2 — Farm management screen + RUC/SRI (B).**
4. **P3 — Security hardening + audit + role polish (C).**
5. **P4 — POS channel binding (E) + default test-farm data op (F).**
6. Commit + push per phase (author `somaplanet`, no AI attribution); log to A2A ledger.

---

## Decisions (RESOLVED 2026-12-07)
1. **AreaType list** — CONFIRMED: 10 types (all 8 proposed + `livestock_pasture` + `processing_plant`).
2. **"Tie all tenants to that farm"** — CONFIRMED: keep existing farms, make CADENA PEÑA (RUC
   1713488185001) the **default** test farm (safe, non-destructive).
3. **RUC source** — CONFIRMED: all farm RUC data pulled **live from Odoo's SRI lookup** (never
   invented); CADENA PEÑA 1713488185001 is the first real farm to load.
4. **Features registered into the ISO SRS** — DONE: `docs/02_SRS.md` §5.9 C8.5–C8.8 =
   **FR-SFT-111..126**, benchmarked against the leading global agriculture platforms and
   differentiated (farm→trace→POS→SRI in one, typed color-coded areas, live SRI/RUC, input-production,
   role-perfect multi-tenant security).

## Next
- Build order above (P0→P4). Each phase: test-first (TDD), commit + push (author `somaplanet`, no AI
  attribution), log to `docs/plans/a2a/LEDGER.md`.
