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

### 2.1 Visual language — normative (owner reference boards, 2026-12-09)

Extracted from the owner's four boards (KORVA match analysis ×2, ClimbingAddict dashboard,
dark pill-tray close-up). **Both themes must be first-class: every component ships a perfect
dark AND light rendering** (dark = default; light via `<html data-theme="light">`).

**Surfaces & color**
- Dark theme: canvas near-black `#0A0A0B` with a very subtle radial texture; chrome (topbar,
  sidebar, pill trays, hero) = elevated charcoal `#141416` with `1px rgba(255,255,255,.07)`
  borders; **data cards = warm cream `#FAFAF7`** with near-black text (the signature KORVA
  contrast) and optional dark panel cards `#17171A` for side widgets.
- Light theme: warm canvas `#F5F4F1`, cards pure white `#FFFFFF`, chrome white with
  `1px rgba(0,0,0,.06)` borders, text `#17171A`.
- Accent: brand orange `#FF4D00`; gradient `linear-gradient(135deg,#FF6A2A,#FF3D00)` for
  active nav pills and primary CTAs. Status: ok green / warn amber / danger red-orange, each
  with a tinted pill background.
- Muted text `#8A8A90` (dark) / `#6B6B72` (light). Borders/shadows invert cleanly per theme.

**Type**
- Display: geometric grotesque (Inter), big numerals 40–56px, weight 600–700, tracking −0.02em,
  `font-variant-numeric: tabular-nums`; unit suffix inline 13–15px muted (e.g. `28.6` *sec avg
  rally*, `86` *% clean contact*).
- Micro-labels: **monospace** (JetBrains Mono/IBM Plex Mono) 10–11px UPPERCASE, letter-spacing
  0.12em, muted (e.g. `MATCH #KV-24118`, `DISTANCE`, `LOW · OPTIMAL · HIGH`).

**Shape & motion**
- Radius: pill `999px` (buttons, chips, tabs, trays), card `20–24px`, inputs `12px`, inner `10px`.
- Shadows: dark `0 20px 50px rgba(0,0,0,.45)`; light `0 8px 24px rgba(20,20,25,.08)`.
- Motion 120–180ms ease-out; card hover `translateY(-1px)`; sliding active-pill on segmented
  controls and theme toggle; `prefers-reduced-motion` collapses all of it.

**Patterns (component recipes)**
- **SMetricCard**: mono label + optional chip + `↗` corner affordance · display number + muted
  unit · optional footer stat pairs with mono captions · optional mini-chart slot.
- **SSegmentedControl**: elevated pill tray; active segment = raised pill with shadow; optional
  leading status dot on active (`Court view •`).
- **SFilterChips**: pill row; active = solid accent/white pill.
- **SBadge (status pill)**: tinted bg + leading colored dot + mono caps text (`GOOD`, `HIGH`).
- **SIconTray**: pill container of icon buttons with thin divider separators.
- **SStatStrip**: pill bar — icon + mono label + big number groups split by vertical dividers.
- **SThemeToggle**: moon/sun pill tray with sliding active pill.
- **STable**: checkbox column, chip cells, right-aligned tabular numerals, mono caps headers,
  rounded row separators, hover row tint.
- **Micro-visualizations (new primitives):** `SSparkline` (line + gradient fill), `SHistogram`
  (bars with accent-highlighted segments), `SGauge` (semicircle, marker dot, `72 /100`),
  `STickScale` (LOW→HIGH ticks + accent marker), `SHeatStrip` (rounded-square grid, grayscale
  + accent peak), `SMiniBars` (horizontal bars with inline value chips).
- **App chrome**: sidebar (mono section captions `OVERVIEW`/`MORE`, active = gradient pill),
  topbar (logo · org-switcher combobox pill · centered segment tabs · icon tray + avatar chip ·
  `⌘K` search pill), hero band (dark panel with mono metadata rows + big title + pill toggles —
  the hero stays dark in both themes).

### 2.2 Brand tokens — AUTHORITATIVE (yachaq.ai + somatech.dev, extracted 2026-12-09)

