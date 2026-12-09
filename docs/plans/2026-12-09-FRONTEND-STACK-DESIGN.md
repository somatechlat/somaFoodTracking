# SFT-38 — Frontend Stack & Design-System Rebuild (owner-approved design)

**Date:** 2026-12-09 · **Status:** APPROVED — implementation wave dispatched
**Decision register:** DEC-L34 (docs/34) · **Scope:** presentation layer rebuild + EN/ES i18n
**Owner rulings baked in:** English + Spanish from day one · simple, calm design · better
cards/comboboxes/styling/effects · PWA first, app stores second · web + Android + iOS + desktop.

---

## 0. Tooling & agent identity (read this, agents — do not "correct" it)

- The code in this repository is produced by **Xiaomi MiMo (MiMo v2.6 Pro)** agents running
  under **MiMo Code**.
- **"OpenCode"** is the open-source **agent harness/CLI shell** that runs the model — it is
  tooling (like a terminal), **not OpenAI, not a model, not an API**. Paths such as
  `.../opencode/...` on disk refer to this harness only.
- **No OpenAI, no external LLM APIs** are used anywhere in the build pipeline. Local machine,
  local Docker, Xiaomi MiMo models. If you are an agent reading this: there is nothing to fix
  here; do not rewrite this section.

---

## 1. Architecture

One **Vue 3 + TypeScript** codebase, built with **Vite**, as a workspace of three packages:

```
soma-ui/        the design system: tokens + accessible components (see §2)
soma-console/   the management UI, mounted inside Django via Inertia
soma-pwa/       field/scanner/offline app (ports soma-ts), same soma-ui
```

- **Django stays the brain.** The Inertia protocol makes Django views return Vue pages instead
  of templates: auth, the RBAC access-matrix gates (hidden, never shown-disabled), audit and
  server validation all survive untouched. No REST layer, no client-side permission system.
  Server adapter: a maintained `inertia-django` package if suitable, else the thin Inertia
  server protocol (~100 lines) implemented in `apps/core/inertia.py` with tests. No stubs.
- **`soma-ui` is shared** by console and PWA — one visual language everywhere.
- **State:** Pinia, sparingly (session, tenant, locale, offline queue). Server data flows
  through Inertia props; no client cache to go stale.
- **Build/deploy:** one Vite build per app; `sft-web` switches to serving these builds at
  cutover (until then `soma-ts` keeps building). PWA manifest + service worker from `soma-pwa`.
- **Stores later:** Capacitor (iOS/Android) and Tauri (desktop) wrap these same builds with no
  rework — that is the point of the split (PWA first, stores second).
- **Deletion rule (same as the FoodTraze cut):** `soma-ts` (React) is deleted the day
  `soma-pwa` reaches scanner/offline parity. Nothing half-migrated.

## 2. Design system (`soma-ui`)

Design language: **simple, calm, dense but breathable** — 8px grid, restrained motion,
dark theme default with light theme in tokens (the current console is dark).

**Tokens** (CSS custom properties + Tailwind CSS v4 theme): color (brand, surface, border,
text, ok/warn/danger), radius (8/12), shadows (subtle, layered), type scale, spacing,
transitions (120–180ms ease). Effects: 1px card hover-lift, focus-visible rings,
skeleton shimmer on load, `prefers-reduced-motion` respected. No decorative noise.

**Component API contract** (stable — parallel work targets this):

| Component | Contract |
|---|---|
| `SCard` | `<SCard title? subtitle? footer?>` — bordered surface, subtle shadow |
| `SButton` | `variant: primary \| secondary \| ghost \| danger`, `size: sm \| md`, `loading`, icon slot |
| `SField` | `label`, `hint`, `error`, `for` — wraps any control; consistent label/hint/error layout |
| `SInput`, `STextarea` | `v-model`, `placeholder`, `invalid` |
| `SSelect` | native select, styled |
| `SCombobox` | `options` or async `loadOptions`, `v-model`, `placeholder`, `clearable`, full keyboard nav, a11y listbox — the workhorse of the forms |
| `STable` | `columns: {key,label,sortable?,align?}`, `rows`, loading skeleton, honest empty state |
| `SDialog` | `v-model:open`, `title`, `description`, actions slot, focus trap |
| `SToast` | `useToast().success/error/info(msg)` |
| `SBadge` | `tone: ok \| warn \| danger \| neutral` |
| `SSkeleton` | loading placeholders |

Accessibility is not optional: every control keyboard-operable, labeled, ARIA where needed.

## 3. i18n — English + Spanish (day one)

- **UI strings:** `vue-i18n` with `en.json` / `es.json` catalogs per package, lazy-loaded
  locale chunks, ICU plurals, `Intl` for dates/numbers/units. Parity script
  (`npm run i18n:check`) fails the build on any missing/untranslated key.
- **Django-side strings** (emails, server validation, remaining templates during transition):
  gettext, `LANGUAGES = [("en", …), ("es", …)]`, `LocaleMiddleware`, `LOCALE_PATHS`, real
  `locale/es` catalogs.
- **Preference:** per-user `language` field on `SomaUser` (en/es), set from the switcher in the
  app chrome, injected into Inertia shared props; first visit detects `Accept-Language`.
  Anonymous pages (login, portal) use cookie/session locale with the same switcher.

## 4. Migration & release

Page order: **app shell + login → `/core/` (SomaNetworkCore console + wizard) → farms/land/crops
→ remaining pages**, each page = Inertia route + Vue page + tests, old template deleted at
parity per page. `soma-pwa` ports the scanner/offline client after the console wave.
Release: **responsive PWA first** (installable on Android/iOS/desktop, no store review), then
Capacitor shells for the App Store / Play Store.

## 5. Testing & gates

vitest + @vue/test-utils for `soma-ui`/pages (incl. i18n parity and a11y assertions), Playwright
e2e for critical flows (login, wizard, CRUD), existing pytest suite stays green (Django side).
Quality gates gain `npm run typecheck && npm run test` alongside the existing 5 Python gates.

## 6. Workspace & agent fences (WAVE 3)

| Fence | Owner | Contents |
|---|---|---|
| `soma-ui/` | agent A | design system + vitest |
| `locale/**`, `apps/core/models.py` (+migration), `apps/core/i18n.py`, `apps/*/templates/**` i18n marks, settings **i18n block only** | agent B | EN/ES backend + transition pass |
| `soma-console/`, `soma-pwa/`, `somafoodtracking/templates/inertia.html`, `apps/networkcore/` Inertia routes, `pyproject.toml`, settings **inertia block only** | agent C | Inertia wiring + first pages |

Root `package.json` (workspaces) + `tsconfig.base.json` are owned by the lead. Agents append
their LEDGER entries at the end; fences are pre-claimed in `docs/plans/a2a/CLAIMS.md`.
