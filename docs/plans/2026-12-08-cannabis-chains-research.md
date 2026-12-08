# SPDX-License-Identifier: Apache-2.0
# Cannabis (Cannabis sativa L.) — production-chain research for crop process packs

**Date:** 2026-12-08 · **Scope:** cultivation + post-harvest chains for (a) **industrial hemp**
field chains (fiber / grain / CBD) and (b) **controlled-environment** drug-type cannabis
(medicinal / adult-use, GACP-governed). Companion documents:
`docs/plans/2026-12-08-cannabis-software-benchmark.md` (tool comparison + CAN-F build list) and
`docs/plans/2026-12-08-cannabis-regulation-and-lab-research.md` (jurisdiction + lab/COA rules —
in progress). Format follows `docs/plans/2026-12-07-crop-processes-benchmark-research.md`.
**Naming (docs/29 §1 convention):** common industry names are used — **hemp** = industrial
*Cannabis sativa* grown for fiber/grain/CBD under the jurisdiction's THC threshold;
**cannabis** = drug-type material; the processed derivatives keep their trade names.

---

## 0. Conventions

### 0.1 Stage keys

| Prefix | Chain family | Meaning |
|---|---|---|
| `hmp_*` | Hemp field chains | Industrial hemp (fiber / grain / CBD) — open-field agronomy |
| `can_*` | Controlled-environment chain | Drug-type cannabis (medicinal / adult-use) under GACP/GMP governance |

Stage keys are stable once created (audit trail); superseded stages are deactivated, never
deleted. The same 8+1 column shape as docs/29 is used; the extra **EVIDENCE** column fixes the
`docs/23` STAGE_EVIDENCE defect: every stage declares the artifact that *proves* it happened.

### 0.2 CTE / record codes (same table as the crop-pack reference, docs/29 §5.5)

| Code | SFT CTE type | Meaning |
|---|---|---|
| `P` | `agronomic_activity` | Pre-harvest activity/input record (GLOBALG.A.P./GACP practice record — not an FSMA CTE) |
| `H` | `harvest` | Harvest CTE (21 CFR §1.1325(a) shape) |
| `C` | `cooling` | Cooling CTE + cold-chain KDEs (REQ-13) |
| `IP` | `packaging` | Initial packing / lot creation (§1.1330 shape) — TLC assignment |
| `S` | `shipment_dispatch` | Shipping CTE (§1.1340 shape) |
| `R` | `product_receiving` | Receiving CTE (§1.1345 shape) |
| `T` | `processing` | Transformation: input lot(s) → output lot(s) (§1.1350 shape) |
| `Q` | `quality_inspection` | Quality/process record (ISO 22000/22005, GACP) |
| `REC` | `reconciliation` | Inventory reconciliation record |
| `DEST` | **GAP — no type yet** | Destruction manifest (CAN-F3 in the benchmark doc) |

### 0.3 Regulatory applicability — accuracy note

- **Jurisdiction-dependent.** Industrial hemp legality is defined by a maximum THC threshold that
  varies (e.g. 0.3 % total THC dry weight under the US 2018 Farm Bill; other jurisdictions set
  different figures). The **anchor jurisdiction is Ecuador**; the exact instrument and limit are
  being verified from primary sources in the regulation research doc — **no numeric limit is
  hard-coded here or in code**; the compliance overlay carries the threshold as a per-jurisdiction
  parameter.
- **Medicinal / adult-use** drug-type cannabis is licensed cultivation in every regime that
  permits it (license → track-and-trace → lab release). Where a use is not legal in the anchor
  jurisdiction, the pack is still *documented* (the chain is what licensed operators run
  elsewhere) but must not be offered as a compliance pathway there until the law says so.
- Pre-harvest **THC compliance sampling** is a documented requirement in US state programs
  (sample ≥15 days before harvest, disposal instructions if above threshold) [S15] — modeled as a
  stage, threshold parameterized.
- This document is process documentation for **regulated agricultural production** (same genre as
  WHO GACP guidance for medicinal botanicals [S28]).

---

## 1. Hemp field chains (`hmp_*`)

The three product chains **share their field stages** and diverge at harvest + post-harvest
(fiber is a stalk product, grain a seed product, CBD a flower product) [S1][S5][S7][S11][S13].
Dual-purpose (fiber+grain) systems exist and combine the two post-harvest paths [S12][S13].

### 1.1 Shared field stages

