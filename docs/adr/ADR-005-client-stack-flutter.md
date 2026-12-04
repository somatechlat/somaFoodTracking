# ADR-SFT-005 — Client Stack: One Flutter Codebase + Personalization as Data

**Document ID:** ADR-SFT-005 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Accepted (operator confirmed 2026-12-04) · **Decider:** Platform Owner
**Related:** SFT-03 §2/§3, ADR-SFT-004, FR-SFT-11..16/39/45, SFT-07 (SomaCommon API)

---

## 1. Context

The platform needs **Android and iOS apps** (plus web) with the requirement that all
personalization (branding, tenant look & feel, feature sets) is **one single code/config
source deployed to every platform**. The backend is already a single contract: SomaCommon API
(Django 5 LTS + DRF). The client question: how to serve every platform from one codebase
without per-platform personalization forks.

## 2. Decision

1. **Flutter 3.x — one Dart codebase** (`somaflutter/`) builds Android, iOS, Web and Desktop
   artifacts. No per-platform UI forks; a single design system and feature-module set.
2. **Personalization is data, not code** (mirrors the crop-as-data rule FR-SFT-07): tenant
   branding — app name, logo, color tokens, typography, locales, feature flags — lives in
   Django (`portal.BrandingConfig`) and is served by `GET /api/v1/config/branding`.
   The Flutter theme engine maps the tokens to `ThemeData`; the web portal maps the same JSON
   to CSS variables. Changing branding for a tenant updates **every platform at runtime**,
   with zero recompilation.
3. **Role-based single app**: one binary per store, personalized per tenant and role
   (consumer / field operator / logistics / auditor). Feature modules are gated by the
   tenant's feature flags + user role.
4. **The consumer TrustQR journey stays web-first** (responsive page from Django, QR scan opens
   a URL — no install required, FR-SFT-11..16). The Flutter app adds operator power:
   offline capture, camera/QR workflows, push notifications.
5. **API binding is contract-generated**: Dart models/clients are produced from the OpenAPI
   schema (`drf-spectacular`, SFT-07 §8); contract tests keep app and backend in lockstep.

## 3. Stack Detail (confirmed 2026-12-04)

| Concern | Choice |
|---|---|
| Framework | Flutter 3.x (stable), Dart 3.x |
| State | Riverpod (`flutter_riverpod`) |
| Routing | `go_router` (deep links for QR/digital-link routes) |
| Networking | `http` + generated OpenAPI models; bearer/API-key auth per SEC-SFT-02 |
| Offline | local store + sync queue with `Idempotency-Key` (matches API contract, SFT-07 §2) |
| QR | `mobile_scanner`; GS1 Digital Link resolution routes to journey screens |
| l10n | `intl` + ARB files; locales driven by branding config |
| Delivery | CI → Play Console (AAB) + TestFlight (IPA) + web artifact; tenant flavors via branding |

## 4. Alternatives Considered

| Option | Why rejected |
|---|---|
| React Native / Expo | Two rendering paths per platform; weaker web/desktop unification; JS/TS stack disjoint from platform |
| Kotlin Multiplatform | Native feel, but web/desktop incomplete — per-platform work creeps back |
| PWA only | No store presence; limited offline camera/push — does not satisfy "Android and iOS apps" |
| Per-platform native UIs | Directly violates the one-code requirement |

## 5. Consequences

- Positive: one UI codebase, one design system; personalization changes ship as **data**
  (instant, tenant-scoped); white-label tenants (e.g. CANNACHAIN overlay tenant) are
  configuration, not forks.
- Negative: Flutter binary size > native minimal apps; Dart is a second language in the
  repo (kept strictly at the client edge; domain logic stays in Django).
- Guardrails: the Flutter app speaks **only** SomaCommon API (never Odoo/ledger directly —
  ADR-SFT-003 boundary holds); branding payloads are public data only (redaction rules
  FR-SFT-16 apply to everything else).
