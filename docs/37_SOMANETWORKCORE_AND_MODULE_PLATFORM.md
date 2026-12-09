# SPDX-License-Identifier: Apache-2.0
# 37 — SomaNetworkCore & Module Platform: Kernel/Module Architecture, Access Matrix & Console Norms

**Document ID:** SFT-37 · **Version:** 1.0 · **Date:** 2026-12-08
**Author:** SomaFoodTracking project team · **Owner:** Platform Owner
**Status:** **Approved — owner-ruled** (owner decisions DEC-L29…DEC-L31, 2026-12-08; registered in
`docs/34` §3) · **Review cycle:** on any owner ruling that supersedes a section (append-only)
**Normative:** ISO/IEC 27001:2022 **A.5.15** (access control) · **A.5.18** (access rights) ·
**A.5.3** (segregation of duties) · ISO 9001:2015 §7.5 (controlled documents) ·
ISO/IEC/IEEE 29148:2018 (requirements precision) · `docs/31` §8 (SomaNetworkCore kernel design) ·
`docs/34` (owner decision register)
**Related:** SFT-31 §8 · SFT-32 · SFT-34 · SFT-36 · `docs/adr/ADR-SFT-009-network-core-module-platform.md`

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 1.0 | 2026-12-08 | SomaFoodTracking project team | Initial issue — the NORMATIVE platform model: kernel/module naming architecture (**SomaNetworkCore** kernel + named module products, DEC-L29); two-console login routing (SYS ADMIN → SomaNetworkCore, tenant users → module consoles); module catalog + `Tenant × Module` assignment rows + **modules-first wizard order** (DEC-L30); global **Roles & Profiles** catalog (SYS ADMIN-managed, permission vocabulary in code) + SpiceDB mapping (SFT-31 §8.3) (DEC-L31); the normative **role × menu × action access matrix** (§6) incl. **area registration = tenant admin only** and **New Farm = guided wizard**; UI derivation rule (hidden, never shown-disabled) + server enforcement rule (view + command layer); acceptance criteria (§9); honest gaps (§10) |

---

**Scope.** This controlled document is the single normative definition of **how the platform is
partitioned into a kernel and modules, who may see and press what, and how a company is
configured** (modules → per-module configuration → users). Where code comments, screens or
conversation contradict this document, **this document wins**; implementation files transcribe
this document as data (§7.1) and must not invent variants.

**Status legend:** ✅ done & tested · 🔨 building (active) · ⏳ planned (later) ·
📋 specification only · ⛔ blocked (external party). **Honesty rule:** anything not deployed or
tested is ⏳ — no aspirational ✅ (ADR-SFT-006).

---

## 1. Purpose & scope of the model

The platform is **one kernel plus many vertical products** (SFT-31 §8). Three operational
problems made the partition normative (owner rulings 2026-12-08):

1. **Separation of duties** (ISO 27001 A.5.3): the platform operator (SYS ADMIN) provisions
   companies and modules; the **tenant admin** operates the company's farms, areas and people.
   The SYS ADMIN **never registers areas, farms or crops** — a platform admin pressing tenant
   buttons is a segregation-of-duties failure and produced real incidents (the `/farm/farms`
   `IntegrityError` of 2026-12-08: a UI button offered an action its user was never entitled to).
2. **Product clarity:** SomaFoodTracking is a **module** on the platform, not the platform. A
   tenant may use several modules (SomaFoodTracking, SomaLogistics, SomaPOS, …); a user sees
   only the modules its tenant uses.
3. **Configuration order:** what a company *uses* (modules) must be decided **before** how each
   module is configured (crops, cannabis segments, licenses, THC, features) and who the users
   are. The provisioning wizard follows exactly that order (§8.1).

## 2. Naming architecture — kernel and modules (DEC-L29)

| Layer | Name | Who signs in | What it contains | Console |
|---|---|---|---|---|
| **Kernel / platform** | **SomaNetworkCore** | **SYS ADMIN only** (platform staff) | Companies (create/edit via provisioning wizard), **module assignment**, **Roles & Profiles admin**, platform overview & audit | `networkcore/base_core.html` shell, `/core/…` URLs |
| **Modules (vertical products)** | **SomaFoodTracking**, **SomaLogistics**, **SomaPOS**, **SomaMarket**, … (SFT-31 §8.1) | Tenant users, scoped by profile | The module's screens, workflows, per-module configuration and features | module shell (`farm/base_app.html` for SomaFoodTracking), tenant-scoped URLs |