The two brand sites share one design system; its values **override** any placeholder in §2.1:

- **Color**: brand `#FF4D00` (both sites' `theme-color`); ink `#050505`; dark section `#050505`,
  dark card `#121212`; light card `#f5f5f5`; borders `rgba(0,0,0,.05)` / `rgba(255,255,255,.05–.08)`;
  brand-glow shadow `0 18px 40px rgba(255,77,0,.12)` (`.18` dark) for featured/emphasized cards.
- **Type**: `Geist` = display (hero 900, uppercase, tracking `-0.06em`, line-height `0.85`);
  `Inter` = body (400–900); `JetBrains Mono` = data/labels. Section labels: 11px font-black
  uppercase `tracking-[0.5em]` in brand, preceded by a `h-px w-16 bg-brand` rule. Big stats:
  `text-5xl font-black tracking-tighter text-brand` + tiny uppercase caption. Pills/CTAs:
  `rounded-full`, uppercase, font-black, `tracking-[0.08–0.4em]`.
- **Signature interactions** (must exist in `soma-ui`):
  1. **card-brand hover**: card fills with `#FF4D00`, all inner text → white, `→`/`↗` icon fades
     in (`opacity 0→1`, 0.3s ease).
  2. **CTA inversion**: brand pill → ink/white on hover.
  3. `::selection` = brand bg + white; scrollbar = 4px brand thumb, transparent track.
  4. Nav links 11px font-black uppercase `tracking-[0.2em]`, muted → ink/white on hover.
  5. Language dropdown: `rounded-xl shadow-xl`, options hover-fill brand, active = brand fill.
  6. Featured card: brand border + brand-glow shadow. Event/list cards: `rounded-2xl`,
     `hover:shadow-2xl hover:shadow-brand/10`, media `scale-105` on hover.

### 2.3 Language policy — normative (owner ruling)

- **Default language: SPANISH (Latin American)** — `es` catalog, labeled "Español
  (Latinoamérica)"; English is the secondary. `LANGUAGE_CODE = "es"`, vue-i18n default `es`,
  first-visit fallback order: user preference → cookie → `Accept-Language` → **es**.
- **100% of user-visible strings go through i18n** — no hardcoded UI text anywhere (Django
  templates: gettext; Vue: catalogs). Translation completeness is a build gate
  (`i18n:check` parity + coverage report). Numbers/dates/currency via `Intl` with `es-EC` formats.
- **CENTRALIZED CATALOGS — ZERO HARDCODED STRINGS (owner ruling 2026-12-09, binding for every
  agent):** every label, title, placeholder, hint, message and button lives ONLY in a central
  catalog — Django gettext (`locale/{en,es}/LC_MESSAGES/django.po`) for server-rendered
  surfaces; `src/i18n/{en,es}.json` for each frontend package. Components and templates
  reference keys; **inline string literals in code are forbidden**. Enforcement is automated:
  `scripts/check_i18n_literals.py` scans templates and Vue/TS sources and
  `tests/test_no_hardcoded_strings.py` enforces a ratchet against
  `tests/i18n_literals_baseline.json` — any increase in hardcoded strings fails the suite;
  the baseline only shrinks and the target is zero. A review that adds an inline UI string
  fails CI; there is no appeal to "it's just one label".

### 2.4 Settings screen — normative

The console ships a standard **Settings** area (app chrome → user menu → Ajustes): Profile
(name, email, avatar), **Language** (Español/English), **Theme** (dark/light/system), Password
change, and tenant/org info (read-only). Built exclusively from `soma-ui` components.

### 2.5 Design governance — normative for every agent

**No agent may invent styles.** All screens and modules are composed exclusively from `soma-ui`
components and tokens (§2.1–§2.2); one-off CSS, foreign widget styles and ad-hoc colors are
forbidden. New visual needs → extend `soma-ui` (with tests) instead of styling locally. The
token/component system is the single source of truth; QA includes theme parity (dark + light)
and i18n completeness for every screen.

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
