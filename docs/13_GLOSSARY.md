# SFT-13 — Glossary & ID Conventions

**Document ID:** SFT-13 · **Version:** 0.1 · **Date:** 2026-12-04
**Status:** Draft · **Owner:** Requirements Owner · **Next review:** 2027-06-04

---

## 1. Terms

| Term | Definition |
|---|---|
| **CTE** | Critical Tracking Event — a supply-chain event that must be recorded for traceability (FoodTraze/GS1 vocabulary). |
| **KDE** | Key Data Element — a data field captured at a CTE (e.g. harvest date, quantity, location). |
| **Lot / Lote** | Atomic traceability unit (Odoo `stock.lot` + agro attributes in Soma). |
| **Genealogy** | Upstream (source lots/inputs) and downstream (derived lots, shipments, customers) links of a lot. |
| **Seed-to-sale** | Full chain from inputs/cultivation through harvest, processing, storage to sale — each stage lot-stamped (cannabis vertical origin term). |
| **Crop overlay** | Config-as-data extension of the base traceability model for a specific crop type (e.g. cannabis). Never schema. |
| **TrustQR / SomaStory** | Consumer-facing QR experience: scan → product journey, origin, certifications. Working name "SomaStory" `[VERIFY]` (OI-01). |
| **DPP** | Digital Product Passport — machine-readable lifecycle/sustainability passport per product/lot. |
| **GTIN / SGTIN** | GS1 global trade item number / serialized GTIN. |
| **Digital link** | GS1-resolvable URI on packaging (QR) pointing to product/lot information. |
| **CTE/KDE model** | The event model adopted from FoodTraze as the canonical non-cannabis traceability model (SFT-06 §3). |
| **SomaNexus** | Normalization gateway (OpenTHC **BONG** feature): one modern API in front of heterogeneous backends. |
| **SomaInspect** | Integration payload inspector (OpenTHC **PIPE** feature): capture, diff, replay integration traffic. |
| **SomaLink** | P2P/Pub feature: webhooks + subscriptions for direct software-to-software event exchange. |
| **SomaDirectory** | Directory feature: companies, facilities, licenses, contacts (feeds Vendor Trust Network). |
| **SomaVDB / SomaPDB** | Variety (cultivar/strain) and Product reference databases (OpenTHC VDB/PDB features). |
| **SomaID** | OIDC single sign-on (OpenTHC SSO feature). |
| **Outbox** | Transactional pattern: domain events persisted in-DB then reliably dispatched to webhooks/ledger. |
| **Hash chain** | Per-tenant sequence of SHA-256 links over events providing tamper evidence (ADR-SFT-001). |
| **Anchor** | Publishing an event-batch hash (Merkle root) to the blockchain ledger. |
| **Bridge** | SOMATECH-ODOO-BRIDGE — the only channel between Soma and Odoo (SRS-BRIDGE-2026-001). |
| **`[VERIFY]`** | Marker for unconfirmed facts that must be resolved before implementation reliance (SFT-00 §5). |
| **CANNACHAIN** | Reference tenant of the agro vertical (cannabis crop overlay) per SRS-VERT-AGRO-2026-001. |
| **ARCSA / AGROCALIDAD** | Ecuadorian sanitary / agro-food regulators (compliance rows `[VERIFY]`). |
| **LOPDP** | Ley Orgánica de Protección de Datos Personales (Ecuador). |
| **SRI / RIDE / clave de acceso** | Ecuador e-invoice authority / printable receipt / 49-digit access key — **owned by Odoo**, referenced only. |

## 2. OpenTHC Feature ↔ Soma Component Cross-Reference

| OpenTHC | Soma | Where specified |
|---|---|---|
| API (common data models) | SomaCommon API | SFT-07 |
| CRE | Traceability Core | SFT-02 §5.1 |
| Directory | SomaDirectory | SFT-02 §5.6, SFT-06 §7 |
| SSO | SomaID | SFT-09 §3 |
| VDB / PDB | SomaVDB / SomaPDB | SFT-06 §7 |
| BONG | SomaNexus | SFT-03 §3.3 |
| PIPE | SomaInspect | SFT-03 §3.3 |
| P2P/Pub | SomaLink | SFT-07 §7 |
| App (seed-to-sale) | CTE capture + genealogy | SFT-02 §5.1 |
| POS | Odoo POS via bridge (deferred) | SFT-01 §4.2 |

**Scope reminder:** the OpenTHC-derived column serves the **cannabis crop type** only (README
"Crop-type scoping"); all other categories follow the FoodTraze model (SFT-06 §3).

## 3. ID Conventions (recap, SFT-00 §4)

`SFT-NN` documents · `FR-SFT-NN` / `NFR-SFT-NN` requirements · `R-SFT-NNN` risks · `CM-SFT-NN`
compliance rows · `KPI-SFT-NN` indicators · `ADR-SFT-NNN` decisions · `OI-NN` open items ·
`SEC-SFT-NN` security controls · `evt_/lot_/org_/…` ULID entity prefixes.
