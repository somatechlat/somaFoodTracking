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

## 4. Page-by-page inventory

> Populated from the codebase survey of every route in `apps/*/urls.py` + views + templates.

| Page (route) | Catalogs / types | How managed | Lifecycle / status | How advanced | CRUD gaps |
|---|---|---|---|---|---|
| _(see §4.1–4.n, filled from survey)_ | | | | | |

### 4.1 Crops (`/farm/crops`) + crop detail

- **Crop types:** from `CropProfile` (crop-type lifecycle profiles) — currently **FIXED** in code
  (`apps/farm/crops.py` / `ui.py`). Target: **MANAGED on the Crops page** (FR-SFT-57).
- **Lifecycle:** per-crop-type stage sequence (`ui.stage_state` + `STAGE_EVIDENCE`), **event-driven**
  today (a stage completes when its CTE evidence lands). Target: + role-gated **advance** button
  (FR-SFT-54) and **editable durations → probable timeline** (FR-SFT-55/56).
- **Status:** `Crop.STATUS_CHOICES` — **FIXED**; candidate to promote to managed/tunable per type.

## 5. Hardcoded catalogs → candidates for managed data

| Constant | Location | Drives | Target |
|---|---|---|---|
| `Crop.STATUS_CHOICES` | `apps/farm/models.py` | crop status | tunable per crop type |
| `CropProfile` / lifecycle stages + durations | `apps/farm/crops.py`, `ui.py` | crop timeline | managed on Crops page (FR-SFT-55/57) |
| `STAGE_EVIDENCE`, `CATEGORY_ORDER`, `CATEGORY_COLORS` | `apps/farm/ui.py` | stage completion, activity categories | documented FIXED (or managed) |
| Kind/role/soil/water/metric choices | various `models.py` | forms | COMBO where user-facing |

## 6. Pages with lifecycles & advance affordance

| Page | Lifecycle | Advance button today? | Role-gated? | Target |
|---|---|---|---|---|
| Crop detail | crop stage sequence | **No** (evidence-driven only) | n/a | add role-gated advance (FR-SFT-54) |

## 7. Open items

| # | Item | Owner | Due |
|---|---|---|---|
| OI-M1 | Promote crop types + lifecycles to managed data on the Crops page | Requirements Owner | C8/B |
| OI-M2 | Convert `FREETEXT` catalog fields (e.g. `ActivityForm.product_name`) to COMBO | Requirements Owner | C8/B |
| OI-M3 | Add role-gated "advance lifecycle" + per-type durations + probable timeline | Requirements Owner | C8/B |
