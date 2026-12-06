# SFT-23 — Catalog / Type / Lifecycle Manageability Inventory

**Document ID:** SFT-23 · **Version:** 0.1 · **Date:** 2026-12-06
**Status:** Draft · **Owner:** Requirements Owner · **Next review:** 2027-06-04
**Normative:** ISO/IEC/IEEE 29148:2018 · **Related:** SFT-02 §5.9 (FR-SFT-53..63), SFT-06, SFT-12 §6
**Trigger:** Operator brief 2026-12-06 — *"crop types must be manageable from the Crops page; review
every single page for the catalogs, types, lifecycles of each page."*

---

## 1. Purpose

A page-by-page inventory of every **catalog**, **type**, and **lifecycle** in SomaFoodTracking, and
whether each is **manageable in the UI** or a **fixed code constant**. This is the manageability
sweep required by **FR-SFT-63**: every dropdown/type/lifecycle that drives a page must be either
manageable in the UI or explicitly documented here as fixed. It is the basis for turning hardcoded
catalogs into managed data (crop types, status choices, stage durations) — per FR-SFT-55/57.

## 2. Governing rules (from SFT-02 §5.9)

- **Master data first** · **real data only** (no invented values).
- **Catalog-backed fields are cross-referenced comboboxes** (typeahead), never free text (FR-SFT-60),
  with inline "create new" (FR-SFT-61) and role gating (FR-SFT-62).
- **Crop types are managed on the Crops page**, with tunable lifecycles + durations (FR-SFT-55/57).
- **Lifecycles** advance by CTE evidence *or* a role-gated manual "advance" action (FR-SFT-54), and
  every advance is an append-only audit + event.

## 3. Classification key

| Tag | Meaning |
|---|---|
| **MANAGED** | Editable in the UI (a model + CRUD surface). |
| **COMBO** | Cross-referenced combobox against a managed catalog (typeahead). |
| **FIXED** | Hardcoded Python constant (e.g. `STATUS_CHOICES`, `CATEGORY_ORDER`) — documented here, candidate to promote to managed data. |
| **FREETEXT** | Unconstrained text input — **violation** of FR-SFT-60; must become COMBO. |

## 4. Page-by-page inventory (surveyed 2026-12-06)

| Page (route → template) | Catalogs / types | How managed | Lifecycle / status | How advanced | CRUD gaps |
|---|---|---|---|---|---|
| Dashboard `/farm/` | crop types (`CropProfile`), chart `CATEGORY_ORDER`/`COLORS` | profiles seed-only; chart cats **FIXED** `farm/ui.py:27-40` | per-crop "current stage" chip | read-only | read-only |
| Land & Map `/farm/land` | `Sector` **COMBO** (model); `soil_type`/`water_source` **FREETEXT** | Sector create-only + admin; soil/water unmanaged | `is_active` flags, no workflow | n/a | create-only; map geometry edit/clear (done); **no attribute edit/delete** |
| People `/farm/people` | `PersonRole` **COMBO** (DB); `FarmMembership.ROLE_CHOICES` **FIXED** | PersonRole = admin only; roles code-fixed | none (roles gate `can_manage`/`can_log`) | n/a | **create-only person**; no edit/delete |
| Resources `/farm/resources` | `Resource.CATEGORY_CHOICES`/`STATUS_CHOICES` **FIXED** | code-fixed | status set **once** at creation | **no transition action** | create-only; no edit/delete/status change |
| Sensors `/farm/sensors` | `SensorType` **COMBO** (DB); status/quality **FIXED** | SensorType admin only; rest code-fixed | status set once; `is_online` computed | **no lifecycle action** | create-only; map pin clear only |
| Crops `/farm/crops` | **crop types free-text** matched to `CropProfile` (seed-only); no picker | **NEITHER** (FREETEXT + seed-only rows) | stage stepper (`ui.stage_state`) **event-driven** | **event-only** — **no advance button** | read-only list; crops created on farm page |
| Crop create `/farm/farm/<org>/crops/new` | `facility`/`responsible` **COMBO**; `crop_type`/`variety`/`unit` **FREETEXT** (`variety` ignores `catalog.Variety`) | comboboxes DB-backed; type/variety/unit unmanaged | master-data gate → writes `planting` CTE + `Lot` | n/a | **create-only**; no crop edit, **no delete** |
| Crop detail `/farm/crop/<id>` | `product_name` **FREETEXT** (should be `InputMaterial` COMBO); activity types **FIXED** | product names unmanaged; activity code-fixed | (a) stepper event-driven; (b) `Crop.STATUS_CHOICES` auto; (c) CTE timeline | **no advance button**, **no durations/timeline** | activity log append-only; **no crop edit/close/delete** |
| Inputs `/farm/inputs` | `InputMaterial` rows; `SYSTEM_CHOICES` **FIXED** | **seed-only**, no admin/UI | `suitable_stages` JSON (unmanaged) | n/a | **read-only, zero CRUD** |
| Portal `/t/<lot>` | KDE chips | — | journey timeline (`Event` by `occurred_at`) | event-driven (API) | public read-only |
| Compliance `/compliance/plan/<org>` | `FDA_CTE_COLUMNS`/`SFT_TO_FDA_TAB` **FIXED** | code-fixed | none | n/a | read-only + export |
| API-only `/api/v1/...` | `CTE_TYPES` (20 frozen), `Event/Lot/…_STATUS_CHOICES` **FIXED** | code constants, read-only config API | event status pipeline-automated | automatic, **no operator action** | API CRUD (DRF); no mgmt UI |