| # | stage key | name | description | timing | control parameters | roles | CTE/KDE binding | EVIDENCE artifact |
|---|---|---|---|---|---|---|---|---|
| 1 | `hmp_field_establishment` | Field establishment | Firm, fine seedbed; soil test ahead of planting; deep well-drained soils preferred; pH 6.2–7.0 [S1]; fertility per soil test (fiber: N 50–60 lb/A [S1] / 150-20-20 lb/A N-P₂O₅-K₂O at optimum P/K [S5]; grain: N 100–130, P 45–75, K 35–100 lb/A [S9]); previous-crop and field-location record (GACP field record [S32]) | Pre-sowing | Soil pH; seedbed firmness; soil temperature ≥50 °F at sowing [S6]; drainage | Farm manager, agronomist | `P` — field ID, soil test ref, fertility plan, establishment date | Soil test report + field record: previous crop, inputs, exact field location [S32][S34] |
| 2 | `hmp_sowing` | Sowing | Direct seeding after frost risk; drill ¼–½ in deep [S6]; rates by product: fiber 40–60 lb/A pure live seed (≈800k–1M plants/A, rows 6–8 in) [S1], 35–50 lb/A [S5], 55–65 lb/A [S6]; grain 435k–653k live seeds/A (10–15 seeds/ft²) [S9]; certified low-THC cultivar | Mid-April–early June (soil ≥50 °F) [S6]; grain late May–late June [S9] | Seeding rate; depth; target plant population; **seed lot + cultivar identity** (genetic traceability) | Planting crew | `P` — seed lot, cultivar, rate, sowing date, field | Seed label/certification + sowing record (seed used, species, exact location [S32]) |
| 3 | `hmp_stand_management` | Stand management & crop protection | Stand counts; weed control by competitive canopy (dense stands suppress branching/weeds [S13]); irrigation where available; scouting; PPP only where registered (no labeled pesticides in some jurisdictions [S8]); input records per GACP (name/product, date, quantity, reason, person [S32]) | Vegetative, continuous | Stand count vs target; weed pressure; input applications (product, dose, reason) | Farm worker, IPM scout | `P` (+ `input_application` where inputs used) | Field records + PPP application record + scouting log [S32][S34] |
| 4 | `hmp_maturity_monitoring` | Maturity monitoring & compliance testing | Product-specific maturity indices: **fiber** — cut window early bloom → early seed set; ~20 % female flowering (before seed fill raises lignin) [S1][S5][S6][S11]; **grain** — 70–80 % seed maturity, bracts half-to-mostly brown, harvest before shattering/rain [S8][S9][S17]; **CBD** — stigma white→amber transition + trichome assessment [S44][S45][S49]; US programs require pre-harvest **total-THC compliance sampling** (e.g. ≥15 days before harvest; disposal route if above threshold) [S15] | Final 2–4 weeks pre-harvest | Maturity index per product; compliance sample ID + lab THC result vs jurisdiction threshold; shattering/weather risk | Agronomist, compliance officer, sampler | `Q` — pre-harvest inspection: maturity observations, compliance sample ref, test result | Pre-harvest compliance sampling record + lab THC report [S15]; maturity observation log [S49] |

### 1.2 Fiber path

