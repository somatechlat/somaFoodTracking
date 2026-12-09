# soma-ui

The SomaFoodTracking design system (SFT-38 §2): design tokens and accessible
Vue 3.5 components shared by `soma-console` and `soma-pwa`. Dark and light
themes are both first-class (SFT-38 §2.2 — theme parity is the acceptance
criterion), self-hosted brand fonts, English + Spanish component strings with
zero hardcoded UI literals (REQ-I18N-01).

## Quick start

```ts
import { SomaUi, SCard, SButton } from 'soma-ui'
// Styles are bundled with the entry point; the explicit import also works:
import 'soma-ui/style.css'

app.use(SomaUi) // optional: provides i18n + toast store, registers S* components
```

```vue
<SCard title="Farms" subtitle="All farms in this tenant">
  <SButton variant="primary" size="md">Add farm</SButton>
</SCard>
```

## Design tokens

Tokens are CSS custom properties defined in `src/tokens.css` (dark theme at
`:root`, light theme at `:root[data-theme='light']`). §2.2 "Brand tokens" is
AUTHITATIVE and overrides §2.1. The Tailwind CSS v4 `@theme` bridge in
`src/styles.css` exposes them as utilities.

### Brand (§2.2, authoritative — identical in both themes)

| Token | Value | Notes |
|---|---|---|
| `--sft-accent` | `#FF4D00` | brand orange; `--sft-accent-gradient` `135deg #FF6A2A → #FF3D00` |
| `--sft-ink` | `#050505` | near-black ink (CTA inversion target) |
| `--sft-shadow-glow` | `0 18px 40px rgba(255,77,0,.18)` (dark) / `.12` (light) | featured-card glow |
| `--sft-font-display` | Geist (variable 100–900) | hero 900, uppercase, `-0.06em`, `lh .85` |
| `--sft-font-sans` | Inter Variable | body |
| `--sft-font-mono` | JetBrains Mono Variable | data, micro labels |
| `--sft-weight-black` / `--sft-tracking-hero` / `--sft-leading-hero` | `900` / `-0.06em` / `0.85` | hero type recipe |

All three faces are **self-hosted** (`src/fonts.css`; Geist vendored in
`src/fonts/`, the other two via `@fontsource-variable/*`) and inline into the
built CSS — the offline PWA never touches a font CDN.

### Surfaces & content contexts

| Group | Tokens | Utilities |
|---|---|---|
| Surfaces | `--sft-canvas`, `--sft-chrome`, `--sft-card`, `--sft-panel`, `--sft-raised` | `bg-background`, `bg-surface`, `bg-surface-raised`, `bg-surface-sunken` |
| Borders | `--sft-border`, `--sft-border-strong`, `--sft-chrome-border` | `border-border`, `border-border-strong` |
| Text | `--sft-text`, `--sft-text-muted`, `--sft-text-subtle`, `--sft-text-inverse` | `text-foreground`, `text-muted`, `text-subtle`, `text-inverse` |
| Status | `--sft-ok/warn/danger` (+ `-surface`, `-text`) | `text-ok`, `bg-ok-surface`, … |
| Radius | pill 999 / card 24 / card-sm 20 / 2xl 16 / input 12 / inner 10 | `rounded-sm`, `rounded-md`, `rounded-full` |
| Shadows | `--sft-shadow-sm/md/card/raised/glow` | `shadow-sm`, `shadow-md` |
| Type | `--sft-font-size-xs…3xl` + `micro(-sm)/unit/display(-sm/-lg)/hero` | `text-xs…text-3xl`, `font-sans`, `font-mono`, `font-display` |
| Spacing | `--sft-space-1…10` (8px grid, 4px half-step) | `p-4`, `gap-2`, … |
| Motion | `--sft-duration-fast/base/slow/fade` (120–300ms) | — |

