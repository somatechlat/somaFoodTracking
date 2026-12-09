# SPDX-License-Identifier: Apache-2.0
# 34 — Owner Decisions & Scope Freeze: Complete Project Decision Log

**Document ID:** SFT-34 · **Version:** 1.5 · **Date:** 2026-12-08
**Author:** SomaFoodTracking project team · **Owner:** Platform Owner (project owner)
**Status:** FROZEN / APPROVED — scope freeze v1.x (owner approval 2026-12-08, §8) ·
**Review cycle:** on any owner ruling that supersedes a DEC-L row (append-only, never rewrite)
**Normative:** ISO 9001:2015 §7.5 (controlled documents) · ISO/IEC/IEEE 29148:2018 ·
ISO 22000:2018 §8.5/§8.9 · ISO 27001:2022 Annex A (evidence integrity) ·
ISO 31000:2018 (open-risk tracking)
**Related:** `docs/30_ARCHITECTURE_AND_RESILIENCE.md` (SFT-30, locked stack) ·
`docs/31_INDUSTRY_CAPABILITY_MATRIX.md` (SFT-31, vertical scope + DEC register) ·
`docs/32_SOMAFOODTRACKING_SPEC.md` (SFT-32, agriculture product spec) ·
`docs/33_SOMAPOS_SPEC.md` (SFT-33, farm-gate POS product spec) ·
`docs/35` (reserved — work registration board, not yet issued) ·
`docs/00_QUALITY_MANUAL.md` (SFT-00, document register + change control) ·
`docs/plans/a2a/{CLAIMS,INBOX,OUTBOX,LEDGER}.md` (cross-agent coordination channel)

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 1.8 | 2026-12-09 | SomaFoodTracking project team | **DEC-L35 appended: UI/UX & i18n standard is binding law.** Every user-visible string centralized in catalogs — ZERO hardcoded values in code (automated ratchet gate); default language **Español (Latinoamérica)**, English secondary; design fully centralized in `soma-ui` (no agent may invent styles — brand tokens from yachaq.ai + somatech.dev merged with the owner's reference boards); both themes must be perfect; Settings screen in the console. Issued as the normative standard SFT-38 (`docs/38_UI_UX_AND_I18N_STANDARD.md`) + `AGENTS.md` agent rules digest || 1.7 | 2026-12-09 | SomaFoodTracking project team | **DEC-L34 appended: frontend stack rebuild (owner-approved design, SFT-38).** Presentation layer rebuilds on Vue 3 + Vite + Inertia over Django (auth, RBAC matrix gates and audit stay server-side), one shared `soma-ui` design system, EN/ES i18n day one (vue-i18n + gettext), PWA first then Capacitor/Tauri stores. Tooling identity recorded so no agent confuses it: code by Xiaomi MiMo (MiMo Code); OpenCode is the open-source agent harness — not OpenAI; no external LLM APIs || 1.6 | 2026-12-09 | SomaFoodTracking project team | **DEC-L32 + DEC-L33 appended; FoodTraze fully removed from the codebase.** DEC-L32 repository topology (one repository per product): `somanetworkCore` (kernel), `SomaFoodTracking` (food module), `somaLogistics` + `SomaPos` (module repos — created and documented in the RFPs, SFT-14/SFT-24); phased extraction per `somanetworkCore/docs/EXTRACTION-PLAN.md` (Phase 2 = `soma-kernel` package at SomaLogistics kickoff). DEC-L33 nothing preserved from FoodTraze: vendored stacks, `traze` chaincode adapter, peer CLI wrapper, Merkle batch helper and live-network tests deleted (OI-04 — upstream has no LICENSE); ADR-SFT-002 superseded; ledger anchoring = ADR-SFT-001 Track A baseline (`baseline:` markers). Also completed R-1 UI honesty on the land/map screen (write affordances hidden for non-admins — hidden, never shown-disabled) and aligned area-write test personas to the matrix || 1.5 | 2026-12-08 | SomaFoodTracking project team | **Four owner decisions appended to the register (DEC-L28…DEC-L31) + platform model issued as SFT-37 + ADR-SFT-009.** DEC-L28 AI chat memory model (chat is the agent's only memory — one persistent session per tenant+user, explicit clear only, honest `closed_remote_pending`; implementation landed 2026-12-08, previously recorded in the A2A ledger only — now in the register for completeness). DEC-L29 kernel/module partition: **SomaNetworkCore** kernel vs module products (SomaFoodTracking = a module), two consoles, login routed by principal, SYS ADMIN performs `platform.*` actions only. DEC-L30 module catalog + `Tenant × Module` assignment rows + modules-first wizard order (modules before per-module configuration, users last). DEC-L31 global Roles & Profiles catalog (SYS ADMIN-managed, fixed permission vocabulary) + the normative role × menu × action access matrix incl. R-1 area registration tenant-admin-only, R-2 farm creation as a tenant-admin guided wizard, R-3 no tenant-record writes for SYS ADMIN, R-4 default deny; deny-by-default enforcement at view/command layer, menus derived (hidden, never shown-disabled). Normative model: `docs/37_SOMANETWORKCORE_AND_MODULE_PLATFORM.md`; decision record: `docs/adr/ADR-SFT-009-network-core-module-platform.md`; SpiceDB deployment tracked as OI-13 (code enforcement until then) |
| 1.4 | 2026-12-08 | SomaFoodTracking project team | **§6 rows 7/8/9 CLOSED — WS-PROD wizard/provisioning wave (gaps 7/8/9).** (7) DEC-L5 credential-delivery wording now lives in code + operator UI: real SMTP seam `SOMA_SMTP_*` (`apps/core/mailer.py` — sent / console fallback / fail-closed failure, never faked; credential never in the audit trail) surfaced in the SYS ADMIN wizard users step, the provisioning report and the `provision_company` CLI. (8) DEC-L6 "everything editable after creation" implemented + tested: the wizard reopens with CURRENT values and re-provisions idempotently (multi-crop soft-remove/reactivate, license add/remove, feature toggles as audited settings changes, history never retro-deleted — `apps/core/provisioning.py`, `apps/farm/wizard.py`, `tests/test_wizard_flows.py`, `tests/test_provision_company.py`). (9) DEC-L22 CANNACHAIN S.A.S. RUC 1793125212001 now stated in the wave's real-tenant fixtures (provisioned as a real multi-crop tenant through the same domain engine). Also landed in the wave: AM 003-2025 seven-license catalog + capability gate matrix as DATA (`apps/directory/license_catalog.py` + seeded rows, gate enforced at the command layer, audited refusals, license refs on gated events), multi-crop process packs incl. cannabis (can_*) + hemp (hmp_*) chains and configurable per-segment THC thresholds (strict `value < limit`, Ecuador ≤ 1.0 cap) |
| 1.0 | 2026-12-08 | SomaFoodTracking project team | Initial issue — the authoritative, complete record of every owner ruling of the project conversation: decision register DEC-L1…DEC-L24 (reality rule, no dead-end forms, TDD + quality gates, Odoo/Soma truth split, multi-company by RUC, tenant wizard order, multi-vertical tenants, SomaNetworkCore kernel + vertical products, enterprise-scale rules, locked stack, failsafe/replication, SOMA MARKET, membership monetization (hybrid — DEC-16), restaurants/logistics economics, soma.lat network model, Yachaq AI, Voyant predictions, 28-vertical SRI catalog, multi-agent execution, documentation-first process, scope freeze 2026-12-08, first real targets, open-items register, client platform migration to TypeScript); documented-rulings mapping (§4); cross-reference map (§5); honest-gaps register (§6); open-items register (§7); ISO approval block (§8) |
| 1.1 | 2026-12-08 | SomaFoodTracking project team | **Three new owner decisions (DEC-L25…DEC-L27) appended to the register.** DEC-L25 API framework policy (DRF + drf-spectacular kept for existing console/portal/interop APIs; Django Ninja for the new SomaNetworkCore public API + Yachaq AI tool boundary; OpenAPI → TypeScript codegen via openapi-typescript into soma-ts; one auth stack). DEC-L26 Rust seam policy (Rust as a scalpel: hash-chain/Merkle verification engine behind PyO3/maturin with conformance tests, measured Kafka hot paths, edge firmware; Fabric chaincode is Go/TS; everything else Python/TypeScript). DEC-L27 algorithms live in Voyant (all algorithms — pricing, proximity/matching, demand/price prediction, economic-equilibrium calibration, sensor aggregation — managed in Voyant as versioned artifacts; SomaNetworkCore consumes and enforces, records applied rate version on every transaction; governance values never touched by Voyant; last-published-version fallback; "Voyant computes · Soma decides & records · Odoo charges · Fabric proves"). §4 mapping extended; §6 honest-gaps register annotated: gaps 1–13 marked **closure in flight** via the concurrent `docs/31` re-land (v1.3–v1.8 content) and `docs/35_MODULE_WORK_REGISTRATION.md` |
| 1.3 | 2026-12-08 | SomaFoodTracking project team | **§6 gap register re-verified against disk (evidence-based closure).** After the SFT-31 v1.8 re-land, SFT-35 creation, the OI-12 sweep and the SFT-31 micro-sweep (5 stale Flutter mentions → TypeScript): gaps 1–6, 10, 13 CLOSED with on-disk evidence; gaps 7, 8, 9, 11 remain OPEN (closure expected with WS-PROD wizard wave and WS-CORE quality/CI); gap 12 = genuinely open DEC-L23 questions tracked in §7. Honest history note: an earlier agent report claiming SFT-31 at "v1.7 / 3,774 lines" was a false overclaim — disk was at v1.3; verified before and after every write since |
| 1.2 | 2026-12-08 | SomaFoodTracking project team | **OI-12 closed — Flutter/Dart → TypeScript docs sweep (DEC-L24).** Every stale "Flutter/Dart" client reference in the issued doc set corrected to the TypeScript reality (`soma-ts/` npm-workspaces monorepo: packages/api-client, packages/sync, packages/branding, apps/web = React 18 + Vite PWA; `somaflutter/` deleted; `scripts/serve_web.py` serves `soma-ts/apps/web/dist`; native exports later from the TS base per DEC-L24). Files swept: README.md, NOTICE (TypeScript/npm dependencies → `soma-ts/package-lock.json`), `docs/adr/ADR-005-client-stack-flutter.md` (prominent SUPERSEDED block — history preserved, not rewritten) + new successor `docs/adr/ADR-SFT-008-client-stack-typescript.md`, docs 00/02/04/12/14/15/20/28/30/32 (docs/15 = dated review: Flutter findings marked historical), `docs/plans/2026-12-05-MASTER-REMEDIATION-PLAN.md`, `docs/plans/2026-12-07-agri-software-benchmark.md`, `docs/plans/2026-12-07-openagri-integration-plan.md`, `docs/plans/2026-12-08-cannabis-software-benchmark.md`. **Deferred: `docs/31`** (concurrent writer mid-re-land v1.3→v1.8; 5 stale mentions pending a follow-up micro-sweep). The pending SFT-30 §1/§3.1.5 "Flutter tier" edits referenced by DEC-L10/DEC-L24 are now applied; §6 gap 13 resolved |