**Normative rules (DEC-L29):**

1. **SYS ADMIN signs in to SomaNetworkCore — never to a module console.** The brand "SomaFarm"
   is retired as a console name; SomaFoodTracking is the agriculture **module** name.
2. **Zero vertical logic in the kernel** (SFT-31 §8 rule 2). The kernel owns identity,
   tenancy, module assignment, roles/profiles, provisioning and audit — nothing about crops,
   parcels or harvests.
3. **Tenant users never see kernel screens.** Module assignment, company creation and the
   profiles catalog are SYS ADMIN operations.
4. **One login page, routed by principal** (§3) — one credential store, one session.

## 3. Two consoles & login routing (DEC-L29)

One login endpoint (`/farm/login` today — module-scoped name, kernel-neutral behaviour). After
authentication the principal is routed **by role**, never by guesswork:

| Principal | Lands on | Shell |
|---|---|---|
| `sys_admin` (platform staff) | `/core/` — SomaNetworkCore overview | `networkcore/base_core.html` |
| any tenant principal | the tenant's module console (SomaFoodTracking: `/farm/`) | `farm/base_app.html` |

- A `sys_admin` navigating to a module console URL is **redirected to `/core/`** (no half-open
  module screens; the kernel is his whole job).
- A tenant principal navigating to `/core/…` receives **403/404** (never the kernel UI).
- The company provisioning wizard lives at **`/core/wizard`** (kernel operation); the legacy
  `/farm/sysadmin/wizard` path is a permanent redirect to it (history preserved, no dead URL).

## 4. Module catalog & tenant assignment (DEC-L30)

### 4.1 Module catalog — code is the single source of truth

Every module ships a **manifest** in code (`apps/core/modules.py`): key, product name, the
module's **features** (toggles that live *inside* the module) and its configuration surface.
Developers change the catalog; operators never edit it (ISO 9001 §7.5 change control).

| Module key | Product | Features inside the module | Per-module configuration |
|---|---|---|---|
| `food_tracking` | SomaFoodTracking | `labs`, `cannabis` | crops/crop packs, cannabis segments + AM 003-2025 licenses, THC thresholds |
| `logistics` | SomaLogistics | (module-level only, 📋) | fleet, cold chain, guía 06, routes |
| `pos` | SomaPOS | (module-level only, 📋) | lanes, farm-gate catalogue |
| `market` | SomaMarket | (module-level only, 📋) | listing/payout settings |

**Mapping of the legacy flat toggle list** (docs/32 §1.3) onto the model: `logistics`, `pos`,
`market` become **modules**; `labs`, `cannabis` remain **features inside `food_tracking`**.
Existing `TenantFeature` toggle rows remain the per-feature store; a module row and its feature
toggles are written together by provisioning/assignment (§4.2) so the two stores cannot drift.

### 4.2 `Tenant × Module` assignment — the subscription row

The answer to *"what does this company use?"* is exactly one table: **`TenantModule`** —
`(tenant, module_key)` unique, with `status` (active/suspended), `config` (JSON — the module's
configuration surface), `assigned_by`, `assigned_at`. Rules:

1. **Fail-closed:** no row (or `suspended`) ⇒ the module is absent from every screen and every
   command of that tenant — **hidden, never shown-disabled** (docs/32 §1.3 semantics).
2. Assignment/unsuspension/suspension is an **audited settings change** — it never
   re-provisions and never deletes data or history.
3. A user's rights are always evaluated **within the modules its tenant has** (§5).

### 4.3 Wizard order — modules first, then per-module configuration (DEC-L30)

The company wizard's step order is normative:

| Step | Content | Produces |
|---|---|---|
| 1 | Company data — RUC + **live SRI lookup** (never fabricated) | tenant identity |
| 2 | Industry / verticals | tenant context |
| 3 | **Modules** — assign the systems this tenant will use | `TenantModule` rows |
| 4 | **Per-module configuration** — one panel per selected module (SomaFoodTracking: crops, cannabis segments, Lic. 1–7, THC; future modules: their own schema) | module config |
| 5 | Users + **profile assignment** (from the global catalog, §5) | users + role rows |
| 6 | Save → provisioning engine (one transaction, idempotent, audited) | everything at once |

## 5. Roles & Profiles — global catalog, SYS ADMIN-managed (DEC-L31)

### 5.1 Profile catalog

A **profile** is a named bundle of permissions from a **fixed permission vocabulary** (the
action keys of §6). Two layers of definition:

