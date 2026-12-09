# ADR-SFT-002 — Reuse the FoodTraze Open-Source Stack as the Traceability Engine

**Document ID:** ADR-SFT-002 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Accepted (operator directive, 2026-12-04) · **Decider:** Platform Owner
**Related:** SFT-05 §2.1, SFT-03 §5, ADR-SFT-001, ADR-SFT-004

---

## 1. Context

SomaFoodTracking needs an immutable traceability engine (CTE/KDE recording on a permissioned
ledger). FoodTraze provides exactly this **open source** (`hyperledger-foodtraze/foodtraze-network`
— Fabric network + Go chaincode `food-traze-common` + explorer), and the operator directive is
explicit: *use the existing software; if FoodTraze is complete, connect it; combine all software.*

## 2. Decision

1. **Run the FoodTraze stack locally** in this workspace (`foodtraze-network/`,
   `foodtraze-explorer/`) as the traceability engine — base software for all non-cannabis behavior.
2. **Integrate only behind `adapters/fabric`** (ports & adapters, ADR-SFT-004): our domain never
   imports FoodTraze/Fabric code; the engine is a black box with a pinned version.
3. **Do not fork upstream** unless forced; upgrades = re-pin + adapter contract tests.
4. Missing SaaS-only FoodTraze products (Cloud, TrustQR, Compliance UI, Sustainability, Vendor
   Trust, API hub, mobile) are **built in Django** on top (SFT-05 §2.1/§3) — following FoodTraze's
   model and KDE catalogs exactly.

## 3. Implementation Notes (runtime, 2026-12-04)

- Upstream repo bundles **Linux** Fabric binaries; macOS dev requires darwin binaries — solved by
  `scripts/setup-fabric-binaries-darwin.sh` (Fabric 2.5.16 + Fabric CA 1.5.22 darwin-amd64;
  upstream Linux binaries preserved in `bin-linux-x86_64-orig/`).
- Chaincode: Go (`food-traze-common`, module `trace`, go 1.19, `fabric-contract-api-go v1.2.2`,
  vendored) deployed as chaincode name `traze` via `startNetwork.sh`
  (`network.sh up createChannel -ca -s couchdb` → `deployCC -ccn traze -ccp ../food-traze-common -ccl go`).
- Channel name: `foodtraze-channel`. Database: CouchDB. Toolchain: Fabric 2.5.x-class.
- Upstream has **no LICENSE file** — licensing `[VERIFY]` (OI-04) before any redistribution;
  script headers indicate Apache-2.0 lineage.

## 4. Alternatives Considered

| Option | Why rejected |
|---|---|
| Build own chaincode/ledger | Violates reuse-first directive; high cost, no differentiation |
| Another traceability OSS (e.g. generic EPCIS stacks) | FoodTraze is food-specific with the exact CTE/KDE model and is operator-selected |
| SaaS FoodTraze Cloud | Closed; contradicts data-ownership principle and Odoo-integration needs |

## 5. Consequences

- Positive: months of engine work reused; canonical CTE/KDE model; explorer UI free; clear
  compliance story (blockchain option per ADR-SFT-001 Track B).
- Negative: upstream is a small community (R-SFT-003); chaincode contract may be narrower than we
  need (anchoring vs full events — `[VERIFY]` at P1 spike); Fabric ops burden (R-SFT-001).
- Guardrails: adapter contract tests (SFT-11 L3) protect us from upstream drift; forks require an
  ADR amendment.

---

## 6. SUPERSEDED — 2026-12-09 (owner decision DEC-L33)

**Status: SUPERSEDED.** The owner ruled that **nothing from FoodTraze is preserved**. The vendored
stacks (`foodtraze-network/`, `foodtraze-explorer/`) were deleted from the workspace and every
FoodTraze integration point was removed from the code (the `traze` chaincode adapter, its peer CLI
wrapper, the Merkle batch helper and the live-network tests). Root cause: upstream ships **no
LICENSE** (OI-04) — copying or depending on it was never safe — and Django already owns 100% of the
business functionality (farms, crops, harvest, KDEs, QR, transfers).

What remains: ADR-SFT-001 **Track A** (Postgres hash chain) is the live ledger anchor
(`apps/interop/adapters/ledger.py`, honest `baseline:` markers). Track B (an external immutable
ledger) is **deferred**: if tamper-evidence becomes a requirement, we anchor our own event hashes on
a minimal Fabric network we own (clean-room, 2–3 days) — never on FoodTraze code. Historical docs
(SFT-02/03/05/06…) keep their FoodTraze references as record of the evaluation.
