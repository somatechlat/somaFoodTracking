# AGENTS.md — binding rules for every agent in this repository

**In force 2026-12-09.** Violating any rule below fails review and/or CI. There are no exceptions
for size ("it's just one label" is not an excuse).

## 0. Identity (do not "fix" this)

Code is produced by **Xiaomi MiMo (MiMo Code)** agents. **OpenCode** is the open-source agent
**harness/CLI shell** — tooling, **not OpenAI, not a model**. No external LLM APIs are used.
Paths containing `opencode/` are harness paths. Never rewrite this section.

## 1. Read before you write code

1. `docs/38_UI_UX_AND_I18N_STANDARD.md` — **normative standard** (strings + design).
2. `docs/plans/2026-12-09-FRONTEND-STACK-DESIGN.md` — approved design record (§2.1 boards,
   §2.2 brand tokens AUTHORITATIVE, §2.3 language policy, §2.5 governance).
3. `docs/34_OWNER_DECISIONS_AND_SCOPE_FREEZE.md` — owner decisions (DEC-L1…DEC-L35).
4. `docs/plans/a2a/` — coordination: CLAIMS (fences), LEDGER (commit log), INBOX/OUTBOX.

## 2. Strings — ZERO hardcoded (REQ-I18N-01)

Every label, title, placeholder, hint, message, button, error and empty state lives **only** in
a centralized catalog: Django gettext `locale/{en,es}/LC_MESSAGES/django.po` or frontend
`src/i18n/{en,es}.json`. Components/templates reference keys — never inline literals.
**Default language: Español (Latinoamérica)**; English is secondary. Dates/numbers/currency via
`Intl`/locale formats (`es-EC`).
Enforcement: `scripts/check_i18n_literals.py` + `tests/test_no_hardcoded_strings.py` ratchet
(baseline `tests/i18n_literals_baseline.json` only shrinks; target zero) + `npm run i18n:check`.

## 3. Design — centralized, no invention (REQ-UI-01…05)

All UI is composed **exclusively** from `soma-ui` components and tokens. No one-off CSS, no
ad-hoc colors, no foreign widget styles. New visual needs → extend `soma-ui` (with tests), do
not style around it. Brand tokens (`#FF4D00`, Geist/Inter/JetBrains Mono, card-fill hover, CTA
inversion, brand-glow) are authoritative. **Both dark and light themes must be perfect** for
every component. Accessibility is mandatory (keyboard, labels, ARIA).

## 4. Quality gates (REQ-QUAL-01…04)

Before reporting done: `ruff check` · `black -l 100 --check` · `pyright` 0 errors ·
`manage.py check` · `makemigrations --check` · full pytest green · `npm run typecheck` ·
`npm run test` · `npm run i18n:check`. Shared test DB: serialize (wait/retry), **never force**.
**File size law (REQ-QUAL-04): no source file may exceed 650 lines** (py/ts/vue/html). Files
that grow past the cap are split into correctly patterned modules (views/ packages, partials
+ static assets, per-domain modules, test modules by class) — never truncated, never padded,
never left oversized. Enforced by `tests/test_file_limits.py`.

## 5. Engineering rules

- Real code only: **no stubs, no TODOs, no fakes, no mocks pretending to work**. Tests must be
  non-vacuous. Code/comments in English; UI strings via catalogs (§2).
- TDD where practical. Honest behavior over cosmetic success (hidden-not-disabled, real errors).

## 6. Git & attribution

Commits are authored **only** as `somaplanet <cannachaincosta@gmail.com>`. **Never** add
Claude/OpenCode/AI attribution, Co-Authored-By trailers or generated-with notices.

## 7. Multi-agent coordination (A2A)

Claim your fence in `docs/plans/a2a/CLAIMS.md` before large edits; respect ACTIVE claims of
others; append (never edit/delete) LEDGER entries; use INBOX/OUTBOX for messages. `voyant/` is
off-limits (owned by another agent). `soma-ui/` is agent A's fence; agents compose it, never
fork it.