---

## 1. Purpose & scope

This controlled document is the **authoritative decision log** of the project conversation with
the project owner. Every ruling the owner issued is recorded here as a numbered row
(DEC-L1…DEC-L24), together with its date, its status, and where — if anywhere — it is already
documented in the issued doc set. Where a ruling exists **only** in this log, this log **is**
its documentation of record (§6 marks these honestly).

Normative force (as of the scope freeze, 2026-12-08):

1. **Scope is FROZEN / APPROVED.** The owner approved the scope register and its documented
   defaults on 2026-12-08, including DEC-16 (hybrid membership monetization). Approval block:
   §8.
2. **Documented defaults are LIVE.** A DEC row with an open detail is **not** blocking: the
   approved default is active, the unknown is tracked in §7, and it is resolved post-freeze
   without reopening scope.
3. **Coding is unfrozen** for DEC-independent, spec-complete workstreams, and the Odoo write
   path (`apps/odoo_bridge`) is approved to land (DEC-L21).
4. **Append-only.** Superseding a row means adding a dated amendment, never editing history.

**Exclusions:** this document is not tax or legal advice. Every fiscal or legal statement
elsewhere in the doc set remains ⏳ pending specialist confirmation (SFT-31 §1.5).

**Status legend:** ✅ owner-ruled (approved, active) · ✅/⏳ owner-ruled with open details
(default active, detail tracked post-freeze) · 📋 spec-only / open question · ⛔ external block.

---

## 2. How to read the register

Columns: **ID** (DEC-L sequence, chronological within 2026-12-08) · **Date** · **Owner decision**
(the ruling, in the owner's terms) · **Status** · **Where documented** (issued doc + section,
or "this log (SFT-34)" when no other doc carries it yet — see the honest-gaps register, §6).

---

## 3. Decision register (DEC-L1 … DEC-L35)

