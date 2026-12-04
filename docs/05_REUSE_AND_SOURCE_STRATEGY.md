# SFT-05 — Reuse & Source Strategy (Build vs Reuse Matrix)

**Document ID:** SFT-05 · **Version:** 0.2 · **Date:** 2026-12-04
**Status:** Draft · **Owner:** Platform Owner · **Next review:** 2027-06-04
**Related:** SFT-01 §3 (reuse-first directive), ADR-SFT-002, ADR-SFT-004, SFT-02 §5.8

---

## 1. Principles (operator directives, 2026-12-04)

1. **Use existing software.** If a complete component exists, connect/adapt it. Build only glue.
2. **FoodTraze is the base software** for food traceability behavior — install it, run it, follow
   its model exactly for all non-cannabis categories.
3. **OpenTHC is a feature list for the cannabis crop type only** — features adopted, legacy code
   not adopted; we implement them in Django (ADR-SFT-004).
4. **Odoo remains the business system of record** — never duplicated.

## 2. Assets Inventory

### 2.1 FoodTraze (installed in this workspace — `foodtraze-network/`, `foodtraze-explorer/`)

Open-source, blockchain-based food traceability on Hyperledger Fabric (GitHub
`hyperledger-foodtraze`). Local install = the **runnable base software**.

| Asset | Contents (per repo) | Use in SomaFoodTracking | Reuse mode |
|---|---|---|---|
| `foodtraze-network/` | Fabric network (peers, orderer, CA, CouchDB), `config/`, `bin/`, `fabric-samples/`, `food-traze-common/`, `food-traze-network/`, `food-traze/` (chaincode, Go), `scripts/`, `startNetwork.sh`, `networkDown.sh` | Traceability engine: CTE/KDE event recording, immutable ledger (ADR-SFT-001 track B) | **Run & integrate** behind `adapters/fabric` (black box, ADR-SFT-002) |
| `foodtraze-explorer/` | Ledger explorer UI (JavaScript) | Operator visibility into on-chain events | **Run & integrate** as-is (optional profile) |
| FoodTraze CTE/KDE model | Producer / Processor / Logistics / Export-Import / Consumer events + KDE field lists (foodtraze.com) | The **canonical event model** for non-cannabis categories (SFT-06) | **Adopt model** (schemas), aligned word-for-word where possible |
| FoodTraze compliance coverage | ISO 22000, HACCP, GlobalG.A.P., FSMA 204, EUDR, GS1, DPP positioning | Scope of SFT-08 compliance packs | **Adopt scope** |
| FoodTraze verticals | crops, coffee/cocoa, spices, plantation, fruits/veg, seafood, dairy, meat, poultry, processed, organic | Product-type templates for the catalog | **Adopt taxonomy** |

**FoodTraze SaaS-only products (NOT in the OSS repos) — we must build or approximate:**
FoodTraze Cloud (management console), TrustQR, Compliance module UI, Sustainability module,
Vendor Trust Network, API hub, mobile apps. These map to SomaCore apps in SFT-03 §4 and are the
primary build surface of SomaFoodTracking. `[VERIFY]` exact OSS-vs-SaaS boundary at P1 spike.

### 2.2 OpenTHC (features only — cannabis crop-type overlay)

| OpenTHC feature | Adopted as | Implementation | Code reuse |
|---|---|---|---|
| Common API + JSON-Schema models | SomaCommon API contract style | Django (SFT-07) | **None** — legacy PHP not adopted |
| CRE (registry) | Traceability Core concepts | Covered by FoodTraze engine + our store | Concepts only |
| Directory (company/license/contact) | SomaDirectory (license tracking = cannabis track-and-trace needs) | Django `directory/` | Concepts only |
| SSO | SomaID (OIDC) | Django + standard IdP | Concepts only |
| VDB (variety/strain DB) | SomaVDB — cannabis strain catalog (overlay) | Django `catalog/` | Concepts; open data license `[VERIFY]` |
| PDB (product DB) | SomaPDB (product interchange) | Django `catalog/` | Concepts only |
| BONG (normalization gateway) | SomaNexus | Django `interop/gateway/` | Concepts only |
| PIPE (payload inspection) | SomaInspect | Django `interop/inspect/` | Concepts only |
| P2P/Pub | SomaLink (webhooks/streams) | Django `interop/link/` | Concepts only |

**Scoping rule:** rows above activate for **cannabis crop-type tenants** (e.g. CANNACHAIN
reference tenant). Non-cannabis tenants follow the FoodTraze model; shared infra (SSO, Directory,
Nexus, Inspect) is tenant-agnostic. Crop type is data, never schema (FR-SFT-07).

### 2.3 Existing Odoo ERP (`odoo_saas_ecuador`)