Content-context bundles (`--sft-ctx-dark-*` / `--sft-ctx-light-*`) keep
signature contrast consistent in **both** themes: `.s-card` is always a cream
data card with ink text, `.s-surface-dark` is always a dark panel with cream
text, `.s-card--panel` follows the theme. Nested components re-adapt
automatically — never check the theme in component code.

Signature interactions (§2.2) are built in: card-brand hover fill (inner text
flips to white, arrow fades in), CTA inversion on primary buttons, brand
`::selection`, 4px brand scrollbar thumb, nav-link and section-label recipes,
featured-card glow. Effects stay restrained (1px hover-lift, `focus-visible`
rings, skeleton shimmer) and collapse under `prefers-reduced-motion`.

Utility classes for the §2.1/§2.2 recipes: `.s-canvas` (canvas + radial
texture), `.s-mono-label`, `.s-display-number` (tabular-nums) /
`.s-display-unit`, `.s-section-label`, `.s-nav-link`, `.sr-only`.

Switch themes on the document root: `<html data-theme="light">`
(`data-theme="dark"` or absent = dark). `SThemeToggle` only *emits* the
change — the host applies it (PWA persistence stays host-owned).

## Components

All components are keyboard-operable and labeled; ARIA is wired for you.

| Component | Contract |
|---|---|
| `SCard` | `title? subtitle? footer? label? variant: data\|panel, featured?, brandHover?, href?`; `header`/`footer`/`label`/`chip`/`affordance`/default slots; data-card or panel surface, 1px hover-lift, brand hover-fill + arrow affordance |
| `SField` | `label? hint? error? for?`; wraps any control with consistent label/hint/error layout and auto-wires `for`/`aria-describedby`/`aria-invalid` into the inner control |
| `SInput` | `v-model` (string), `placeholder`, `invalid`, `disabled`, `type`, `name`, `id` |
| `STextarea` | same as SInput plus `rows` |
| `SSelect` | native select styled; `options?: SOption[]` or `<option>` slots, `placeholder`, typed values preserved (`string \| number`) |
| `SCombobox` | `options` or async `loadOptions(query)`, `v-model`, `placeholder`, `clearable`; full keyboard nav (arrows/Home/End/Enter/Escape/Tab), WAI-ARIA listbox pattern, stale-response protection, loading + no-results states (behaviour in `useCombobox`) |
| `STable` | `columns: {key,label,sortable?,align?,type?: text\|number\|checkbox\|chip,tones?}`, `rows`, client-side sort with `aria-sort`, `number` cells right-aligned tabular-nums, `chip` cells render `SBadge`, loading skeleton, honest empty state, per-column `cell-<key>` slots, `caption` |
| `SDialog` | `v-model:open`, `title`, `description`, `actions` slot, `dismissible`, `closeable`; focus trap, focus restore, scroll lock |
| `SToast` + `useToast()` | `useToast().success/error/info(msg)`; auto-dismiss, `role=status/alert`, dismiss button |
| `SBadge` | `tone: ok\|warn\|danger\|neutral`; status dot + mono caps |
| `SButton` | `variant: primary\|cta\|secondary\|ghost\|danger`, `size: sm\|md`, `loading`, `disabled`, `type`; `icon` slot (decorative); pill-shaped, mono-tracked uppercase labels; `primary` = brand gradient + CTA inversion on hover, `cta` = the hero-band recipe (rounded-full, brand gradient + glow shadow, CTA inversion, display-scale padding) |
| `SCheckbox` | `v-model: boolean`, `label`, `hint?`, `indeterminate?`, `disabled?`, `invalid?`, `name?`, `value?`; native checkbox semantics, tri-state dash glyph, SField-compatible |
| `SToggle` | `v-model: boolean`, `label`, `hint?`, `disabled?`, `invalid?`, `name?`; `role="switch"` on a native checkbox, brand track + sliding knob |
| `SSkeleton` | `width/height` (px or CSS), `radius`, `announce?` (decorative by default) |
| `SSectionLabel` | `label`, `as?`; §2.2 brand rule + 11px font-black uppercase `tracking .5em` label |
| `SThemeToggle` | `v-model: dark\|light`, `label?`, `iconOnly?`, `disabled?`; moon/sun radiogroup with sliding pill, `iconOnly` compacts to a glyph tray with sr-only labels, emits `update:modelValue` + `themeChange`, never touches `document` |
| `SSegmentedControl` | `options: SSegment[]`, `v-model`, `label?`, `disabled?`; radiogroup with sliding pill + keyboard, optional tone dots, `icon` scoped slot (`{option, active}`) |
| `SFilterChips` | `chips: SFilterChip[]`, `v-model: value[]`, `single?`, `disabled?`; toggle-button group with real match counts |
| `SIconTray` | `items: SIconTrayItem[]`, `v-model?`, `label?`; toolbar with dividers + `icon` scoped slot |
| `SStatStrip` | `stats: SStatItem[]`, `label?`; description list of display numerals with inline muted units and status dots |
| `SMetricCard` | `label`, `value`, `unit?`, `chip?/chipTone?`, `stats?: SMetricStat[]`, `href?`, `featured?`; big metric card with optional link affordance and chart slot |
| `SSparkline` | `values: number[]`, `width/height?`, `area?`, `label?`; SVG polyline normalized to the data min/max |
| `SHistogram` | `values: number[]`, `highlight?: number[]`, `width/height?`, `label?`; SVG bars scaled to the peak |
| `SGauge` | `value`, `max?`, `size?`, `label?`; semicircle meter arc + marker + display numeral |
| `STickScale` | `value`, `min`, `max`, `optimal?: [lo,hi]`, `label?`; tick scale with optimal band and accent marker |
| `SHeatStrip` | `values: number[]`, `columns?`, `label?`; heat cells at real normalized intensity, brand peak cell |
| `SMiniBars` | `items: SMiniBarItem[]`, `label?`; labelled horizontal bars + value chips |
| `SWizardStepper` | `steps: SWizardStep[]`, `current` (1-based), `label?`; `select(step)` for reached steps only (ahead locked unless `step.disabled: false`), zero-padded mono numbers, check glyph on completed, `aria-current="step"` brand pill, translated status in sr-only text |