| ID | Date | Owner decision | Status | Where documented |
|---|---|---|---|---|
| DEC-L1 | 2026-12-08 | **Reality rule.** Real data and real APIs only — no mocks, stubs, fakes or TODOs in product code; synthetic data only in tests; the live database holds real data only (CADENA PEÑA is the live reference farm). | ✅ owner-ruled, enforced | SFT-28 `docs/28_FEATURES_TO_IMPLEMENT.md` (D7; "No mocks/fakes/shims/TODOs"; FARM-4) · SFT-02 §C8 rules ("real data only, no mocks/fakes") · `docs/plans/a2a/LEDGER.md` (live-DB reality purge + hash-chain guard) · SFT-32 §7 |
| DEC-L2 | 2026-12-08 | **No dead-end forms.** Every field that references a master record lets the user create/edit that master via the REAL registry screen, and the round trip preserves what the user already typed. Implemented and deployed. | ✅ owner-ruled, implemented | Implementation commit "feat(farm): no dead-end forms — create/edit master data in flow, round trip preserved" · SFT-32 §7 (no-dead-end detours contract) · `docs/plans/a2a/LEDGER.md` |
| DEC-L3 | 2026-12-08 | **Engineering law.** TDD (test-first) plus 5 quality gates on every wave — ruff, black, pyright, manage.py check, makemigrations --check — and the full suite after every wave. Commits under the project identity with **no AI attribution of any kind**. English only in code and docs. Apache-2.0 licensing. | ✅ owner-ruled, enforced | SFT-28 D7 (TDD, English only, Apache-2.0) · SFT-00 §6 change control · SFT-11 test strategy · `docs/plans/a2a/LEDGER.md` (gate runs per wave: ruff + black -l 100 + pyright 0 + check + makemigrations --check) · the no-AI-attribution rule is recorded here (SFT-34) |
| DEC-L4 | 2026-12-08 | **Truth split (unbreakable).** Odoo = source of truth for company identity, finance and SRI taxes. Soma = source of truth for process and chain-of-truth. The RUC boundary is unbreakable: every call carries db + company_id + tenant. | ✅ owner-ruled, enforced | SFT-04 `docs/04_INTEGRATION_ODOO_BRIDGE.md` · `docs/integration/ODOO_FINANCE_POS_CONTRACT.md` (SOMA-INT-ODOO-001) · SFT-28 D1–D10 · ADR-SFT-007 |
| DEC-L5 | 2026-12-08 | **Multi-company on Odoo.** SYS ADMIN creates companies by RUC — live SRI/Odoo lookup, create-or-link in Odoo, `erp_ref` anchored — then creates users. Credentials are sent by email (SMTP pending; console fallback until SMTP lands). | ✅/⏳ owner-ruled (SMTP open) | SFT-31 §2 (SYS ADMIN multi-company, provisioning rows) + DEC-6/DEC-7 · live SRI RUC lookup implemented (`apps/directory/sri.py`, LEDGER 2026-12-08) · credential delivery by email with console fallback is recorded here (SFT-34); SFT-31 §2 carries it as ⏳ |
| DEC-L6 | 2026-12-08 | **Tenant wizard order.** Industry selection FIRST (multi-industry platform), then industry details (agriculture: multi-crop select; cannabis: license types per AM 003-2025 — exactly 7, **no transport license exists**), then modules AND features enable/disable (POS, logistics, labs, cannabis, market), then users. **Everything is editable after creation.** | ✅ owner-ruled | SFT-31 §1.6 (wizard order: RUC → primary vertical → secondaries → module derivation → users) + §8 (AM 003-2025 license gates) + §1.6 line on post-creation edits (audited settings changes) · SFT-32 §4 feature-toggle matrix · the modules+features granularity and the "everything editable" guarantee are recorded here (SFT-34) |
| DEC-L7 | 2026-12-08 | **Multi-vertical tenants.** One company can run several verticals at once (e.g. farm + restaurant): one registration, multi-role users (farm/worker/buyer/driver). | ✅ owner-ruled | SFT-31 §1.6 (multi-vertical tenant model) + DEC-4/DEC-21 |
| DEC-L8 | 2026-12-08 | **Kernel vs products.** SomaNetworkCore = the generic kernel (identity, membership/billing + dynamic economic engine, master data, events, evidence, audit, AI agent API). Vertical products run ON it: SomaFoodTracking (agriculture), SomaRestaurantManager, SomaLogistics, SomaHotelManager, SomaRetailPOS, SomaMarketplace, etc. **Zero vertical logic in the core — extension points only.** Core extraction as its own package from Phase 2 (approved default). | ✅/⏳ owner-ruled (core-package extraction ⏳) | SFT-32 §2 (SomaNetworkCore kernel services, "generic, vertical-blind", shared never forked) · SFT-31 §3 (cross-vertical reuse: generic engines vs vertical plugins) · the full product-name list and "core as own package from Phase 2" are recorded here (SFT-34); SFT-31 §10 Phase 2 to carry the work item in a later docs sweep |
| DEC-L9 | 2026-12-08 | **Enterprise scale by configuration.** Built for millions of users on limited resources and one machine: scale is **deployment configuration only, never a rewrite**. Statelessness, async processing via Kafka, config-over-code, partition-ready event log. | ✅ owner-ruled | SFT-30 §1 ("the stack is identical on a developer laptop and in production; only deployment configuration differs") + §3.1 ("promoting to production changes deployment configuration only — zero code change") + §3.1.5 (stateless replicas) + §4 (event-sourced write path) |
| DEC-L10 | 2026-12-08 | **Stack locked.** Apache Kafka (event/transaction backbone, transactional outbox, tenant/RUC partitions) · MinIO (WORM evidence + vectors) · HashiCorp Vault (secrets; `secrets.json` dev-only) · PostgreSQL · SpiceDB (authorization — also used by Voyant) · FoodTraze / Hyperledger Fabric (NOTARY for tamper-proofing — adopted, never a self-built blockchain) · Odoo 18 Ecuador + MCP gateway · Django 5 + client platform (Flutter — **superseded by DEC-L24: TypeScript**) · Voyant = THE sensor-data platform of record (ALL sensor data consumed/saved/calculated there; SFT keeps only registry + metric catalog + thresholds) · Redis DEMOTED (cache only, droppable). | ✅ owner-ruled (client tier amended by DEC-L24) | SFT-30 §1 (locked stack table: Kafka, MinIO, Vault, PostgreSQL, Fabric notary, Odoo 18 + MCP, Django 5, Voyant, Redis demoted) + §5 (Voyant division of capacity) + §7 (non-goals: no self-built blockchain, Redis droppable) · SpiceDB: SFT-30 §5.3 · Flutter line in SFT-30 superseded — §1/§3.1.5 updated to the TypeScript client in the OI-12 docs sweep (✅ 2026-12-08) |
| DEC-L11 | 2026-12-08 | **Failsafe & replication per component** (dev vs production): Kafka RF 3 / min.insync.replicas 2, PostgreSQL sync standby, MinIO erasure coding EC:4, Vault Raft, DLQ handling, idempotency, circuit breakers, restore tests, failure drills. | ✅ owner-ruled (targets ⏳ until first production deployment) | SFT-30 §3 (per-component strategies §3.1, cross-cutting patterns §3.2, honest degradation §3.3, backup discipline §3.4, RPO/RTO §3.5, failure drills §3.6) |
| DEC-L12 | 2026-12-08 | **SOMA MARKET.** Restaurants, retail and distributors buy inventory from active farms: network catalog; sourcing by proximity (real GPS) / quality (grades + labs) / price; purchase → dispatch → receipt into buyer inventory/POS; **traceability crosses tenants** (farm-to-plate; a recall spans both tenants); money never moves inside Soma — Odoo issues the invoices. | ✅ owner-ruled | SFT-31 §5 (Soma Market: §5.2 catalog, §5.3 sourcing/matching, §5.4 purchase flow, §5.5 cross-tenant traceability) + DEC-17 (money never moves inside SMT) · SFT-33 §10 (SomaMarketplace interaction, Phase 3.5) |
| DEC-L13 | 2026-12-08 | **Membership monetization — THE MEMBER PAYS (never Soma).** Hybrid model per member: fixed fee (e.g. USD 500/year) OR % commission on that member's sales — switchable and versioned. **Commission FLOORS are the only hard-coded values**; everything else is AI-calibrated toward FINANCIAL EQUILIBRIUM (dynamic economic engine: farm gate · packing · quality · transport · logistics · platform cut · buyer price). Soma is ALSO a first-class supplier to the network (seeds, JADAM inputs, onboarding kits) — governance ruling on platform-as-vendor fairness remains open (§7). | ✅/⏳ owner-ruled (equilibrium parameters + platform-as-vendor governance ⏳) | SFT-31 §9 **DEC-16** (owner ruling 2026-12-08: hybrid — per-member fixed fee OR %-of-sales; the fee model is set by the owner) · economic-engine seam: SFT-32 §2.1 ("Membership & billing + dynamic economic engine") · SFT-33 §9/§10 (fees/settlement via the kernel, ⏳ DEC-16) · the "member pays, never Soma", floors-only hard-coding, equilibrium parameterization and platform-as-vendor model are recorded here (SFT-34) |
| DEC-L14 | 2026-12-08 | **Restaurant & logistics economics.** Restaurants: spot purchases are dynamic. Farm SPONSORSHIP is a deliberate fixed-price annual contract exception — guaranteed supply, the farm's story on the menu, 3-month trial. Logistics: drivers and transport companies are members paid per box / task / route, with dynamic fees and **floors protecting worker minimum pay** (constitutional promise). | ✅ owner-ruled | This log (SFT-34) — **not yet carried in any issued doc** (honest gap §6); nearest coverage: SFT-31 §4.18 (restaurant) and §4.16 (transport & logistics), which specify the verticals but not these economic rulings |
| DEC-L15 | 2026-12-08 | **Network model (soma.lat).** Two-crop model: medicinal cannabis finances fresh food; permaculture orientation. Radical money transparency: a public, anonymous, unchangeable ledger (hash chain + Fabric) — example split 15% platform / 85% chain is **ILLUSTRATIVE ONLY**, the engine calculates the real split. Multi-approval governance for important payments. Food stamps ("sellos de comida" — 1 stamp = 1 SOMA product; legal/fiscal treatment 📋 open). Seed bank per farm (registry with origin + year). Work marketplace (proximity / trade / earned trust). Yachaq AI assistant (24/7, photo diagnosis, nearest-input sourcing, WhatsApp). Constitutional promises: of-all-for-all, knowledge free, land for growing. | ✅/⏳ owner-ruled (food-stamp legal/fiscal treatment 📋; several elements spec-pending) | Hash chain + Fabric anchoring: SFT-30 §2/§4 + ADR-001 · Yachaq AI: ADR-SFT-006 + SFT-32 §7.4 · everything else in this row (two-crop model, public transparency ledger + illustrative split, multi-approval payments, food stamps, seed bank, work marketplace, constitutional promises) is recorded here (SFT-34) — honest gap §6 |
| DEC-L16 | 2026-12-08 | **Yachaq AI always-on in every tenant.** Tool-calling API over core services; permissions enforced **at the tool boundary as the asking human** (SpiceDB); full audit; RAG over MinIO vectors; a tool-registry convention so every module can expose its own agent tools. | ✅ owner-ruled | ADR-SFT-006 (SOMA AI agent, Agent Zero) · SFT-32 §2.1 (AI agent API: permission-bound read + act, audited) + §7.4 (Yachaq touchpoints) · SFT-30 §5.3 (RBAC via SpiceDB) + §1 (MinIO vectors) · SFT-31 §2 (AI assistant row) · tool-registry convention detail recorded here (SFT-34) |
| DEC-L17 | 2026-12-08 | **Predictions live on Voyant.** PRED-1… prediction modules: yield, harvest windows, irrigation, pest/disease risk, quality, market demand/price → economic engine, delivery time. SFT computes nothing over raw telemetry; it consumes PRED rows read-only. | ✅/⏳ owner-ruled (full PRED-ID catalog ⏳) | SFT-32 §6.4 (PRED rows consumed: forecast, pest/disease risk, irrigation advisory; advisory-with-provenance rule) · SFT-30 §5 (Voyant = ML/prediction home) · the complete PRED-1… list (yield, harvest windows, quality, market demand/price, delivery time) is recorded here (SFT-34) |
| DEC-L18 | 2026-12-08 | **SRI-aligned verticalization.** 28 verticals specified in extreme detail BEFORE code (agriculture is the first implementation). Generic administration core + specialized modular systems. POS specialization per vertical (restaurant kitchen-POS vs cashier-POS etc.). | ✅ owner-ruled | SFT-31 §1.2 (master catalog, 28 verticals) + §4 (specialized matrix per vertical) + §7 (POS specialization matrix) + §10 (roadmap — agriculture Phase 1) |
| DEC-L19 | 2026-12-08 | **Multi-agent execution.** A work registration board: one workstream per module with HARD file-scope fences; A2A claims/ledger/inbox protocol; serialized tests; per-workstream definition of done; many agents work in parallel on different modules. | ✅/⏳ owner-ruled (board not yet issued) | A2A protocol: `docs/plans/a2a/{CLAIMS,INBOX,OUTBOX,LEDGER}.md` (referenced from SFT-00 §3) · **work registration board = `docs/35` (reserved — not yet issued)**; earlier pointer "docs/32" is superseded by renumbering (docs/32 is now the SomaFoodTracking product spec) · serialized-tests + definition-of-done convention recorded here (SFT-34) |
| DEC-L20 | 2026-12-08 | **Documentation-first.** All features of each verticalization are written in ISO-compliant files BEFORE code; specs are deep enough to build screens without questions (screen-by-screen specs for SomaFoodTracking + SomaPos, with human-readable diagrams); all agreements are recorded in ISO docs. | ✅ owner-ruled, satisfied | SFT-32 §3 (SomaFoodTracking screen-by-screen) · SFT-33 §5 (SomaPos screen-by-screen) + §3/§4 (Mermaid + ASCII lifecycle and algorithm diagrams) · SFT-00 §6 (change control) · SFT-31 scope note ("no code is authorized by this document" pre-freeze rule) |
| DEC-L21 | 2026-12-08 | **Scope freeze & approval.** Owner approved the documented defaults and DEC-16 (hybrid) on 2026-12-08. Coding is unfrozen for DEC-independent and spec-complete workstreams. The Odoo write path (`apps/odoo_bridge`) is approved to land. | ✅ owner-ruled (scope freeze v1.x) | This log §8 (approval block) · SFT-31 scope-freeze marking (§11 approval block — applied by the SFT-31 owner in a concurrent docs sweep, ⏳ at the time of this issue) · `apps/odoo_bridge/` (approved write path) · SFT-04 + SOMA-INT-ODOO-001 |
| DEC-L22 | 2026-12-08 | **First real targets in the flow.** CANNACHAIN S.A.S. (RUC 1793125212001) = first cannabis tenant, created through the wizard. CADENA PEÑA (RUC 1713488185001, Adrian) = example member farm in SOMA MARKET. | ✅ owner-ruled | CADENA PEÑA: SFT-28 FARM-4 + `docs/plans/2026-12-07-farm-areas-map-crud-multi-tenant-plan.md` + `docs/plans/a2a/LEDGER.md` (live SRI-verified seed, default farm) · CANNACHAIN S.A.S. + RUC 1793125212001 recorded here (SFT-34); issued docs carry only "CANNACHAIN-style tenant" (ADR-005, SFT-04) — honest gap §6 |
| DEC-L23 | 2026-12-08 | **Open items are tracked, never blocking.** SMTP credentials · AI provider confirmation (AI_API_KEY) · SRI CIIU code verification (cacao ⏳) · food-stamp legal treatment · ICE specifics · platform-as-vendor governance · R-SFT-POS-06 (Odoo payment codes, peer-owned) · FoodTraze chaincode build R-SFT-013 · destruction CTE gap CAN-F3 · G-SEC-05 IdP · 13 labour-law items (Registro Oficial). | ✅/⏳ owner-ruled (all items open, none blocking) | Per-item mapping in §7 of this log; source docs: SFT-24 §R-SFT-POS-06 + SFT-33 §11 · SFT-10 (R-SFT-013) + SFT-28 · SFT-31 §4.1 (CAN-F3) + DEC-15 · SFT-09 + SFT-28 (G-SEC-05) · SFT-27 (Registro Oficial) · SFT-31 §1.1/DEC-9 (cacao) + DEC-3 (ICE) · SFT-09/ADR-SFT-006 (AI_API_KEY) · SMTP, food-stamp legal treatment and platform-as-vendor governance are tracked here only (§7) |
| DEC-L24 | 2026-12-08 | **Client platform migration: Flutter/Dart → TypeScript.** PWA-first (React + Vite, monorepo `soma-ts/`); iOS/Android/desktop exports later from the TS base; `somaflutter/` removed. **Client-only migration** — the Django/Python backend is unchanged. Rationale: POS and sensor hardware ecosystems (Epson ePOS JS SDK, ESC/POS, WebSerial/WebUSB, MQTT.js/serialport) are TypeScript-first. | ✅ owner-ruled (client-only; docs sweep ⏳) | This log (SFT-34) · SFT-30 §1 stack row "App tier — Django 5 ASGI + Flutter" to be updated to the TypeScript client in a later docs sweep (⏳ — noted, not edited here) · DEC-L10 records the supersession |
| DEC-L25 | 2026-12-08 | **API framework policy.** Existing console/portal/interop APIs stay on **DRF + drf-spectacular** — kept deliberately (the 484-test suite proves them; no migration churn). The NEW **SomaNetworkCore public API + Yachaq AI tool boundary** are built with **Django Ninja** (Pydantic schemas = the AI tool JSON schemas). OpenAPI (both) → TypeScript client codegen via `openapi-typescript` into `soma-ts` — **the client is generated from the server contract**. Ninja and DRF coexist in one Django project (separate routers, one auth stack). | ✅ RESOLVED | This log (SFT-34) · `docs/36_MASTER_STACK_DEFINITION.md` (landing concurrently — referenced by name) |
| DEC-L26 | 2026-12-08 | **Rust seam policy.** Rust is a scalpel, never the default. Allowed in: (a) the hash-chain/Merkle **verification engine** (PyO3/maturin wheel behind a Python interface, conformance tests proving Rust == Python reference), (b) **Kafka stream hot paths ONLY when measured**, (c) **edge firmware** (sensor gateways / POS device controllers). Hyperledger Fabric chaincode is **Go/TS — not Rust**. Everything else is Python (server domain, data/ML) or TypeScript (clients, edge). | ✅ RESOLVED | This log (SFT-34) · `docs/36_MASTER_STACK_DEFINITION.md` (landing concurrently — referenced by name) |
| DEC-L27 | 2026-12-08 | **Algorithms live in Voyant (owner).** ALL algorithms — pricing, proximity/matching ranking (real Facility GPS), quality/price matching, demand/price prediction, economic-equilibrium calibration, sensor aggregation — are managed in **Voyant, the calculation platform of record**. Results are published as **VERSIONED artifacts** (version + effective_from); computed once, consumed everywhere (listings, contracts, Odoo invoices, transparency ledger, Yachaq AI). SomaNetworkCore consumes and **ENFORCES**: it records the applied rate version on every transaction, and **governance values (commission floors, accepted prices, fixed sponsorship contracts, plan config) are NEVER touched by Voyant**. If Voyant is down, transactions use the **last published rate version — never invented values**. Governing rule: **"Voyant computes · Soma decides & records · Odoo charges · Fabric proves."** | ✅ RESOLVED | This log (SFT-34) · `docs/36_MASTER_STACK_DEFINITION.md` (landing concurrently — referenced by name) |
| DEC-L28 | 2026-12-08 | **AI chat memory model — "chat is the only memory".** One persistent chat session per **tenant + user** (reused every turn and capability — never a hidden "end chat"), cleared only by the explicit **Clear chat history** action; an honest `closed_remote_pending` state + retry when the remote close fails (never fake a clear); per-visitor cookie (`sft_visitor`) for TrustQR public scans; the agent's long-term memory plugins are disabled for this project so the chat window is the single memory surface. | ✅ owner-ruled, implemented (2026-12-08) | Implementation commit "feat(ai): one persistent chat per tenant+user (DEC-L28) with honest clear" · `docs/plans/a2a/LEDGER.md` (landing log) · recorded here retroactively for register completeness |
| DEC-L29 | 2026-12-08 | **Kernel/module partition: SomaNetworkCore + module products; two consoles; login routed by principal.** The platform kernel is **SomaNetworkCore** (companies, module assignment, Roles & Profiles, provisioning, audit); SomaFoodTracking is a **module** on it (with SomaLogistics, SomaPOS, …). **SYS ADMIN signs in to SomaNetworkCore** and performs `platform.*` actions only — no tenant-record writes (no farms, no areas, no crops, no people); tenant users sign in to their module consoles. One login page, routed by role; "SomaFarm" retired as a console name; zero vertical logic in the kernel. | ✅ owner-ruled, implemented (2026-12-08) | `docs/37_SOMANETWORKCORE_AND_MODULE_PLATFORM.md` §2–§3 (normative) · `docs/adr/ADR-SFT-009-network-core-module-platform.md` · SFT-31 §8 (kernel design basis) |
| DEC-L30 | 2026-12-08 | **Module catalog + `Tenant × Module` assignment + modules-first wizard order.** The answer to "what does this company use?" is a subscription row (`TenantModule`); the module catalog lives in code as the single source of truth (`apps/core/modules.py`); unassigned modules are hidden from the tenant (fail-closed) and assignment is an audited settings change, never re-provisioning. Company wizard order is normative: company data (live SRI) → industry → **modules** → **per-module configuration** → users/profiles → provision. Legacy flat features map into the model: `logistics`/`pos`/`market` become modules; `labs`/`cannabis` stay features inside `food_tracking`. | ✅ owner-ruled, implemented (2026-12-08) | `docs/37_SOMANETWORKCORE_AND_MODULE_PLATFORM.md` §4 (normative) · `docs/adr/ADR-SFT-009` · `apps/core/modules.py` + `apps/core/models.py::TenantModule` |
| DEC-L31 | 2026-12-08 | **Global Roles & Profiles catalog (SYS ADMIN-managed) + normative access matrix.** Profiles = named bundles of permissions from a fixed vocabulary; system profiles seeded from code; custom profiles managed by SYS ADMIN in SomaNetworkCore (DB rows, unknown permission keys refused). Enforcement is **deny-by-default** at the view/command layer; menus/buttons derive from the same matrix and are **hidden, never shown-disabled**. Standing rulings: **R-1 area registration is tenant-admin-only**; **R-2 farm creation is a tenant-admin guided wizard**; **R-3 SYS ADMIN performs no tenant-record writes**; **R-4 default deny**. SpiceDB (SFT-31 §8.3) is the designed enforcement target; until deployed, code enforcement is the enforced reality (never claimed otherwise). | ✅ owner-ruled, implemented (2026-12-08) | `docs/37_SOMANETWORKCORE_AND_MODULE_PLATFORM.md` §5–§7 (the matrix, normative) · `docs/adr/ADR-SFT-009` · `apps/core/access.py` (matrix as DATA, conformance-tested against SFT-37 §6) |
| DEC-L35 | 2026-12-09 | **UI/UX & i18n governance: zero hardcoded strings + es-LA default + centralized design system.** Owner ruled: (a) EVERY label/string must be i18n and centralized in catalogs — no agent may write hardcoded values in code, enforced by an automated gate (`scripts/check_i18n_literals.py` + ratchet `tests/test_no_hardcoded_strings.py`, baseline only shrinks to zero); (b) default language Spanish (Latin American), English secondary; (c) the design merges the owner's reference boards with the yachaq.ai/somatech.dev brand tokens and is law — screens compose `soma-ui` only; (d) both themes must be perfect; (e) standard Settings screen in the dashboard. Issued as SFT-38 normative standard + AGENTS.md. | ✅ owner-ruled (2026-12-09), enforced by gate | `docs/38_UI_UX_AND_I18N_STANDARD.md` (normative) · `AGENTS.md` · `scripts/check_i18n_literals.py` |
| DEC-L34 | 2026-12-09 | **Frontend stack rebuild: Vue 3 + Vite + Inertia over Django + shared design system + EN/ES i18n (SFT-38).** Owner ruled: rebuild the presentation layer in the fastest adequate stack (better than React), web + Android + iOS + desktop in scope, **English + Spanish day one**, simple calm design with better cards/comboboxes/styling/effects, **PWA first — app stores second**. Chosen: Vue 3 + TS + Vite with the Inertia protocol (Django views keep auth, matrix gating, audit — no REST layer), `soma-ui` shared design system (tokens + accessible components), `soma-console` (management UI) + `soma-pwa` (scanner/offline, ports soma-ts then deletes it), Capacitor/Tauri wrap the same builds later. Full design: `docs/plans/2026-12-09-FRONTEND-STACK-DESIGN.md`. | ✅ owner-ruled (2026-12-09), wave dispatched | `docs/plans/2026-12-09-FRONTEND-STACK-DESIGN.md` (SFT-38) |
| DEC-L32 | 2026-12-09 | **Repository topology: one repository per product (phased extraction).** `somanetworkCore` = the platform kernel (companies, `Tenant × Module`, Roles & Profiles, provisioning, audit); `SomaFoodTracking` = the food module; `somaLogistics` (`https://github.com/somatechlat/somaLogistics.git`) and `SomaPos` (`https://github.com/somatechlat/SomaPos.git`) = module repositories, created and documented in the RFPs (SFT-14 · SFT-24). Phase 1: kernel developed in the SomaFoodTracking monorepo, snapshot + contract home in the kernel repo; Phase 2: `soma-kernel` versioned package at SomaLogistics kickoff — modules then depend on the kernel contract only and never import each other (DEC-L29). | ✅ owner-ruled (2026-12-09), Phase 1 landed | `somanetworkCore/docs/EXTRACTION-PLAN.md` (DEC-L32-EXTRACTION) · `docs/37` · ADR-SFT-009 |
| DEC-L33 | 2026-12-09 | **Nothing preserved from FoodTraze — full removal.** The vendored FoodTraze stacks (`foodtraze-network/`, `foodtraze-explorer/`) and every FoodTraze integration point (`traze` chaincode adapter, peer CLI wrapper, Merkle batch helper, live-network tests) were deleted from the codebase. Root cause: **OI-04 — upstream ships no LICENSE** — and Django already owns 100% of the business flows (farms, crops, harvest, KDEs, QR, transfers). ADR-SFT-002 is **SUPERSEDED**. Ledger anchoring continues on ADR-SFT-001 **Track A** (Postgres hash chain, honest `baseline:` markers — `apps/interop/adapters/ledger.py`); Track B (external immutable ledger) is deferred to a self-owned clean-room network if tamper-evidence becomes a requirement — never FoodTraze code. Historical docs keep their FoodTraze references as record of the evaluation. | ✅ owner-ruled (2026-12-09), implemented (2026-12-09) | `docs/adr/ADR-002-reuse-foodtraze.md` §6 (supersession) · `apps/interop/adapters/ledger.py` · `tests/test_ledger_baseline.py` |