| Asset | Use | Reuse mode |
|---|---|---|
| `l10n_ec*` (19 modules) | Fiscal truth: e-invoicing SRI, RIDE, withholdings, payroll | **Consume via bridge** (never fork) |
| `l10n_ec_agro` (SRS-VERT-AGRO) | Agro vertical: lots, cycles, analyses, seed-to-sale | **Consume via bridge**; overlap with FoodTraze model reconciled in SFT-04 §5 |
| `l10n_ec_quality` | Quality checks → Quality Inspection CTE source | Consume via bridge |
| `mcp_server` (18 tools) | Precedent for bridge tooling patterns | Study only |
| SOMATECH-ODOO-BRIDGE (SRS-BRIDGE-2026-001) | The integration channel | **Extend** (P2) |

## 3. Build-vs-Reuse Matrix (v1 capabilities)

| Capability | Decision | Rationale |
|---|---|---|
| C1 CTE/KDE core | **Reuse FoodTraze engine + build Django store/UI** | Engine is complete (OSS); capture/config/API is our glue |
| C2 TrustQR portal | **Build (Django)** — pattern from FoodTraze TrustQR | SaaS-only in FoodTraze |
| C3 Recall | **Build (Django)** on Odoo references | Needs deep Odoo doc links (invoices) |
| C4 Compliance packs | **Build (Django)** per FoodTraze scope | SaaS-only; our packs are data-driven |
| C5 Sustainability/carbon | **Build (Django)** v1 minimal | SaaS-only; methodology `[VERIFY]` |
| C6 Vendor trust + DPP | **Build (Django)** | SaaS-only |
| C7 Interop layer (cannabis overlay) | **Build (Django)** re-implementing OpenTHC features | Operator directive (ADR-SFT-004) |
| Ledger (immutability) | **Reuse FoodTraze Fabric network** + hash-chained Postgres baseline | ADR-SFT-001 |
| SSO | **Reuse** standard OIDC provider (Keycloak-class) + Django RP | No custom auth protocols |

**Reuse ratio target:** ≥ 60% of v1 capability served by reused components (SFT-01 S4) `[VERIFY]`.

## 4. Integration Topology of Reused Assets

```
somafoodtracking (Django) ── adapters/fabric ──▶ foodtraze-network (Fabric, local install)
                        ── adapters/odoo    ──▶ SOMATECH-ODOO-BRIDGE ──▶ Odoo 18
                        ── adapters/idp     ──▶ OIDC provider
foodtraze-explorer (optional UI) ◀── reads Fabric state
```

Rule: reused components are **black boxes behind adapters**; no cross-imports of their code
(ADR-SFT-002). Upstream updates are applied by re-pinning versions, never by forking (unless an
ADR says otherwise).

## 5. FoodTraze Runtime Requirements (local install)

Per `foodtraze-network/README.md`: Git, cURL, Docker ≥ 17.06-ce + Compose ≥ 1.14, Go 1.20.x,
Node.js + npm; Fabric binaries & docker images (1.5.6-class toolchain); bring-up via
`startNetwork.sh` / `network.sh up createChannel -ca -s couchdb`.

Environment status (2026-12-04): Docker 29.7.2 ✅ · Compose v5.5.1 ✅ · Node 22 ✅ · git ✅ ·
Go installed via Homebrew ✅ *(verify chaincode build compatibility with Fabric 1.5-class
toolchain `[VERIFY]` — Go 1.20 expected by upstream docs; modern Go may need toolchain pinning)*.

## 6. Dependency Register (SFT-00 §7)

| Dependency | Version | License | Purpose | Health |
|---|---|---|---|---|
| Django | 5 LTS | BSD-3 | Platform framework | Active |
| Django REST Framework | pinned at P1 | BSD | API layer | Active |
| PostgreSQL | 16 | PostgreSQL | Store | Active |
| Redis | 7.x | BSD | Cache/broker | Active |
| Celery | 5.x | BSD | Workers/outbox | Active |
| foodtraze-network | commit-pinned at P1 | `[VERIFY]` LICENSE file at P1 | Traceability engine | Upstream (Jun 2026 activity) |
| foodtraze-explorer | commit-pinned at P1 | `[VERIFY]` | Ledger UI | Upstream |
| Hyperledger Fabric | 1.5.6-class `[VERIFY]` | Apache-2.0 | Ledger runtime | Stable |
| Keycloak-class IdP | TBD P1 | Apache-2.0 | SSO | Active |

## 7. Licensing Notes

- Odoo modules: **LGPL-3** — consuming via API/bridge imposes no copyleft on us.
- FoodTraze repos: license `[VERIFY]` (confirm `LICENSE` in cloned repos before redistribution).
- Our Django code: licensing choice `[VERIFY]` (Platform Owner; keep compatible with all above).
- OpenTHC content: feature study only — no code copied, no trademark use in product naming.

## 8. Anti-Goals (explicitly not built)

- No second ERP, no second invoicing stack, no custom blockchain consensus, no custom auth
  protocol, no POS replacement, no IoT firmware, no fork of FoodTraze chaincode without ADR.