`SOption` and other shared types are exported from `soma-ui`.

## i18n

Component strings live in `src/i18n/en.json` / `es.json`. Components receive
their i18n instance via provide/inject — either the SomaUi plugin or an
explicit `provide(somaUiI18nKey, composer)` — and fall back to a built-in
English instance.

Standalone (no host i18n):

```ts
app.use(SomaUi, { locale: 'es' })
```

Shared host instance (vue-i18n):

```ts
import { createI18n } from 'vue-i18n'
import { SomaUi, withSomaUiMessages } from 'soma-ui'

const i18n = createI18n({
  legacy: false,
  locale: 'es',
  fallbackLocale: 'en',
  messages: withSomaUiMessages({ en: { /* app strings */ }, es: { /* … */ } }),
})
app.use(i18n)
app.use(SomaUi, { i18n }) // component strings resolve from the same catalogs
```

`npm run i18n:check` fails on missing/extra/empty keys between the catalogs.
Every user-visible string (labels, ARIA, placeholders, empty states) must come
from these catalogs — `scripts/check_i18n_literals.py` (repo root) enforces
zero literals in `soma-ui/src/**` (REQ-I18N-01).

## Toasts

```vue
<template><SToast /></template>
<script setup lang="ts">
import { useToast } from 'soma-ui'
const toast = useToast()
toast.success('Saved') // also: toast.error(msg), toast.info(msg)
</script>
```

## Development

```sh
npm run typecheck -w soma-ui   # vue-tsc, strict
npm run test -w soma-ui        # vitest (happy-dom) + @vue/test-utils
npm run i18n:check -w soma-ui  # en/es catalog parity
npm run build -w soma-ui       # Vite library build (dist/soma-ui.js + .css)
```