| # | stage key | name | description | timing | control parameters | roles | CTE/KDE binding | EVIDENCE artifact |
|---|---|---|---|---|---|---|---|---|
| 5 | `hmp_fiber_harvest_cutting` | Fiber harvest (cutting) | Cut between early bloom and seed set [S1][S5][S11]; sickle-bar/disc mower (standard swathers can't handle 8–12 ft stands [S1]); cut 2–4 in [S4] / ~8 in [S13] above soil; lay uniform windrows, stalks oriented one way [S3]; standing moisture ~40 % at cut → field dry [S10] | 70–100 DAP; late Aug–early Sep [S4] | Cut height; windrow evenness/layer thickness; cut date vs maturity window | Harvest crew | `H` — commodity (hemp fiber), biomass qty, field, cut date, immediate recipient (retting site) | Harvest record + machinery log + field map [S12] |
| 6 | `hmp_field_retting` | Field (dew) retting | Controlled microbial pectin breakdown separating bast from hurd; stalks left on ground; **flip/ted ~every 6 days** [S3] / 2–3 times [S5][S6]; retting typically 21–28 days late-summer (Canada) [S1][S12], 16–28 days NE US [S3], 1.5–5 weeks [S11]; readiness = snap test (hurd chips fall, bast bends; snapping bast = over-retted) [S3][S6]; retting stops below 15 % moisture [S1] | 2–4 weeks (weather-driven) | Retting days; flip count; snap-test outcome; moisture <15 % before baling; weather log | Harvest crew, supervisor | `Q` — retting status record per field lot | Retting log (cut date, flips, snap tests) + weather notes [S3] |
| 7 | `hmp_baling_storage` | Baling & storage | Bale at ~10 % moisture (12–14 % acceptable [S10]); round/square bales; store **off the ground**, protected from rain — no outdoor plastic (wicking/rot) [S1][S5][S6]; bale IDs to processor | After retting | Bale moisture ≤10–14 %; storage hygiene; bale identity/lots | Warehouse operator | `IP` + `S` prep — `lot_creation` (bale lots: count, weight, moisture, storage location) | Bale weight tickets + moisture readings + storage record |

### 1.3 Grain path

| # | stage key | name | description | timing | control parameters | roles | CTE/KDE binding | EVIDENCE artifact |
|---|---|---|---|---|---|---|---|---|
| 5 | `hmp_grain_harvest` | Grain harvest | Straight-combine at 70–80 % seed maturity when shattering begins; harvest before heavy rain/wind [S8][S9][S11][S14]; seed moisture 10–20 % at combine (12–18 %+ [S9]; 22–30 % [S2][S5]); combine settings ≈ grain sorghum, slow 2–3 mph, head below grain heads [S9][S11]; clean equipment (food-safety sanitation) [S9][S14] | Early Sep–early Oct [S9]; Sep–Oct [S7] | % seed maturity; grain moisture at combine; shattering loss; equipment cleanliness | Harvest crew | `H` — grain qty, moisture, date, field, recipient (dryer) | Harvest record + combine log + scale ticket |
| 6 | `hmp_grain_drying` | Grain drying & aeration | Begin drying within ~1.5 h of harvest [S8]; aeration within 3–4 h [S15]; forced air / dryers; dryer air ≤140 °F with **grain temperature ≤100 °F** (toasting/oil damage) [S8]; low heat <35 °C [S15]; target 8–10 % for storage [S9][S10][S14] (below 10 % [S2][S4]); never leave in wagons overnight [S9] | Hours to days | Grain temp ≤100 °F/38 °C; drying air temp; final moisture 8–10 %; time harvest→dryer | Drying supervisor | `T` — processing: wet grain lot → dry grain lot (weights, moisture in/out) | Drying log (air/grain temps, times, moisture meter readings) + instrument calibration |
| 7 | `hmp_grain_cleaning_storage` | Cleaning & storage | Clean to remove bracts/debris [S4]; store at 8–10 % moisture [S9] / 9–10 % long-term [S10]; periodic aeration, heating checks (high-oil seed); locked/authorized storage + documented movement where regulated [S10]; pathogen limits — *E. coli*, fecal coliforms, *Salmonella* not allowed (raw food) [S14]; shelf life ~2–3 years before oil quality breaks down [S10] | Weeks–months | Moisture 8–10 %; bin temperature monitoring; lot segregation; sanitation | Warehouse operator | `IP` + `Q` — lot creation + grading/inspection (moisture, purity, pathogen panel ref) | Cleaning record + storage monitoring log + lab test report [S14] |

### 1.4 CBD path

| # | stage key | name | description | timing | control parameters | roles | CTE/KDE binding | EVIDENCE artifact |
|---|---|---|---|---|---|---|---|---|
| 5 | `hmp_sexing_rogueing` | Sexing & rogueing | In floral/CBD production, male plants are removed before pollen release — pollination sets seed and reduces cannabinoid content [S11]; monoecious cultivars differ [S9]; rogue off-types for stand uniformity | Pre-flowering | % males removed; cultivar sex expression; rogue counts | Farm worker | `P` — agronomic activity (sexing round, counts) | Sexing log + rogue counts per field section |
| 6 | `hmp_cbd_harvest` | CBD flower harvest | Conventional method mirrors tobacco harvest: cut at base, hang whole plant [S11]; hand harvest protects floral material [S5]; harvest at flower maturity — stigma/amber + trichome assessment, historical finish weeks, ripening-curve sampling [S44][S49]; move wet material to drying promptly | At flower maturity (bud-to-flower [S7]) | Maturity assessment; cut method (whole-plant vs fresh-flower); wet weight per batch; time to drying | Harvest crew | `H` — fresh flower/plant qty, date, field, recipient (drying room) | Harvest batch record + wet weights + maturity assessment notes |
| 7 | `hmp_flower_drying` | Drying (field-CBD) | Hang plants/buds in dark, ventilated space: 16–23 °C and 50–60 % RH [S18]; ~10–14 days for average plants [S18]; industrial tray/hang drying 15–25 °C, 40–60 % RH, ≤12 % moisture at ~6 days [S21]; monitor every 3–7 days [S11]; fast drying traps chlorophyll/off-flavors [S18]; keep dark (light degrades resin) [S18] | 7–14 days | Temp 16–23 °C; RH 50–60 %; end moisture 10–13 % [S18]; darkness; airflow | Drying supervisor | `Q` — drying record: T/RH/duration, start & end weights, moisture readings | Drying room log (T/RH curve) + moisture meter readings + calibration record |
| 8 | `hmp_flower_curing` | Curing (field-CBD) | Dried flower sealed in containers; hold **water activity 0.55–0.65 aw** (ASTM D8197-22: <0.65 prevents mould, >0.55 prevents breakage) [S27][S20][S23]; transfer from drying at ≈0.58–0.62 aw [S22]; reference cure ≈18 °C/60 % RH ~2 weeks [S26]; container RH 55–65 % [S25]; ventilate ("burp") per readings and container instructions [S23][S25]; finished flower moisture <13 % [S24]; aw = ERH/100 at equilibrium — measure, don't infer [S23] | ≥2 weeks | aw 0.55–0.65; container RH 55–65 %; temperature stable/cool; burping log | Processing operator | `Q` — curing record: container fill, aw readings, duration | Curing container log + aw meter readings & calibration certificate |

### 1.5 Pack composition (implementation)

The chains share stages 1–4; three pack instances cover the products (a dual-use crop instantiates
fiber + grain packs or one merged operator pack):

| Pack | Ordered stage keys | n |
|---|---|---|
| `hemp_fiber` | `hmp_field_establishment` → `hmp_sowing` → `hmp_stand_management` → `hmp_maturity_monitoring` → `hmp_fiber_harvest_cutting` → `hmp_field_retting` → `hmp_baling_storage` | 7 |
| `hemp_grain` | `hmp_field_establishment` → `hmp_sowing` → `hmp_stand_management` → `hmp_maturity_monitoring` → `hmp_grain_harvest` → `hmp_grain_drying` → `hmp_grain_cleaning_storage` | 7 |
| `hemp_cbd` | `hmp_field_establishment` → `hmp_sowing` → `hmp_stand_management` → `hmp_sexing_rogueing` → `hmp_maturity_monitoring` → `hmp_cbd_harvest` → `hmp_flower_drying` → `hmp_flower_curing` | 8 |

**Union of `hmp_*` keys (14):** `hmp_field_establishment`, `hmp_sowing`, `hmp_stand_management`,
`hmp_sexing_rogueing`, `hmp_maturity_monitoring`, `hmp_fiber_harvest_cutting`,
`hmp_field_retting`, `hmp_baling_storage`, `hmp_grain_harvest`, `hmp_grain_drying`,
`hmp_grain_cleaning_storage`, `hmp_cbd_harvest`, `hmp_flower_drying`, `hmp_flower_curing`.

---

## 2. Controlled-environment chain (`can_*`) — medicinal / adult-use, GACP-governed

Commercial controlled-environment production runs three growth stages — propagation, vegetative,
flowering — each with its own room/photoperiod [S35][S41]. GACP requires documented SOPs and
records of propagation material, site, cultivation inputs, unusual events, harvest, processing,
transport and storage [S28][S32][S33]. Every stage below therefore carries its EVIDENCE artifact.

| # | stage key | name | description | timing | control parameters | roles | CTE/KDE binding | EVIDENCE artifact |
|---|---|---|---|---|---|---|---|---|
| 1 | `can_mother_stock_management` | Mother-stock management | Mother plants held under vegetative light for clone supply; cultivar/strain identity and source documented (GACP propagation-material records [S28]); health screening; mother designation and retirement recorded | Continuous | Mother age/health status; cultivar identity; pest-free status | Cultivation lead | `P` — mother register entries (plant ID, cultivar, source, dates) | Mother-plant register + plant-tag issuance log + source documentation [S28] |
| 2 | `can_propagation_cloning` | Propagation (cloning/seed) | Rooted stem cuttings under low light ≈2 weeks (most common commercial method) [S35]; propagation env ≈25 °C with RH step-down 85→75→65 % [S41]; seed propagation alternative (certified seed lots); each plant/batch receives a unique tag/ID for seed-to-sale identity | 2–3 weeks | Temperature ≈25 °C; RH step-down; light level; rooting %; tag issuance | Propagation technician | `P` — propagation batch: source mother, cutting count, rooting %, tag range | Propagation batch record (source mother IDs, counts, dates) + tag register [S28] |
| 3 | `can_vegetative_growth` | Vegetative growth | Long days maintain vegetative growth (≥14–16 h light; indoor standard 18 h light/6 h dark) [S37][S38][S43]; transplant ≈14 DAP [S41]; ≈25 °C day, RH ≈65 %, CO₂ ≈500 ppm, PPFD ramped 100→300→500 µmol·m⁻²·s⁻¹ [S41]; fertigation EC/pH recorded [S41]; IPM per GACP input records [S28][S32] | 3–8 weeks (strain/strategy dependent [S35]) | Photoperiod 18/6; T/RH/CO₂/PPFD/DLI; fertigation EC + pH; IPM inputs | Cultivation technician | `P` (+ `input_application` for nutrition/IPM) | Environmental logs (T/RH/CO₂/PPFD/DLI) + fertigation records + IPM/input records [S28][S32] |
| 4 | `can_flowering` | Flowering | Short days induce flowering: 12 h light/12 h dark is the commercial standard; uninterrupted dark period 9–12 h is genetic-dependent [S35][S43]; <2 weeks of short-day treatment to initiate [S35]; early flowering ≈32 days [S38], late flowering 4–6 weeks [S19]; **light leaks during dark period → hermaphrodites** [S40]; early flower ≈21–26 °C / ~50 % RH; late flower RH 35–45 % (*Botrytis* risk in dense colas) [S19]; buds harvestable 5–10 weeks after first flowers [S35] | 6–12 weeks (strain) | Photoperiod 12/12 + dark-period integrity; T 21–26 °C; RH 50 %→35–45 %; airflow; hermaphrodite checks | Cultivation technician, IPM | `P` — flowering room records (photoperiod schedule, env logs, observations) | Photoperiod schedule + room environmental logs + light-leak inspections + rogueing notes [S19][S40] |
| 5 | `can_preharvest_flush` | Pre-harvest flush | Irrigation with plain water before harvest (common practice to stop nutrition); controlled study shows no significant effect on final cannabinoid levels — recorded for input-stop traceability, not as a quality claim [S42] | Final days–2 weeks | Flush duration; last nutrient date; input stop recorded | Cultivation technician | `P` — irrigation records (input stop date) | Irrigation log (plain-water dates) + last-nutrient record [S42] |
| 6 | `can_harvest` | Harvest | Harvest at maturity: stigma white→amber transition (22/25 genotypes peak at mostly-amber→fully-amber stages) [S44]; trichome-head maturity (clear→cloudy→amber; brown heads = over-mature) [S45][S48][S49]; cannabinoid concentration peaks then declines before mass plateaus — timing depends on end product (dried flower vs extract): wk 8 peak concentration, wk 10 peak mass in one study [S46]; historical finish weeks + ripening-curve sampling inform scheduling [S49]; whole-plant cut or wet-buck [S25] | 8–10 weeks flower (strain) | Maturity assessment (stigma/trichome); harvest wet weight; plant-tag → harvest-batch reconciliation; time to drying | Harvest crew, QA | `H` — harvest batch: wet qty, date, room/section, recipient (drying) | Harvest batch record (wet weights) + maturity assessment + tag reconciliation report |
| 7 | `can_drying` | Drying | Dark, ventilated drying: 16–23 °C / 50–60 % RH [S18]; research range 15–20 °C / 50–60 % RH, commonly 18–21 °C / 50–55 % RH [S20]; industrial tray/hang 15–25 °C / 40–60 % RH, ≤12 % moisture ≈6 days, low-temp 16–18 °C recommended to preserve quality [S21]; ~10–14 days wet-trim [S18] / 7–10 days at ≈60 °F/60 % RH [S25]; VPD 7–9 mbar water-loss guidance [S24]; end moisture 10–13 % [S18] | 7–14 days | T 15–21 °C; RH 50–60 %; darkness; VPD; end moisture 10–13 %; start/end weights | Drying supervisor | `Q` — drying record: T/RH/VPD, duration, weights, moisture | Drying room log (T/RH curve) + weight tickets + moisture readings + meter calibration |
| 8 | `can_curing` | Curing | Dried flower in sealed containers; hold **0.55–0.65 aw** (ASTM D8197-22) [S27]; enter cure at ≈0.58–0.62 aw [S22]; reference conditions ≈18 °C / 60 % RH for ~2 weeks [S26]; duration 2 weeks–1 month, container RH 55–65 % [S25]; ventilate per readings/instructions — no universal burping schedule exists [S23]; measure aw properly (equilibrium, instrument method) [S23] | ≥2 weeks | aw 0.55–0.65; container RH; temperature stable; burping log | Processing operator | `Q` — curing record: containers, aw readings, duration | Container fill/rotation log + aw readings & calibration certificate |
| 9 | `can_trimming` | Trimming | Wet trim (before drying) or dry trim (after curing) [S25]; machine or hand; outputs = trimmed flower + trim/fan-leaf residual (extraction feedstock or waste); weight reconciliation in vs out vs residual | 1–3 days per batch | Trim method; weights in/out/residual; labor record; residual disposition | Trim crew | `T` — processing: input lot → trimmed flower lot + trim lot (qty conservation) | Weight reconciliation sheet (in/out/residual) + trim crew record |
| 10 | `can_batch_testing` | Batch testing (COA) | Representative sample pulled with chain-of-custody; ISO/IEC 17025 lab; COA panels — potency (THC/THCA/CBD/CBDA/CBG/CBN…), pesticides, heavy metals, mycotoxins, residual solvents, microbials, water activity/moisture, foreign matter (panels + limits per the regulation/lab doc); pre-harvest and release testing rules vary by program [S15][S49] | Per batch, pre-release | Sampling plan; chain-of-custody integrity; panel scope; LOQ/LOD; pass/fail vs jurisdiction limits | QA, sampler, lab | `Q` — quality_inspection + lab result refs (CAN-F5 analyte records) | Chain-of-custody form + sampler credentials + COA PDF (hashed) + lab accreditation [S15] |
| 11 | `can_packaging_labeling` | Packaging & labeling | Package into retail/wholesale units; labels carry lot/batch, net weight, test results summary, warnings and jurisdiction-mandated statements; package-level tags/IDs; weight checks per run | Per batch | Label content vs jurisdiction list; net-weight tolerances; package tag ranges | Packaging operator | `IP` — packaging: product lot number, packaging type, quantity packed | Label master + package run record + weight checks + package tag register |
| 12 | `can_quarantine_release` | Quarantine & release | Material is quarantined from harvest/packaging until COA pass; release → saleable; fail → retest (rules-limited) or destruction; finished flower failing aw (>0.65) requires further drying [S20][S27] | Per batch | Quarantine start; COA linkage; decision (release/reject); aw compliance | QA, compliance officer | `Q` — quality_inspection + status transition record | Quarantine register entry + release/reject decision record + linked COA |
| 13 | `can_transfer_sale` | Transfer / sale | License-to-license transfer with manifest (draft→committed→in transit→accepted — CAN-F6); receiver acceptance (`R`-shaped record); retail sale to consumer where legal, with patient/customer limits where the program defines them (CAN-F8) | Per transfer | Manifest completeness; vehicle/driver ref; quantity vs manifest; receiver acceptance | Logistics, compliance | `S` (+ `product_receiving` at acceptance; `retail_sale` at consumer sale) | Signed transfer manifest + acceptance receipt + invoice |
| 14 | `can_destruction_waste` | Destruction / waste | Destruction of waste, non-compliant or excess material (e.g. above-threshold hemp disposed per authority instructions [S15]); method, weight, reason, witnessed two-step confirmation (CAN-F3: compensating event, never an update) | As needed | Waste type; reason code; method; weight; witness identity | Compliance officer, witness | `DEST` — **GAP: `destruction` CTE to be added (CAN-F3)** | Destruction manifest + witness signatures + method/weight + photo/video where required |
| 15 | `can_inventory_reconciliation` | Inventory reconciliation | Periodic count vs ledger; variance investigation and adjustment with reason codes (CAN-F7); supports regulatory audit reports | Per cycle (weekly/monthly per program) | Count method; variance tolerance; reason codes; reviewer | Warehouse, compliance | `REC` — `reconciliation` record | Inventory count sheets + variance investigation report |

### 2.1 Compact `can_*` key list (15, in order)

`can_mother_stock_management`, `can_propagation_cloning`, `can_vegetative_growth`,
`can_flowering`, `can_preharvest_flush`, `can_harvest`, `can_drying`, `can_curing`,
`can_trimming`, `can_batch_testing`, `can_packaging_labeling`, `can_quarantine_release`,
`can_transfer_sale`, `can_destruction_waste`, `can_inventory_reconciliation`.

---

## 3. Cross-chain model notes (fit to SomaFoodTracking)

Target model: `apps/agri/crop_packs.py` `CropStage(key, order, name, description, timing,
control_summary, roles, cte_code, cte_note)` + `CropStageSchedule`/`CropStageRecord`, events via
`traceability.record_event` (CTE/KDE catalog `apps/traceability/domain/catalog.py`).

1. **Evidence-first stage model (fixes docs/23 STAGE_EVIDENCE).** Every cannabis stage declares
   an EVIDENCE artifact. Add `evidence_summary` to `CropStage` and store evidence references on
   `CropStageRecord` (document type + id/hash). This applies retroactively to banana/coffee/cacao
   in the docs/29 tables.
2. **Plant-level overlay (CAN-F2) without forking the engine.** Keep `Lot` as the traceability
   lot code; add plant/plant-batch references as KDEs on stage events (`plant_refs`, tag ranges).
   OpenTHC tracks plants as first-class entities [S5–S7]; SFT can carry them as identities linked
   to lots, preserving the pack-stage engine.
3. **Destruction is a compensating event (CAN-F3).** New `destruction` CTE type + DestructionManifest
   (waste type, reason code, method, weight, witness, two-step confirm). Never mutate history.
4. **Quarantine state machine (CAN-F4).** Lot states `quarantine → released | rejected → destroyed`;
   quarantined lots are blocked from allocation/POS (assert in `fifo.allocate`).
5. **Lab/COA first-class (CAN-F5).** `can_batch_testing` writes `quality_inspection` + links
   LabSample→LabResult→LabResultMetric (LOD/LOQ/limit, analyte codes, COA hash). Odoo seam:
   `record_lab_analysis` (docs/28 row ODOO-7); analyte codes frozen with the Odoo agent via A2A.
6. **Compliance overlays as parameters, not hard-coding.** THC thresholds, panel scopes and
   retention periods are per-jurisdiction configuration (Ecuador values pending the regulation
   doc — nothing invented).
7. **What cannabis needs that banana/coffee/cacao did not:** plant/plant-batch granularity; tag
   reconciliation (plant tags → harvest batch → packages); destruction/waste records; quarantine
   states; license-scoped transfers (CAN-F6/CAN-F11); patient-limit retail (CAN-F8); pre-harvest
   compliance sampling [S15]; evidence artifacts per stage.
8. **Hemp pack keys.** Three packs (`hemp_fiber`/`hemp_grain`/`hemp_cbd`) share the `hmp_*` key
   universe (§1.5). How pack selection binds to `Crop.crop_type` (e.g. `hemp` + product profile vs
   distinct crop codes) is an **open decision** for the implementation wave; shared keys must not
   fork (same key = same meaning across packs).

---

## 4. Source register

**Hemp field agronomy**

- [S1] Rutgers Cooperative Extension — Hemp Production for Fiber (FS1343, 2021): https://extension.rutgers.edu/fs1343
- [S2] Rutgers Cooperative Extension — Introduction to Industrial Hemp (FS1312): https://extension.rutgers.edu/fs1312
- [S3] University of Vermont — Field Retting Fact Sheet (2025): https://www.uvm.edu/d10-files/documents/2025-12/Field-Retting-Fact-Sheet-2_0.pdf
- [S4] University of Missouri Extension — Harvesting Industrial Hemp (MX79): https://extension.missouri.edu/publications/mx79
- [S5] Penn State Extension — Industrial Hemp Production: https://extension.psu.edu/industrial-hemp-production
- [S6] Penn State Extension — Mitigating Production Risks in Hemp for Fiber, Grain, and Essential Oils (2024): https://extension.psu.edu/mitigating-production-risks-in-hemp-for-fiber-grain-and-essential-oils
- [S7] Penn State Extension — Industrial Hemp (hub; systems comparison): https://extension.psu.edu/hemp
- [S8] University of Nebraska-Lincoln CropWatch — Hemp Production for Fiber or Grain (rev. 2020): https://cropwatch.unl.edu/2019/hemp-production-fiber-or-grain/
- [S9] Ohio Department of Agriculture — Types of Hemp Crops: https://agri.ohio.gov/divisions/hemp-program/resources/types-of-hemp
- [S10] Manitoba Agriculture — Industrial Hemp Production and Management: https://www.gov.mb.ca/agriculture/crops/crop-management/hemp-production.html
- [S11] Oklahoma State University Extension — Agronomic Considerations for Industrial Hemp Production (2019): https://extension.okstate.edu/fact-sheets/agronomic-considerations-for-industrial-hemp-production.html
- [S12] Purdue/Alberta — Industrial Hemp Harvest and Storage: https://ag.purdue.edu/hemp-project/processing/_docs/hempharveststorage.pdf
- [S13] Rutgers/SARE — New Jersey Commercial Hemp Field Production Guide (2021): https://sare.rutgers.edu/pdfs/New%20Jersey%20Commercial%20Hemp%20Field%20Production%20Guide.pdf
- [S14] Parkland Industrial Hemp Growers — Grain Harvest Tips (incl. pathogen limits): https://www.pihg.net/grain-harvest-tips
- [S15] BioResources — A critical review of industrial fiber hemp anatomy, agronomic practices, and valorization (2025): https://bioresources.cnr.ncsu.edu/resources/a-critical-review-of-industrial-fiber-hemp-anatomy-agronomic-practices-and-valorization-into-sustainable-bioproducts
- [S16] Ohio State FABE-0561 — Techno-Economic Analysis of Hemp Production, Logistics and Processing (2025): https://ohioline.osu.edu/factsheet/fabe-0561
- [S17] University of Vermont — 2025 Industrial Grain Hemp Variety Trial (2026): https://www.uvm.edu/d10-files/documents/2026-06/2025-Grain-hemp-VT-report.pdf

**Cannabis post-harvest (drying / curing / storage)**

- [S18] University of Saskatchewan, Gardening at USask — Drying Cannabis: https://gardening.usask.ca/articles-and-lists/articles-cannabis/drying-cannabis.php
- [S19] University of Saskatchewan, Gardening at USask — Flowering (growth cycle): https://gardening.usask.ca/articles-and-lists/articles-cannabis/articles-growth-cycle/flowering.php
- [S20] Trimleaf — Drying and Curing Cannabis: Harvest-to-Jar Workflow (cites Baek et al. 2025; Das et al. 2022; WAC 314-55-102): https://trimleaf.com/blogs/guides/complete-guide-drying-curing-cannabis
- [S21] ScienceDirect — Industrial drying of cannabis using tray and hang air-drying systems (2026): https://www.sciencedirect.com/science/article/pii/S2214786126000422
- [S22] CurePuck — The Ultimate Nerd's Guide to Curing Cannabis (2026): https://curepuck.io/wp-content/uploads/2026/03/The_Ultimate_Nerds_Guide_to_Curing_Cannabis_Revised_ENG_January_2026.pdf
- [S23] Terps USA — Cannabis Curing: Humidity, Temperature and Time (measurement rigor): https://terpsusa.com/blogs/cannabis-drying-curing/cannabis-curing-humidity-temperature-time
- [S24] Greenhouse Canada — Quality post-harvest practices for cannabis (2022): https://www.greenhousecanada.com/quality-post-harvest-practices-for-cannabis
- [S25] MJBizDaily — Drying and curing best practices to improve marijuana flower (2024): https://mjbizdaily.com/news/drying-and-curing-best-practices-to-improve-cannabis-flower/397447
- [S26] PMC — Postharvest Operations of Cannabis and Their Effect on Cannabinoid Content: A Review (2022): https://pmc.ncbi.nlm.nih.gov/articles/PMC9404914
- [S27] ASTM D8197-22 — Standard Specification for Maintaining Acceptable Water Activity (0.55–0.65) for Dry Cannabis Flower: https://store.astm.org/d8197-22.html

**GACP / quality systems**

- [S28] WHO — Guidelines on good agricultural and collection practices (GACP) for medicinal plants (2003, ISBN 9241546271): https://www.who.int/publications/i/item/9241546271
- [S29] WHO GACP (full text PDF): https://iris.who.int/server/api/core/bitstreams/a00d3219-ed33-436a-be13-e3f00763f874/content
- [S30] FAO — GACP for Medicinal Plants: Illustrated Booklet for Farmers and Collectors (2011): https://coin.fao.org/coin-static/cms/media/8/13069087097420/trainers_manual_on_gacp_for_medicinal_plants1_latest.pdf
- [S31] EMA/HMPC — Guideline on GACP for starting materials of herbal origin, Rev. 1 (EMA/HMPC/246816/2005 Rev. 1, 2025): https://www.ema.europa.eu/en/documents/scientific-guideline/guideline-good-agricultural-collection-practice-gacp-starting-materials-herbal-origin-revision-1_en.pdf
- [S32] EUROPAM — Guidelines for Good Agricultural and Wild Collection Practice (GACP-MAP, 2022): https://www.europam.net/wp-content/uploads/2022/11/EUROPAM-GACP-2022.pdf
- [S33] EUROPAM — Practical GACP Implementation Guide (2016): https://www.europam.net/wp-content/uploads/2020/04/EUROPAM_Practical_GACP_Implementation_Guide.pdf
- [S34] TNAU Agritech Portal — Good Agricultural Practices, medicinal crops: https://agritech.tnau.ac.in/gap_gmp_glp/gap_medicinal%20crops.html

**Controlled-environment production & harvest timing**

- [S35] Handbook of Cannabis Production in Controlled Environments (2022, preview): https://api.pageplace.de/preview/DT0400.9781000599466_A42944221/preview-9781000599466_A42944221.pdf
- [S36] Ahrens (2024), Univ. of Guelph — Controlled environment drug-type cannabis production (photoperiod/fertigation): https://atrium.lib.uoguelph.ca/server/api/core/bitstreams/ad6c8f74-5e18-4990-be0d-4babd6c95a62/content
- [S37] Ohio State Ohioline ANR-99 — Ever-Evolving Aspects of Cannabis Production (2021): https://ohioline.osu.edu/factsheet/anr-99
- [S38] Methods in Enzymology — Controlled environments for cannabis cultivation to support "omics" research studies and production (2023): https://www.sciencedirect.com/science/chapter/bookseries/abs/pii/S0076687922002920
- [S39] Resource Innovation Institute — Automation & Controls for Cannabis Cultivation (2021): https://resourceinnovation.org/wp-content/uploads/2021/09/RII-Controls-BPG.pdf
- [S40] GrowerTalks — Growth & Flowering (photoperiod, light leaks): https://www.growertalks.com/Article?articleid=25850
- [S41] Univ. of Guelph — Horticultural Management and Environment Control Strategies for Cannabis (2022): https://atrium.lib.uoguelph.ca/server/api/core/bitstreams/823c9974-ad4e-4de7-9e6d-ec91e55fbc37/content
- [S42] Clemson University — Horticultural Strategies to Improve Yield and Efficiency for Controlled-Environment Cannabis Production (2026; flush + photoperiod trials): https://open.clemson.edu/cgi/viewcontent.cgi?article=5181&context=all_dissertations
- [S43] Plants (MDPI) — Is Twelve Hours Really the Optimum Photoperiod for Promoting Flowering in Indoor-Grown Cultivars of Cannabis sativa? (2023): https://www.mdpi.com/2223-7747/12/14/2605

**Harvest maturity**

- [S44] Plants (MDPI) — Determination of Optimal Harvest Time in Cannabis sativa L. Based upon Stigma Color Transition (2025): https://www.mdpi.com/2223-7747/14/10/1532
- [S45] Journal of Cannabis Research — Glandular trichome development, morphology, and maturation… (2023): https://link.springer.com/article/10.1186/s42238-023-00178-9
- [S46] HortScience — Optimal Harvest Timing: Quantifying Temporal Changes in Dry Mass and Tissue Cannabinoids (2025): https://doi.org/10.21273/HORTSCI18415-24
- [S47] Plants (MDPI) — Bracts, Buds, and Biases: Uncovering Gaps in Trichome Density Quantification (2025): https://www.mdpi.com/2223-7747/14/14/2220
- [S48] ScienceDirect — Characterization of trichome phenotypes to assess maturation and flower development (2023): https://www.sciencedirect.com/science/article/pii/S2772375522000764
- [S49] MJBizDaily — Cannabis offers cues when it's time to harvest — along with historical data and testing (2023): https://mjbizdaily.com/news/cues-historical-data-and-testing-help-time-cannabis-harvest/374159

---

## 5. Open questions

1. Pack selection binding: `hemp_fiber`/`hemp_grain`/`hemp_cbd` as pack keys vs one `hemp` pack with
   product profiles — decide with the implementation wave (shared `hmp_*` keys frozen either way).
2. Ecuador THC threshold + which segments are legal — pending
   `docs/plans/2026-12-08-cannabis-regulation-and-lab-research.md` (parameterized until then).
3. `destruction` CTE + manifest (CAN-F3) needs a catalog addition — coordinate via A2A claim before
   editing `apps/traceability/domain/catalog.py`.
4. Patient/customer-limit retail (CAN-F8) modeling vs `docs/09` privacy rules.
5. Dual-purpose fiber+grain: merged operator pack vs instantiating both packs on one crop season.