Roles gating: crop create + registry POSTs + map JSON = `can_manage` (owner/manager); activity log = `can_log` (+worker); viewer read-only.

### 4.1 Crops (`/farm/crops`) + crop detail — the priority surface

- **Crop types:** `CropProfile` (`apps/catalog/models.py:67`) holds crop types + per-type `lifecycle`
  (ordered stages JSON), `stage_inputs`, `stage_activities`, `ui_color`. **DB-backed but NOT
  UI-manageable** — `apps/catalog/` has no `admin.py`/views/urls; rows only exist via
  `seed_agronomy` (which **overwrites** them each run). Meanwhile `Crop.crop_type` is a **free-text
  CharField** (`apps/farm/models.py:87`) loosely string-matched to profiles
  (`ui.profile_for()` → `CropProfile.objects.filter(crop_type=text.lower())`). The Crops template
  says *"pick a catalog crop type to unlock stage guidance"* but **no picker exists**. → FR-SFT-57.
- **Lifecycle:** per-type stage sequence driven by CTE evidence (`ui.stage_state` +
  `STAGE_EVIDENCE`, `farm/ui.py:20`). **Event-driven only** — a stage flips when its evidence lands;
  **no advance button** (FR-SFT-54), **no per-stage durations / probable timeline** (FR-SFT-55/56).
- **Status:** `Crop.STATUS_CHOICES` (growing/harvested/closed, `farm/models.py:75`) auto-sets
  `harvested` on a harvest activity; **`closed` is unreachable** by any code path.

> **⚠ Real defect found (the reference cannabis crop):** `STAGE_EVIDENCE` only maps
> `transplant`/`clone` ← `planting` and `harvest` ← `harvest`, so **only those stages can ever show
> as "done."** For cannabis (`clone → vegetative → flower → flush → harvest → dry → cure`), the
> **flowering, flush, dry and cure stages can NEVER complete** — exactly the "flowering period" the
> operator asked about. Also a latent key mismatch: the profile uses `flower` while
> `InputMaterial.suitable_stages` uses `flowering`. Fixing this is part of Epic B (FR-SFT-53/54/55).

## 5. Hardcoded catalogs → candidates for managed data

