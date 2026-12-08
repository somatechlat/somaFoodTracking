# ADR-SFT-008 — Client Stack: TypeScript PWA (supersedes ADR-SFT-005)

**ADR ID:** ADR-SFT-008 · **Status:** Accepted · **Date:** 2026-12-08
**Deciders:** Platform Owner (Somatech.dev) · **Supersedes:** `ADR-SFT-005` (Flutter/Dart client stack — superseded)
**Owner decision:** DEC-L24 (`docs/34_OWNER_DECISIONS_AND_SCOPE_FREEZE.md`)
**Related:** `docs/36_MASTER_STACK_DEFINITION.md` (stack of record, L1 = TypeScript), SFT-02, SFT-07 (SomaCommon API)
**Normative:** ISO/IEC/IEEE 42010:2011 (architecture decision), ISO 9001:2015 §7.5 (change control)

## Context

ADR-SFT-005 (2026-12-04) chose Flutter/Dart as the single client codebase (historical — superseded).
On 2026-12-08 the owner ruled (DEC-L24) to migrate the client platform to **TypeScript**. The decisive driver is
the POS and sensor hardware ecosystem our clients must integrate with: **Epson ePOS JS SDK,
ESC/POS receipt printing, WebSerial/WebUSB device access, MQTT.js/serialport** — all
TypeScript-first. A Dart client would need a bridge for every hardware integration; a
TypeScript PWA gets the vendor SDKs natively. The Django 5.2 backend and SomaCommon API are
unchanged; this is a **client-only** decision.

## Decision

1. **TypeScript client platform — `soma-ts/` npm-workspaces monorepo**:
   - `packages/api-client` — typed SomaCommon API client
   - `packages/sync` — offline capture: IndexedDB outbox of queued events with stable
     `Idempotency-Key`
   - `packages/branding` — personalization-as-data (continuation of ADR-SFT-005 §2.2:
     `portal.BrandingConfig` → `GET /api/v1/config/branding`), consumed as tokens + CSS variables
   - `apps/web` — **React 18 + Vite PWA** (screens: Home / Capture / Scan / Journey)
2. **PWA-first.** The PWA is the delivered surface on :8080
   (`deploy/Dockerfile.web`: node build → nginx static; `scripts/serve_web.py` serves
   `soma-ts/apps/web/dist` in dev). Native **iOS/Android/desktop exports return later from the
   same TypeScript base** — one codebase, no per-platform forks.
3. **Quality gates (CI-run):** Node 22, `tsc` typecheck + eslint as hard gates, **vitest (35
   tests)**, workspace build. The Dart parity cases were ported test-first; none were dropped.

## Consequences

- `somaflutter/` deleted; `scripts/serve_flutter_web.py` deleted (replaced by
  `scripts/serve_web.py`). No new Dart code.
- Dependencies are declared through npm and locked in `soma-ts/package-lock.json` (see NOTICE).
- ADR-SFT-005 is **superseded**, not rewritten: its text stands as the historical record of the
  2026-12-04 decision (see the status block at its top).
- Rationale of record: DEC-L24 in `docs/34_OWNER_DECISIONS_AND_SCOPE_FREEZE.md`.
