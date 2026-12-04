# ADR-SFT-001 — Ledger Strategy: Hash-Chained Store + Optional Fabric Anchoring

**Document ID:** ADR-SFT-001 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Proposed — **final decision at P1 spike** · **Decider:** Platform Owner
**Related:** SFT-03 §5, SFT-06 §9, SFT-10 R-SFT-001, FR-SFT-10/NFR-SFT-15, ADR-SFT-002

---

## 1. Context

Traceability records must be **tamper-evident and auditable** (ISO 22005, recall/legal evidence).
FoodTraze's model anchors records on a Hyperledger Fabric network (immutability as a selling
point). But the deployment envelope is modest (≈8 GB class, SFT-01 C-4), and Fabric adds
operational cost (containers, MSP, channel governance). The question: is full blockchain
recording mandatory in v1, or is a cryptographically tamper-evident store sufficient with
optional anchoring?

## 2. Decision (dual-track — resolved at P1)

**Track A (baseline, always on):** append-only Postgres event store with per-tenant hash chain
(`prev_hash/hash`, SFT-06 §2/§9) + content-addressed evidence + export manifests.
**Track B (optional, per tenant/plan):** periodic anchoring of event-batch Merkle roots to the
local FoodTraze Fabric network (`adapters/fabric`, ADR-SFT-002); anchor receipts stored with the
batch.

Both tracks keep the same event model and API (`Event Status` exposes `recorded` vs `anchored`).
**P1 spike decides** whether Track B is default-on, default-off, or deferred to P5.

## 3. Decision Matrix (to complete at P1 with measured data)

| Criterion | Track A only | Track B enabled | Weight |
|---|---|---|---|
| Tamper evidence strength | Strong (hash chain + access controls) | Stronger (multi-party anchor) | 30% |
| Ops cost (RAM/containers/upgrade) | Low | Higher (Fabric containers) | 25% |
| Legal/regulatory acceptance `[VERIFY]` | Likely sufficient for evidence packs | "Blockchain record" claim for marketing/regulators | 20% |
| Multi-party trust (suppliers distrust operator) | Weak (operator-run) | Strong (permissioned network) | 15% |
| Dev/ops complexity | Minimal | MSP, channel, chaincode lifecycle | 10% |

## 4. Consequences

- Positive: platform ships with strong integrity guarantees regardless; blockchain can be enabled
  without re-architecture (adapter contract stable).
- Negative: two integrity narratives until P1 resolves defaults — mitigated by the Event Status
  model exposing exactly what applies per event.
- Guardrail: anchoring publishes **hashes only**, never personal/commercial data (SFT-09 §6).

## 5. Spike Checklist (P1)

- [ ] Measure Fabric network idle footprint on the dev cluster (RAM/CPU/disk).
- [ ] Measure anchor latency & failure modes (network down → queued anchors).
- [ ] Confirm chaincode/API surface of `food-traze-common` fits hash-batch anchoring (or events as
      full records) — `[VERIFY]` chaincode contract review.
- [ ] Fill decision matrix; commit this ADR as Accepted with chosen default.