---

## 4. Rulings that ARE documented (topic → issued-doc mapping)

Every row below was verified on disk in the issued doc set at the time of this issue.

| Topic (owner ruling) | DEC-L | Issued documentation |
|---|---|---|
| Reality rule (real data, no mocks; live DB real-only) | DEC-L1 | SFT-28 D7 + FARM-4 · SFT-02 §C8 · `docs/plans/a2a/LEDGER.md` · SFT-32 §7 |
| No dead-end forms (round-trip create/edit) | DEC-L2 | SFT-32 §7 · implementation + `docs/plans/a2a/LEDGER.md` |
| TDD + quality gates; English only; Apache-2.0 | DEC-L3 | SFT-28 D7 · SFT-00 §6 · SFT-11 · LEDGER (gate runs per wave) |
| Odoo = company/finance/SRI truth; Soma = process/chain-of-truth; RUC boundary | DEC-L4 | SFT-04 · `docs/integration/ODOO_FINANCE_POS_CONTRACT.md` · SFT-28 D1–D10 · ADR-SFT-007 |
| Multi-company by RUC (create-or-link, `erp_ref`) | DEC-L5 | SFT-31 §2 + DEC-6/DEC-7 · live SRI lookup in `apps/directory/sri.py` (LEDGER) |
| Tenant wizard order (industry first … users) | DEC-L6 | SFT-31 §1.6 + §8 · SFT-32 §4 |
| Multi-vertical tenants (1 primary + 0..N secondaries) | DEC-L7 | SFT-31 §1.6 + DEC-4/DEC-21 |
| SomaNetworkCore kernel (vertical-blind, never forked) | DEC-L8 | SFT-32 §2 · SFT-31 §3 |
| Scale = deployment config only; stateless; Kafka async | DEC-L9 | SFT-30 §1/§3.1/§3.1.5/§4 |
| Locked stack (Kafka · MinIO · Vault · PostgreSQL · SpiceDB · Fabric notary · Odoo 18 + MCP · Django 5 · Voyant SoR · Redis demoted) | DEC-L10 | SFT-30 §1/§5/§7 (client tier = TypeScript, updated in the OI-12 sweep ✅ DEC-L24) |
| Failsafe & replication (RF 3/ISR 2, sync standby, EC:4, Vault Raft, DLQ, idempotency, circuit breakers, restore tests, drills) | DEC-L11 | SFT-30 §3 |
| SOMA MARKET (catalog, sourcing, purchase→dispatch→receipt, cross-tenant traceability, Odoo invoices) | DEC-L12 | SFT-31 §5 + DEC-17 · SFT-33 §10 |
| Membership fees & commission register (DEC-16, hybrid) | DEC-L13 | SFT-31 §9 DEC-16 · economic-engine seam SFT-32 §2.1 · SFT-33 §9/§10 |
| Yachaq AI (permission-bound, audited, RAG) | DEC-L16 | ADR-SFT-006 · SFT-32 §2.1/§7.4 · SFT-30 §5.3/§1 · SFT-31 §2 |
| Predictions on Voyant (PRED rows consumed read-only) | DEC-L17 | SFT-32 §6.4 · SFT-30 §5 |
| 28-vertical SRI catalog; POS specialization | DEC-L18 | SFT-31 §1.2/§4/§7/§10 |
| A2A multi-agent protocol (claims, ledger, inbox/outbox) | DEC-L19 | `docs/plans/a2a/*.md` · SFT-00 §3 (board itself: docs/35 ⏳) |
| Documentation-first; screen-by-screen product specs | DEC-L20 | SFT-32 §3 · SFT-33 §3/§4/§5 · SFT-00 §6 |
| Scope freeze, coding unfrozen, Odoo write path approved | DEC-L21 | This log §8 · SFT-31 §11 (concurrent sweep) · `apps/odoo_bridge/` |
| First real targets (CADENA PEÑA live) | DEC-L22 | SFT-28 FARM-4 · `docs/plans/2026-12-07-farm-areas-map-crud-multi-tenant-plan.md` · LEDGER (CANNACHAIN S.A.S. RUC: this log only) |
| Open items (R-SFT-POS-06, R-SFT-013, CAN-F3, G-SEC-05, cacao CIIU, ICE, Registro Oficial, AI_API_KEY) | DEC-L23 | SFT-24 · SFT-33 §11 · SFT-10 · SFT-28 · SFT-31 §4.1/§1.1/DEC-3/DEC-9/DEC-15 · SFT-09 · SFT-27 · ADR-SFT-006 (per-item detail §7) |
| API framework policy (DRF + drf-spectacular kept; Django Ninja for SomaNetworkCore API + AI tool boundary; openapi-typescript → soma-ts codegen) | DEC-L25 | This log · `docs/36_MASTER_STACK_DEFINITION.md` (landing concurrently — referenced by name) |
| Rust seam policy (verification engine / measured Kafka hot paths / edge firmware only; Fabric chaincode Go/TS) | DEC-L26 | This log · `docs/36_MASTER_STACK_DEFINITION.md` (landing concurrently — referenced by name) |
| Algorithms in Voyant (versioned artifacts; SomaNetworkCore consumes + enforces; governance values untouched; last-published-version fallback; "Voyant computes · Soma decides & records · Odoo charges · Fabric proves") | DEC-L27 | This log · `docs/36_MASTER_STACK_DEFINITION.md` (landing concurrently — referenced by name) |
| AI chat memory model (one persistent chat per tenant+user; explicit clear only; honest closed_remote_pending) | DEC-L28 | This log · implementation commit + `docs/plans/a2a/LEDGER.md` |
| SomaNetworkCore kernel vs module products; two consoles; login routed by principal; SYS ADMIN = platform.* only | DEC-L29 | `docs/37_SOMANETWORKCORE_AND_MODULE_PLATFORM.md` §2–§3 · `docs/adr/ADR-SFT-009` |
| Module catalog + Tenant×Module assignment + modules-first wizard order (modules → per-module config → users) | DEC-L30 | `docs/37_SOMANETWORKCORE_AND_MODULE_PLATFORM.md` §4 · `docs/adr/ADR-SFT-009` · `apps/core/modules.py` |
| Global Roles & Profiles catalog + access matrix (R-1 area=tenant-admin-only, R-2 farm wizard, R-3 no tenant writes for SYS ADMIN, R-4 default deny) | DEC-L31 | `docs/37_SOMANETWORKCORE_AND_MODULE_PLATFORM.md` §5–§7 · `docs/adr/ADR-SFT-009` · `apps/core/access.py` |

