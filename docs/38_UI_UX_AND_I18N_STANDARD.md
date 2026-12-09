# SFT-38 — UI/UX & Internationalization Standard

**Document type:** Normative standard (ISO/IEC/IEEE 29148 requirements style)
**Status:** BINDING — in force for every agent and every commit
**Date:** 2026-12-09 · **Version:** 1.0
**Owner:** Somatech.dev · **Decision basis:** DEC-L34, DEC-L35 (docs/34)
**Companion documents:** `docs/plans/2026-12-09-FRONTEND-STACK-DESIGN.md` (design record,
§2.1–§2.5) · `AGENTS.md` (agent-facing rules digest) · `soma-ui/README.md` (component API)

---

## 1. Scope

This standard governs **all user-facing strings and all visual design** in the SomaFoodTracking
platform: Django server-rendered surfaces, `soma-console`, `soma-pwa`, and the shared design
system `soma-ui`. It applies to every agent, every module and every commit from 2026-12-09 on.

## 2. Normative references

- DEC-L34 (frontend stack: Vue 3 + Vite + Inertia over Django), DEC-L35 (i18n + design
  governance rulings) — `docs/34_OWNER_DECISIONS_AND_SCOPE_FREEZE.md`
- Brand baselines: `www.yachaq.ai`, `www.somatech.dev` (extracted 2026-12-09, authoritative)
- ISO/IEC/IEEE 29148 (requirements quality), WCAG 2.1 AA (accessibility direction)

## 3. Requirements

Requirement IDs are normative. Each SHALL statement carries acceptance criteria (AC) and a
verification method (V). "Catalog" means a centralized message catalog: Django gettext
(`locale/{en,es}/LC_MESSAGES/django.po`) or a frontend `src/i18n/{en,es}.json`.

### 3.1 Internationalization

| ID | Requirement (SHALL) | Acceptance criteria | Verification |
|---|---|---|---|
| REQ-I18N-01 | Every user-visible string (label, title, placeholder, hint, message, button, error, empty state, ARIA label) come from a centralized catalog. Inline literals in code are forbidden. | Zero hardcoded strings in templates and Vue/TS sources | `scripts/check_i18n_literals.py` ratchet `tests/test_no_hardcoded_strings.py` (target: 0) |
| REQ-I18N-02 | The default language be **Spanish (Latin American)**, labeled "Español (Latinoamérica)"; English secondary. Resolution: user preference → cookie → Accept-Language → `es`. | Default rendering of every surface is Spanish; switch persists per user | `tests/test_i18n.py` + console locale tests |
| REQ-I18N-03 | Translation coverage be complete and parity-checked: no catalog key may be missing, extra or empty between locales. | `i18n:check` parity green; coverage report of the audit retained | `npm run i18n:check` + gettext `compilemessages` |
| REQ-I18N-04 | Dates, numbers, currency and units be locale-formatted (`Intl`, `es-EC` conventions) — never concatenated by hand. | Spot-rendered values use locale formats | page tests (ES rendering) |

### 3.2 Design system & UI

| ID | Requirement (SHALL) | Acceptance criteria | Verification |
|---|---|---|---|
| REQ-UI-01 | All screens and modules be composed exclusively from `soma-ui` components and tokens. One-off CSS, ad-hoc colors and foreign widget styles are forbidden. New visual needs extend `soma-ui` (with tests). | Review finds no styling outside the system | code review + design-governance clause (§5) |
| REQ-UI-02 | Visual values follow the authoritative brand tokens (design record §2.2): `#FF4D00` brand, `#050505` ink, Geist (display) / Inter (body) / JetBrains Mono (data), signature interactions (card-fill hover, CTA inversion, brand selection/scrollbar, brand-glow shadow). | Rendered UI matches the reference boards wearing brand tokens | component tests + visual review |
| REQ-UI-03 | Every component render perfectly in **both dark and light themes**. | Theme-parity tests pass for each component | vitest theme-parity suite |
| REQ-UI-04 | Controls be keyboard-operable, labeled and ARIA-correct (WCAG 2.1 AA direction). | a11y assertions in component tests | vitest a11y tests |
| REQ-UI-05 | The console ship a Settings area: Profile, Language, Theme (dark/light/system), Password change, tenant info (read-only). | Settings reachable from app chrome and functional | `tests/test_inertia.py` + console tests |

### 3.3 Quality gates

| ID | Requirement (SHALL) | Verification |
|---|---|---|
| REQ-QUAL-01 | Every change keep the Python gates green: `ruff check`, `black -l 100 --check`, `pyright` (0 errors), `manage.py check`, `makemigrations --check`, full pytest (serialized on the shared DB — wait/retry, never force). | gate commands |
| REQ-QUAL-02 | Every frontend change keep `npm run typecheck`, `npm run test`, `npm run i18n:check` green. | gate commands |
| REQ-QUAL-03 | No hardcoded-string regression: violations per file must never exceed `tests/i18n_literals_baseline.json`; the baseline only shrinks toward zero. | ratchet test |
| REQ-QUAL-04 | No source file exceed **650 lines** (py/ts/vue/html). Oversized files are split into correctly patterned modules (views packages, template partials + static assets, per-domain modules, test modules) — never truncated or padded. | `tests/test_file_limits.py` (hard fail) |

## 4. Conformance

A change conforms when all requirements above are satisfied and the verification methods pass.
A single hardcoded label (REQ-I18N-01) or a single rogue style block (REQ-UI-01) is
**non-conformant**, regardless of size ("it's just one label" is not an exception).

## 5. Design governance (binding on agents)

No agent may invent styles, colors, fonts or string literals. The source of truth chain is:
brand tokens + recipes (design record §2.1–§2.2) → `soma-ui` components → screens. Screens
compose; components style; tokens decide. Violations fail review and the automated gates.

## 6. Traceability

| Decision | Requirements | Enforced by |
|---|---|---|
| DEC-L34 (stack) | all | `soma-console/`, `soma-ui/`, Inertia wiring |
| DEC-L35 (es default, zero hardcoded, governance) | REQ-I18N-01..04, REQ-UI-01..05 | gates + ratchet + tests |
