# ADR-SFT-003 — All Odoo Access Funnels Through SOMATECH-ODOO-BRIDGE

**Document ID:** ADR-SFT-003 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Accepted (extends operator decisions D-08/D-09, 2026-10-16) · **Decider:** Platform Owner
**Related:** SFT-04 (entire), SRS-BRIDGE-2026-001, SFT-03 §2, SFT-09 §2 (zone Z5)

---

## 1. Context

The ERP is an existing, audited Odoo 18 + `l10n_ec*` deployment (fiscal truth, SRI e-invoicing).
Previous demo work (FAME/YACHAQ) reached Odoo via XML-RPC from many places with hardcoded
credentials — fragile, insecure, un-auditable. The operator already decided (D-08/D-09) that
SOMATECH-ODOO-BRIDGE is the *only* thing between Odoo and everything else, and that vertical UIs
sit on top of the bridge.

## 2. Decision

1. **No feature code in SomaFoodTracking talks to Odoo directly** (no XML-RPC, no SQL, no ORM
   imports). All access goes through `adapters/odoo` → SOMATECH-ODOO-BRIDGE → Odoo.
2. The bridge **authenticates through Odoo** (uid + groups); Soma does not maintain a parallel ERP
   user store. Per-tenant credentials live in a secret store (SEC-SFT-06).
3. Every call is captured by **SomaInspect** with a correlation ID (FR-SFT-42/49) — one audit point.
4. Writes to Odoo are limited to **approved workflows** (e.g. recall credit-note *proposals*,
   SFT-04 F8); fiscal documents are always issued inside Odoo.
5. The bridge contract (its FR-BR-01..12 surface) is treated as an **external interface**: version
   it, contract-test it, never bypass it — even for "small" admin scripts.

## 3. Alternatives Considered

| Option | Why rejected |
|---|---|
| Direct XML-RPC/ORM from services | Duplicates auth/audit logic; credential sprawl; violates D-08 |
| Shared database access to Odoo Postgres | Couples to schema internals; upgrade risk; audit disaster |
| Push logic into Odoo modules instead | Couples traceability releases to ERP releases; contradicts standalone platform (SFT-01 §4.1) |

## 4. Consequences

- Positive: single integration surface, one audit trail, ERP upgrades contained, RBAC inherited.
- Negative: bridge becomes critical path (mitigation: degradation rule — cached reads keep portal
  alive when the bridge is down, SFT-04 §9); bridge itself must be production-grade.
- Compliance duties: bridge versioning + contract tests are release-blocking (SFT-11 L3); audit
  findings on the bridge/localization feed SFT-04 §8 (OI-05).