---

## 5. Cross-reference map (doc-set consistency check)

Verified at issue time — every solid edge below exists in both directions or by explicit
reference on the named side:

| Edge | State |
|---|---|
| SFT-30 ↔ SFT-31 | ✅ clean — SFT-31 cites SFT-30 (locked substrate: Kafka/MinIO/Fabric) in scope, §5 and §10; SFT-30 §5/§6 maps the trust layers the matrix relies on |
| SFT-30 ↔ SFT-32 | ✅ clean — SFT-32 "Related" names SFT-30; SFT-32 §6 events/evidence/predictions use the SFT-30 contracts (Kafka outbox, MinIO WORM, Voyant PRED) |
| SFT-30 ↔ SFT-33 | ✅ clean — SFT-33 "Related" names SFT-30 |
| SFT-31 ↔ SFT-32 | ✅ clean — SFT-32 "Related" + §1 cite SFT-31 §4.1/§5; SFT-31 scope freeze treats SFT-32 as the agriculture build spec |
| SFT-31 ↔ SFT-33 | ✅ clean — SFT-33 "Related" cites SFT-31 §7 (POS matrix) + §5 (Soma Market) |
| SFT-32 ↔ SFT-33 | ✅ clean — mutual "Related" cross-references (SFT-32 line on `docs/33_SOMAPOS_SPEC.md`; SFT-33 line on `docs/32_SOMAFOODTRACKING_SPEC.md`) |
| SFT-34 ↔ SFT-30 | ✅ — DEC-L9/L10/L11 cite SFT-30 §1/§3/§5/§7; DEC-L24's pending Flutter→TS edit in SFT-30 §1 is done (✅ OI-12 sweep) |
| SFT-34 ↔ SFT-31 | ✅ one-directional by design at issue time — this log cites SFT-31 extensively (§1.6, §5, §7, §8, §9 DEC register). SFT-31's scope-freeze marking + pointer to SFT-34 is being applied by the concurrent SFT-31 docs sweep (⏳ — this log does NOT edit SFT-31) |
| SFT-34 ↔ SFT-32 / SFT-33 | ✅ — DEC-L2/L8/L13/L16/L17/L20 cite both product specs; product specs issued before this log, so their back-reference to SFT-34 is a later-docs-sweep item (⏳) |
| SFT-35 (work registration board) | ⏳ reserved, not yet issued — DEC-L19 points to it; it must reference SFT-30/31/32/33/34 and the A2A channel when issued |
| SFT-00 document register | ⚠ stale — `docs/00_QUALITY_MANUAL.md` §3 register stops at SFT-24 (SFT-25…SFT-34 not listed). Registration of SFT-27…SFT-34 is a later-docs-sweep item (⏳). Not edited here |

