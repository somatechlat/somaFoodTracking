# SFT-12 — Roadmap & Phases

**Document ID:** SFT-12 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Draft · **Owner:** Platform Owner · **Next review:** 2027-06-04
**Related:** SFT-01 §8, SFT-11 §9, SFT-10 §3 · **Ground rules:** `../odoo_saas_ecuador/DEVELOPMENT_PLAN.md` patterns

---

## 1. Phase Plan

| Phase | Name | Outcome | Key deliverables | Exit gate |
|---|---|---|---|---|
| **P0** | Docs & audit intake | This doc set approved; audit inputs folded in | SFT-00..13, ADR-001..004; OI-05 resolved | Platform Owner approval |
| **P1** | Reuse spike | FoodTraze network **running** locally; adapter contracts proven | `scripts/setup-fabric-binaries-darwin.sh` (done), Fabric adapter spike, bridge stub, ADR-SFT-001 committed | Ledger decision + measured footprint; OI-04 (license) resolved |
| **P2** | Core traceability | CTE/KDE store live for one reference tenant, Odoo sync working | `traceability` app, `interop` (Nexus/Inspect core), bridge flows F1-F6, genealogy read model | SFT-11 §9 P2 criteria |
| **P3** | Portal & recall | Consumer QR + recall engine | `portal` (SomaStory), `recall`, QR/digital-link service | SFT-11 §9 P3 |
| **P4** | Compliance & sustainability | Packs + evidence + footprint v1 | `compliance`, `sustainability`, evidence manifests | SFT-11 §9 P4 |
| **P5** | Network & overlay | Vendor trust + DPP + cannabis overlay live | `trust`, DPP export, cannabis overlay pack, SomaLink P2P | SFT-11 §9 P5 |
| **P6** | Hardening | Production readiness | Security review, load, DR drill, ISO evidence pack, ops runbooks | SFT-11 §9 P6 |

## 2. Milestones & Dependencies

| Milestone | Depends on | Target |
|---|---|---|
| M0 Docs approval | — | immediate |
| M1 FoodTraze runtime up (local) | binaries per platform (done: macOS) | **in progress 2026-12-04** |
| M2 Bridge contract baseline | Odoo audit findings (OI-05) | P0/P1 |
| M3 First traceability event end-to-end (Odoo → Soma → genealogy) | P2 | P2 |
| M4 First QR on a real lot | P3 | P3 |
| M5 First recall drill ≤ 5 min | P3 | P3 |
| M6 First compliance evidence pack | P4 | P4 |
| M7 Cannabis reference tenant (overlay) live | P5 | P5 |

## 3. Workstreams (parallel where possible)

| Stream | Contents | Phases |
|---|---|---|
| WS1 Runtime & adapters | FoodTraze/Fabric runtime, `adapters/fabric`, `adapters/odoo` | P1-P2 |
| WS2 Domain core | traceability, recall, catalog, directory | P2-P3 |
| WS3 Portal & QR | portal, digital link, redaction | P3 |
| WS4 Compliance | packs, CCP, certificates, evidence | P4 |
| WS5 Overlay & network | cannabis overlay pack, trust, DPP, SomaLink | P5 |
| WS6 Platform hardening | security, perf, DR, docs portal | P6 |

## 4. Open Items Register (SFT-00 §5)

| ID | Item | Source | Owner | Due |
|---|---|---|---|---|
| OI-01 | Consumer portal naming ("SomaStory"?) | SFT-02 §2 | Platform Owner | P0 |
| OI-02 | Carbon methodology (GHG Protocol vs ISO 14064) | SFT-02 OI-02 | Compliance Owner | P2 |
| OI-03 | EU DPP schema (ESPR) selection | SFT-02 OI-03 | Compliance Owner | P4 |
| OI-04 | FoodTraze OSS license confirmation (no LICENSE file in repo) | SFT-05 §7 | Integration Owner | P1 |
| OI-05 | Odoo localization audit findings intake | README §4 | Integration Owner | P0 |
| OI-06 | Go toolchain version vs chaincode build (host Go 1.27 vs go.mod 1.19) | runtime setup | Integration Owner | P1 |
| OI-07 | Confirm whether FoodTraze `predev` branch is preferred over `main` for runtime | clone step | Integration Owner | P1 |

## 5. KPI Tracking (SFT-00 §10)

Reviewed at each gate; targets per KPI-SFT-01..05. Gate reports stored as evidence (SFT-11 §7).

## 6. C8 Farm-Operations Feature Epic (owner brief, 2026-12-06)

Sequencing rule from the owner: finish the **land map** first, then build the feature set below
("do them at the end and add them as features"), **documenting everything in these ISO files**.
Requirements are specified in SFT-02 §5.9 (FR-SFT-53..69). Real data only; master data first;
never physically delete (soft-delete + reason + audit → Hyperledger).

| Epic | Features | SRS IDs | Status |
|---|---|---|---|
| **A · Farm core** | Land map (draw/edit/delete, icons, tiles) · role-based CRUD + warnings · crops CRUD **soft-delete + reason** · centralized **QR** per record | FR-SFT-62, 64, 65 | **Map DONE** (`e90aa87`); rest queued |
| **B · Agronomy** | Editable **lifecycles per crop type** (standardized + tunable durations → probable timeline) · **advance-stage button** (role-gated) · **crop types managed on the Crops page** · **germination/nursery OPTION** (seedling lots + success rate) · **catalog comboboxes** (typeahead + inline create) | FR-SFT-53..61 | Queued |
| **C · Commerce (Odoo)** | **Sell · transport · emit SRI docs** via the **Odoo bridge** from the TypeScript PWA client · per **user · farm · RUC** · production lots → Odoo · farm-setup **wizard** | FR-SFT-67..69 | Queued; coordinated with the Odoo agent |
| **D · Trust & blockchain** | All ledgers → hash-chain → **Hyperledger (FoodTraze `traze`)** · later **Odoo on-chain review** · **R-SFT-013** Fabric SDK + chaincode | FR-SFT-66 | Queued (R-SFT-013 gap named) |
| **E · Quality & ops** | **ISO documentation** of everything (this doc set) · periodic **benchmarking** (SFT-14) · Voyant sensor analysis | all | Docs live; bench ongoing |

**Manageability sweep (FR-SFT-63):** a page-by-page inventory of every catalog, type, and lifecycle
(and whether it is manageable in-UI or a fixed code constant) is captured in **SFT-23** — the basis
for turning hardcoded catalogs (crop types, status choices, category orders) into managed data.

## 7. Change Log

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-04 | Initial roadmap; runtime setup started (M1) |
| 0.2 | 2026-12-06 | Added §6 C8 farm-operations feature epic (map done `e90aa87`; agronomy/commerce/blockchain/QR/soft-delete features queued "to the end", per owner). |