1. **System profiles** — defined in code (`apps/core/access.py`), seeded, not deletable:
   `sys_admin`, `tenant_admin`, `farm_owner`, `farm_manager`, `farm_worker`, `farm_viewer`.
2. **Custom profiles** — created and edited by **SYS ADMIN** in SomaNetworkCore → Roles &
   Profiles (DB rows: name, description, permission keys, scope: global or one module). A
   custom profile may only grant permission keys **from the vocabulary** — never invent new
   ones (fail-closed on unknown keys).

**Assignment** is `user × tenant × profile` (DB rows, audited), layered with farm membership
(`FarmMembership.role` = the farm-scoped system profiles). Effective permissions = union of the
user's assignments within the tenant namespace + the farm-membership profile for the farm in
question. A principal may hold several profiles across scopes (SFT-31 §8.3 RBAC mapping).

### 5.2 Enforcement & SpiceDB mapping

- **Enforcement point today (code, tested):** every mutating view and domain command resolves
  the acting principal's effective permissions via `apps/core/access.py` and **denies by
  default** (fail-closed). The UI derivation (§7) is a display convenience only — the server
  never trusts the client.
- **SpiceDB** (SFT-31 §8.3) is the designed relationship layer (`tenant/RUC · vertical · role ·
  module · resource`, `check_permission` at the API + AI-tool boundary, ZedToken
  read-your-writes). The relationship semantics above are the **normative mapping** of this
  model onto it. Deployment of a SpiceDB enforcement point is tracked as an open item
  (§10, `docs/34` §7) — until then, code enforcement is the enforced reality and no claim of
  SpiceDB enforcement is made (honesty rule).
- **AI tool boundary:** the assistant never exceeds the acting human's permissions (SFT-31
  §8.5).

## 6. Access matrix — role × action (normative DATA)

The matrix below is **normative**. `apps/core/access.py` transcribes it as data; menus (§7)
derive from it; servers enforce it. Legend: ✅ allowed · — denied (default deny).

| Action key | sys_admin | tenant_admin | farm_owner | farm_manager | farm_worker | farm_viewer |
|---|---|---|---|---|---|---|
| `platform.overview.view` | ✅ | — | — | — | — | — |
| `platform.company.create` | ✅ | — | — | — | — | — |
| `platform.company.edit` | ✅ | — | — | — | — | — |
| `platform.modules.assign` | ✅ | — | — | — | — | — |
| `platform.roles.manage` | ✅ | — | — | — | — | — |
| `platform.provisioning.audit` | ✅ | — | — | — | — | — |
| `tenant.users.manage` | — | ✅ | — | — | — | — |
| `tenant.farm.create` | — | ✅ | — | — | — | — |
| `tenant.farm.edit` | — | ✅ | ✅ | — | — | — |
| `tenant.area.register` | — | ✅ | — | — | — | — |
| `tenant.area.edit` | — | ✅ | — | — | — | — |
| `tenant.people.manage` | — | ✅ | ✅ | — | — | — |
| `farm.members.manage` | — | ✅ | ✅ | — | — | — |
| `farm.crop.manage` | — | ✅ | ✅ | ✅ | — | — |
| `farm.activity.log` | — | ✅ | ✅ | ✅ | ✅ | — |
| `farm.inputs.manage` | — | ✅ | ✅ | ✅ | — | — |
| `farm.resources.manage` | — | ✅ | ✅ | ✅ | — | — |
| `farm.sensors.manage` | — | ✅ | ✅ | ✅ | — | — |
| `farm.records.read` | — | ✅ | ✅ | ✅ | ✅ | ✅ |

**Derived rulings (owner 2026-12-08), stated explicitly:**

- **R-1 — Area registration is tenant-admin-only.** `tenant.area.register` / `tenant.area.edit`
  (sectors, areas/parcels) are **not** farm-owner rights. Platform staff also excluded.
- **R-2 — Farm creation is a tenant-admin wizard** (§8.2). Not a registry button; not SYS ADMIN.
- **R-3 — SYS ADMIN performs no tenant-record writes.** No farms, no areas, no crops, no people.
  His matrix row is `platform.*` only (segregation of duties).
- **R-4 — Default deny.** Any action key or principal not in the matrix is denied.

## 7. Menu & button derivation + server enforcement

### 7.1 One source of truth