---

## 6. Honest gaps (topics of the decision list NOT found in the issued docs)

Recorded here so nothing is lost; each gap is now documented by this log and marked for a
later docs sweep. No claim is made that any of these exists anywhere but this document.

**v1.1 closure note (honest):** gaps 1–13 below are expected to close with the concurrent
`docs/31` re-land (v1.3–v1.8 content: network model, monetization, product naming, PRED
catalog) and `docs/35_MODULE_WORK_REGISTRATION.md`; they are therefore marked
**[closure in flight]** instead of open. At the time of this revision those files are **in
flight, not yet on disk** (`docs/31` is at v1.3; `docs/35` and `docs/36_MASTER_STACK_DEFINITION.md`
are not yet issued — referenced by name only), so closure is **expected, not confirmed**: any
gap whose content does not actually land reverts to open at the next revision of this log. The
new stack rulings DEC-L25…DEC-L27 are documented here and referenced by name to
`docs/36_MASTER_STACK_DEFINITION.md` (landing concurrently).

Closure status re-verified against disk on 2026-12-08 after the SFT-31 v1.8 re-land, the SFT-35
board creation and the OI-12 docs sweep. Each row closed only where grep evidence exists.

 1. ✅ **CLOSED (2026-12-08)** **DEC-L14** — restaurant spot-purchase dynamics, farm sponsorship
    contract exception (fixed annual price, story on menu, 3-month trial), and logistics worker
    pay per box/task/route with floors: now in SFT-31 §6.10 + LOG rows (verified on disk).
 2. ✅ **CLOSED (2026-12-08)** **DEC-L15 network model** — two-crop model, money-transparency
    ledger, 15%/85% split (engine-calculated), multi-approval governance, food stamps, seed
    bank, work marketplace, constitutional promises: now in SFT-31 §7, NET-1…10 (verified).
 3. ✅ **CLOSED (2026-12-08)** **DEC-L13 detail** — "THE MEMBER PAYS (never Soma)", hybrid
    mechanics (fixed fee OR %-of-sales, switchable, versioned), floors-only hard-coding,
    equilibrium parameterization, Soma-as-supplier: now in SFT-31 §6.1–6.9 (verified).
 4. ✅ **CLOSED (2026-12-08)** **DEC-L8 detail** — the vertical product-name list and
    core-extraction ruling: now in SFT-31 §8 naming table (28 verticals) + DEC-23 (verified).
 5. ✅ **CLOSED (2026-12-08)** **DEC-L17 detail** — the full PRED-1…7 catalog: now in SFT-31 §8.4
    (yield, harvest window, irrigation, pest/disease, quality, demand/price, delivery time).
 6. ✅ **CLOSED (2026-12-08)** **DEC-L16 detail** — the AI tool-registry convention: now in
    SFT-31 §8.5 (tool · module · SpiceDB permission · side effects · idempotency · audit).
 7. ✅ **CLOSED (2026-12-08, WS-PROD)** **DEC-L5 detail** — SMTP/console-fallback
    credential-delivery wording now exists in code AND in the operator UI: real SMTP seam
    `SOMA_SMTP_*` in `apps/core/mailer.py` (sent / console / failed — a configured-but-failing
    relay FAILS CLOSED, success is never faked), surfaced verbatim in the wizard's users step and
    the provisioning report (`apps/farm/templates/farm/sysadmin_wizard.html`,
    `apps/farm/wizard.py` + `apps/core/management/commands/provision_company.py` report the same
    policy). The generated credential never enters the audit trail (SEC-SFT-05).
 8. ✅ **CLOSED (2026-12-08, WS-PROD)** **DEC-L6 detail** — the explicit **"everything editable
    after creation"** guarantee is now implemented and tested: the wizard reopens with the
    CURRENT provisioned values (`apps/farm/wizard.py::state_from_org`, `?org=<id>`) and saving
    re-provisions idempotently (`apps/core/provisioning.py::provision_company` — multi-crop
    soft-remove/reactivate, license add/remove, feature toggles as audited settings changes,
    history never retro-deleted). Round-trip + idempotency covered by
    `tests/test_wizard_flows.py` and `tests/test_provision_company.py`.
 9. ✅ **CLOSED (2026-12-08, WS-PROD)** **DEC-L22** — CANNACHAIN S.A.S. + RUC 1793125212001 is now
    stated in the real-tenant fixtures of the wizard/provisioning wave:
    `tests/test_provision_company.py` + `tests/test_wizard_flows.py` provision it as a REAL
    tenant (multi-crop cannabis:hemp + cacao, Lic. 3, THC hemp 0.3) through the same domain
    engine the wizard calls.