| # | Constant | Location | Drives | Target |
|---|---|---|---|---|
| 1 | `CropProfile` + `lifecycle`/`stage_inputs`/`stage_activities` | `catalog/models.py:67` | crop types, timeline | **managed on Crops page** (FR-SFT-55/57); stop `seed_agronomy` overwrite |
| 2 | `STAGE_EVIDENCE` | `farm/ui.py:20` | stage completion | fix (unblock flower/flush/dry/cure) + make evidence configurable |
| 3 | stage key naming (`flower` vs `flowering`) | `seed_agronomy.py` | cross-catalog join | normalize keys |
| 4 | per-stage **durations** | *(none exist)* | probable timeline | **add duration field** (FR-SFT-55/56) |
| 5 | `ACTIVITY_CHOICES`/`ACTIVITY_CTES`/`ACTIVITY_INPUT_TYPES` | `farm/forms.py:10`, `services.py:22-32` | activity log | managed or documented FIXED |
| 6 | `CATEGORY_ORDER`/`ACTIVITY_CATEGORIES`/`CATEGORY_COLORS` | `farm/ui.py:27-40` | dashboard chart | documented FIXED (or managed) |
| 7 | `Crop.STATUS_CHOICES` | `farm/models.py:75` | crop status | tunable per type; make `closed` reachable |
| 8 | `Resource.CATEGORY_CHOICES`/`STATUS_CHOICES` | `directory/models.py:230,239` | resources | managed + add transitions |
| 9 | `Sensor.STATUS_CHOICES`/`SensorReading.QUALITY_CHOICES` | `sensors/models.py:54,113` | sensors | managed + add decommission |
| 10 | `Organization.KIND_CHOICES`, `FarmMembership.ROLE_CHOICES`, `SomaUser.ROLE_CHOICES`, `Tenant.OVERLAY_CHOICES` | `directory`/`farm`/`identity`/`core` models | roles/kinds | documented FIXED (governance) |
| 11 | `CTE_TYPES` + `Event/Lot/LotRelation/EventLot` choices | `traceability/domain/catalog.py:22`, `traceability/models.py` | CTE core | documented FIXED (compliance spine) |
| 12 | **FREETEXT → COMBO:** `Crop.variety`, `product_name`, `Facility.soil_type`/`water_source`, `Crop.unit`, irrigation `method` | `farm/forms.py`, `farm/models.py` | forms | **COMBO** (FR-SFT-60/61) |
| 13 | `FDA_CTE_COLUMNS`/`SFT_TO_FDA_TAB` | `compliance/fda_template.py` | FDA export | documented FIXED |
| 14 | `Recall.STATUS/SEVERITY`, `Sscc.STATUS_CHOICES`, `OutboxEntry.STATUS_CHOICES` | `recall`/`gs1`/`interop` models | API lifecycles | documented FIXED |

**DB-backed catalogs and where they're manageable today:** `PersonRole`, `SensorType` → **Django
admin only**; `CropProfile`, `InputMaterial`, `Variety`, `ProductProfile` → **nowhere** (seed/shell
only). FR-SFT-62/63 require a proper in-UI management surface with role gating.

## 6. Pages with lifecycles & advance affordance

| Lifecycle | Where shown | Advancement | Advance button? | Target |
|---|---|---|---|---|
| Crop stage stepper (`CropProfile.lifecycle`) | Crops cards + crop detail | **event-driven only** (`STAGE_EVIDENCE`) | **No** | add role-gated advance (FR-SFT-54) |
| Crop season status (growing→harvested→closed) | crops/farm detail | auto (`harvested` on harvest; `closed` unreachable) | **No** | manual + reachable states |
| Event status (accepted→…→confirmed) | API only | automatic pipeline | No | (by design) |
| Resource / Sensor status | resources/sensors | set once at creation | **No** | add transition actions |
| Consumer journey timeline | `/t/<lot>` | append-only events | n/a | read-only |

> Note: there is **no `TraceEvent` model** in SomaFoodTracking (that is `l10n_ec_agro.trace_event` in
> the Odoo repo). Here the equivalents are `traceability.Event` (hash-chained CTE) and the stage
> table in `06_DATA_MODEL_CTE_KDE.md` §6 (cannabis seed-to-sale chain — docs-only, not a stepper).

## 7. Open items

| # | Item | Owner | Due |
|---|---|---|---|
| OI-M1 | Promote crop types + lifecycles to managed data on the Crops page | Requirements Owner | C8/B |
| OI-M2 | Convert `FREETEXT` catalog fields (e.g. `ActivityForm.product_name`) to COMBO | Requirements Owner | C8/B |
| OI-M3 | Add role-gated "advance lifecycle" + per-type durations + probable timeline | Requirements Owner | C8/B |