| What | Defined in | Rendered/enforced in |
|---|---|---|
| Permission vocabulary + matrix + system profiles | `apps/core/access.py` (DATA — transcription of §6) | views + commands (`access.can`) |
| Module catalog | `apps/core/modules.py` (DATA — transcription of §4.1) | wizard, module assignment screen, feature toggles |
| Console menus & action buttons | derived from the matrix at render time | `networkcore/base_core.html`, `farm/base_app.html` |

### 7.2 UI rule (both consoles)

Every menu item and every action button is **derived from the acting principal's effective
permissions** and is either **rendered or absent** — **hidden, never shown-disabled**
(docs/32 §1.3). A screen whose whole purpose is denied renders 404/403 with an honest message,
never a dead form.

### 7.3 Server rule (defense in depth)

Client state is never trusted: **every** mutating view and domain command re-checks the matrix
and **denies by default**, with an audited refusal on gated actions. UI hiding is convenience;
the server check is the control (ISO 27001 A.5.15). The 2026-12-08 `/farm/farms` crash is the
standing lesson: a button without a server entitlement check is a defect even when the click is
"unlikely".

## 8. Wizard flows

### 8.1 Company wizard (SYS ADMIN → SomaNetworkCore → `/core/wizard`)

The step order of §4.3. Existing behaviour retained: live SRI lookup (fail-honest), AM 003-2025
Lic. 1–7 catalog + capability gates for cannabis, per-segment THC thresholds, idempotent
re-provisioning on reopen (`?org=<id>`), SMTP credential delivery with disclosed console
fallback (fail-closed), one-transaction save (nothing half-created).

### 8.2 New Farm wizard (tenant admin → module console → `/farm/farms/new`)

New-farm creation is a **guided wizard** (DEC-L31 R-2), never an inline registry button:

| Step | Content | Notes |
|---|---|---|
| 1 | Farm basics — name, kind, description | typed values preserved across every detour |
| 2 | RUC / cédula + **live SRI verification** | optional; empty fields on failure, never fabricated |
| 3 | First sector + area (optional) | satisfies R-1: only tenant-admin gets here at all |
| 4 | Save | creates the farm org + owner membership, audited; returns to the farms list |

The wizard obeys the no-dead-end rule (DEC-L2): every master reference can be created in flow
and the round trip preserves typed input. A detour button must **never** trigger the waiting
form's field validation (`formnovalidate`) — detours are side quests, not submits.

## 9. Acceptance criteria

1. Signing in as SYS ADMIN lands in SomaNetworkCore (`/core/`) whose menu contains exactly:
   Overview · Companies · Modules · Roles & Profiles · Audit — and **no** farm/land/people/crop
   entry points. N+1: `/farm/dashboard` as SYS ADMIN redirects to `/core/`.
2. `/core/wizard` creates a company **modules-first** (step 3 before per-module config), writes
   `TenantModule` rows, and reopens idempotently.
3. `/core/companies/<tenant>/modules` assigns/suspends modules; unassigned modules are absent
   from the tenant's console (hidden, never shown-disabled) and blocked at the command layer.
4. `/core/roles` shows the system matrix and supports SYS ADMIN CRUD of custom profiles from
   the fixed vocabulary (unknown keys refused).
5. The tenant admin sees **New Farm (wizard)**; the area/sector registration entries appear
   **only** for `tenant_admin`; a farm owner/manager/worker/viewer sees no area registration
   affordance and the server refuses the action with an audited denial.
6. Posting `farm_create` without a tenant (e.g. as SYS ADMIN) returns an honest 403 — never a
   database error.
7. The matrix of §6 is the one in `apps/core/access.py`; a test asserts they match row-for-row
   (doc ↔ code cannot drift).
8. All five quality gates green; full pytest suite green (DEC-L3).

## 10. Honest gaps & open items

| # | Gap | Status | Tracking |
|---|---|---|---|
| G-1 | SpiceDB deployment + `check_permission` enforcement point (SFT-31 §8.3) | ⏳ designed; code enforcement is today's control | `docs/34` §7 open item |
| G-2 | Custom-profile → UI menu labels for non-system profiles (matrix rows exist; bespoke menus per custom profile) | ⏳ v1 renders system profiles' menus; custom profiles grant action rights | this doc §7 |
| G-3 | Modules `logistics`, `pos`, `market` are catalogued and assignable but their consoles are 📋 (per SFT-31 §8.1 status) — assignment rows may exist before the module's screens ship | 📋 honest | SFT-31 §8.1 |
| G-4 | Support/impersonation access for SYS ADMIN to tenant data (audited, time-boxed) | ⏳ not designed — R-3 forbids tenant writes today | `docs/34` §7 |