10. ✅ **CLOSED (2026-12-08)** **DEC-L19** — the work registration board exists: SFT-35 (47
    workstreams, fenced paths, sequencing, shared-infra rules, 7-point Definition of Done).
11. **[OPEN — partially closed]** **DEC-L3 detail** — the five quality gates are enforced in
    practice and referenced in SFT-35, but the exact normative list (ruff, black, pyright,
    check, makemigrations + "commits under project identity, no AI attribution") is not yet
    stated in one place. Closure expected with the WS-CORE quality/CI workstream.
12. **[OPEN — tracked items, not doc gaps]** **DEC-L23 items** — SMTP credentials, food-stamp
    legal/fiscal treatment, platform-as-vendor governance: genuinely open questions, tracked
    in §7 (OI rows).
13. ✅ **CLOSED (2026-12-08)** **DEC-L24** — TypeScript client platform: `soma-ts/` landed,
    `somaflutter/` deleted, SFT-30/31/32 + README/NOTICE + ADR-005/ADR-SFT-008 swept to the TS
    reality (OI-12 sweep + the SFT-31 micro-sweep).

---

## 7. Open-items register (DEC-L23 expanded — tracked, never blocking)

| ID | Open item | Owner / dependency | Where tracked today | Status |
|---|---|---|---|---|
| OI-1 | SMTP credentials (credential delivery by email; console fallback meanwhile) | Platform Owner | This log §6.7 | ⏳ post-freeze (approved default active) |
| OI-2 | AI provider confirmation (AI_API_KEY) | Platform Owner | SFT-09 · ADR-SFT-006 | ⏳ post-freeze (approved default active) |
| OI-3 | SRI CIIU code verification — cacao and every non-verified code | Finance owner + tax specialist | SFT-31 §1.1 + DEC-9 | ⏳ post-freeze (approved default active) |
| OI-4 | Food-stamp legal/fiscal treatment ("sellos de comida") | Legal + tax specialist | This log DEC-L15 / §6.2 | 📋 post-freeze (approved default active) |
| OI-5 | ICE specifics (scope/rates per vertical) | Tax specialist | SFT-31 §1.4 + DEC-3 | ⏳ post-freeze (approved default active) |
| OI-6 | Platform-as-vendor governance (Soma sells seeds/JADAM inputs/onboarding kits to the network — fairness rules) | Platform Owner + governance | This log DEC-L13 / §6.3 | ⏳ post-freeze (approved default active) |
| OI-7 | R-SFT-POS-06 — Odoo payment-code table fix (wrong formaPago risk) | Peer-owned (Odoo side) | SFT-24 · SFT-33 §11 · `docs/plans/a2a/LEDGER.md` | ⛔ peer-owned |
| OI-8 | R-SFT-013 — FoodTraze/Fabric chaincode Docker build (chaincode build friction) | Platform team | SFT-10 · SFT-12 · SFT-28 · `docs/foodtraze-network-LOCAL-FIXES.md` | ⛔ external toolchain |
| OI-9 | CAN-F3 — missing `destruction` CTE type (waste/destruction flows) | Architects + compliance | SFT-31 §4.1 + DEC-15 | ⏳ post-freeze (approved default active) |
| OI-10 | G-SEC-05 — no MFA; OIDC not wired (external IdP needed) | Platform Owner | SFT-09 · SFT-28 SEC-5 | ⛔ external IdP |
| OI-11 | 13 labour-law items need re-verification against the Registro Oficial | Compliance owner | SFT-27 (needs-verification markers) | ⏳ post-freeze (approved default active) |
| OI-12 | Client-platform docs sweep: stale "Flutter/Dart" references → TypeScript reality (DEC-L24) | Docs sweep (this team) | DEC-L24 | ✅ CLOSED (2026-12-08) — swept: README.md, NOTICE, `docs/adr/ADR-005-client-stack-flutter.md` (superseded block) + new `docs/adr/ADR-SFT-008-client-stack-typescript.md`, docs 00/02/04/12/14/15/20/28/30/32, `docs/plans/2026-12-05-MASTER-REMEDIATION-PLAN.md`, `docs/plans/2026-12-07-agri-software-benchmark.md`, `docs/plans/2026-12-07-openagri-integration-plan.md`, `docs/plans/2026-12-08-cannabis-software-benchmark.md`. **Deferred: `docs/31`** (concurrent writer mid-re-land v1.3→v1.8 — 5 stale mentions; follow-up micro-sweep) · A2A channel files left untouched (append-only) |
| OI-13 | SpiceDB deployment + `check_permission` enforcement point (SFT-31 §8.3 / SFT-37 §5.2 G-1) — relationship semantics are normative in SFT-37; until deployed, deny-by-default code enforcement (`apps/core/access.py`) is the enforced reality and no SpiceDB enforcement is claimed | Platform engineering | DEC-L31 · SFT-37 §5.2 | ⏳ post-freeze (tracked) |
| OI-14 | Audited, time-boxed support/impersonation access for SYS ADMIN to tenant data (SFT-37 §10 G-4) — R-3 forbids tenant-record writes today; any future support access needs its own designed control | Platform Owner + security | DEC-L31 (R-3) · SFT-37 §10 | ⏳ post-freeze (tracked) |
| OI-13 | SFT-00 document register stale (SFT-25…SFT-34 unlisted); SFT-35 reserved | Docs sweep (this team) | SFT-00 §3 | ⏳ later docs sweep |
| OI-14 | Back-references to SFT-34 from SFT-31/32/33 | Docs sweep (this team) | §5 of this log | ⏳ later docs sweep |

---

## 8. Approval (ISO controlled-document sign-off — scope freeze)

**Approved by: project owner · 2026-12-08 · scope freeze v1.x**

| Role | Name | Confirmation | Date |
|---|---|---|---|
| Project owner (Platform Owner) | project owner | **Approved — scope freeze v1.x.** The decision register DEC-L1…DEC-L24 and the documented defaults are approved and live; open items (§7) are tracked post-freeze and are not blocking. | 2026-12-08 |
| Finance / Tax Owner (Ecuador) | — | ⏳ pending (OI-3, OI-5 scope — defaults active meanwhile) | |
| Architecture Lead | — | ⏳ pending (ratifies §5 cross-reference map in the next docs sweep) | |
| Quality / Compliance | — | ⏳ pending (OI-4, OI-11 scope) | |

*End of controlled document SFT-34 v1.1.*
