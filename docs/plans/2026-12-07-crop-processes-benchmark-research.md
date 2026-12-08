# SPDX-License-Identifier: Apache-2.0

# Crop Process Chains, Software Benchmark & Standards Research

**Project:** SomaFoodTracking — farm-to-fork crop traceability platform (ISO-compliant process document + Django implementation input)
**Date:** 2026-12-07
**Scope:** (1) complete production process chains for export banana, coffee (Arabica & Robusta) and cacao; (2) benchmark of crop/farm-management software; (3) record/stage-relevant standards (FSMA 204 CTE/KDE, GS1 EPCIS/produce traceability, ISO 22000/22005, GLOBALG.A.P. IFA + GRASP).
**Evidence rule:** every process detail in this document is traceable to a numbered source [S#] (Section 8). No stage has been invented; where sources disagree (e.g. fermentation duration), the range and both sources are shown.

---

## 0. Conventions

### 0.1 Stage keys

Canonical stage keys are `snake_case`, prefixed per crop (`ban_`, `cof_`, `cac_`). They are the recommended Django model/enum identifiers for the `CropProcessStage` catalogue.

### 0.2 CTE / KDE codes (used in the stage tables)

| Code | Meaning |
|---|---|
| `P` | Pre-harvest record (not an FSMA 204 CTE, but required by GLOBALG.A.P./GS1 as production-input record) |
| `H` | Harvest CTE (21 CFR §1.1325(a)) |
| `C` | Cooling CTE (§1.1325(b)) |
| `IP` | Initial packing CTE (§1.1330) — traceability lot code (TLC) assigned |
| `S` | Shipping CTE (§1.1340) |
| `R` | Receiving CTE (§1.1345) |
| `T` | Transformation CTE (§1.1350) |
| `Q` | Quality/processing record (ISO 22000/22005, GLOBALG.A.P. — not an FSMA CTE) |

### 0.3 Regulatory applicability — important accuracy note

Per the FDA **Food Traceability List** [S48]:

- **Banana is NOT on the FTL.** The "Tropical tree fruits (fresh)" entry explicitly *"Does not include non-tree fruits such as bananas…"* [S48][S49].
- **Coffee beans and cocoa beans are NOT covered** — both appear in the "rarely consumed raw" list of 21 CFR 112.2(a)(1) and are exempt under 21 CFR §1.1305(e) [S48].
- Therefore, for the three crops of this document, the FSMA 204 CTE/KDE framework is applied **voluntarily, as the traceability data model** (aligned with GS1 and GLOBALG.A.P. requirements), not as a legal mandate for the raw commodities. Fresh-cut banana or fresh-cut banana-containing products would fall under "Fruits (fresh-cut)" and would be covered [S48]. The Django implementation should implement full CTE/KDE capture regardless, since export buyers (esp. US) increasingly require FSMA-204-shaped data, and the same schema serves ISO 22005/GS1.

---

## 1. BANANA — export dessert banana (Cavendish/Grand Naine/Valery)

### 1.1 Chain summary

Standard export chain: **nursery → planting → desuckering → deleafing → flowering/bunching → bagging → propping → harvest → dehandling → washing/delatexing → crown treatment → grading/packing → palletizing/cooling → refrigerated export → ripening → distribution**. The plant cycle is: flowering initiated 9–12 months after planting; fruit fill 90–120 days (≈3–4.5 months) from bunch emergence to harvest; the pseudostem fruits once and dies; ratoon "follower" suckers continue the cycle at 7–10 month harvest intervals [S17][S18][S4][S20].

### 1.2 Stage table

| # | Stage key | Name | What physically happens | Duration / timing | Key quality & control parameters | Roles | CTE / KDE |
|---|---|---|---|---|---|---|---|
| 1 | `ban_nursery_propagation` | Nursery & planting material production | Planting material produced either from **in-vitro/meristem tissue-culture plantlets** (lab → nursery hardening) or from **sword suckers/corms** extracted from pest- and disease-free mother blocks/seedbeds; corms cut to seedpiece (base diameter ≥ ~15 cm / 6 in), roots trimmed for inspection [S1] | Nursery stage; material used as soon as hardened & pest-free; extract→plant interval kept minimal (protect from sun) [S1] | Variety/clonal identity (Cavendish AAA), freedom from TR4/BBTV and nematodes/weevil damage; corm integrity; sanitation of tools [S1] | Nursery technician, agronomist, phytosanitary inspector | `P` — planting-material lot ID, source nursery, variety, plant-health certificate (GS1 F&V guideline: capture seed/planting inputs) [S52] |
| 2 | `ban_planting_establishment` | Planting & stand establishment | Land prepared; planting holes laid out by rope at set spacing; seedpiece placed ≥5 cm deep, oriented so followers emerge predictably; hole tamped to remove air pockets; 1 kg compost/hole where used; watered 2–3 days after planting; **replanting inspection at 3 weeks** replacing failures (normal loss 2–3%) [S1] | Planting → first flowering: 9–12 months [S18][S20] | Planting density (1,500–3,000 production units/ha) [S17]; soil moisture at planting; gap rate ≤3% [S1] | Planting crew, farm manager | `P` — field/growing-area ID, planting date, plant population, material lot (KDE base for later harvest records: "name of the field… used by the grower") [S49] |
| 3 | `ban_desuckering` | Desuckering & follower selection | First selection of daughter/follower suckers at ~2 months; definitive **follower selection at ~5 months**; then cyclical maintenance desuckering every 8–10 weeks removing all unwanted suckers with sharp spade/machete (deep cuts, outside-in), plus dry-leaf sanitation; suckers removed **before 300 mm height** [S1][S17] | Continuous; every 8–10 weeks [S1] | Exactly **one follower per production unit**; sucker height <300 mm [S17]; tool sanitation [S1] | Field worker, plantation supervisor | `P` — activity record: block, date, crew, operation (GLOBALG.A.P. agronomic activity records) [S56] |
| 4 | `ban_deleafing` | Deleafing / leaf sanitation | Senescent, mechanically damaged and diseased leaves removed; healthy leaves trimmed rather than removed when >50% functional leaf area; no leaf parts left touching bunches [S2][S1] | At least monthly rounds; continue within 12 weeks after bunch protection [S1] | Maintain **8–15 functional leaves** [S2] (10–12 at flowering [S17]); ≥6 clean leaves at harvest [S1] | Field worker | `P` — activity record; links to Sigatoka PPP records [S56] |
| 5 | `ban_flowering_bunch_development` | Flowering, bunch development & fruit care | Inflorescence grows up the pseudostem and emerges (≈9–10 months after shoot appearance [S20]); female hands fill into fruit; **deflowering/debudding**: male bud removed when the "false"/deformed hand appears (prevents cigar-end rot/bugtok), floral relics and bracts removed, deformed fingers removed; bunch spray against fruit pests at weekly intervals until bud removal [S1][S3] | Bunch emergence ("shooting") → harvest: **90–120 days** [S4]; cultivar maturity indices e.g. Grand Naine ≈4 mo 13 d from shooting [S3] | Days-from-shooting counter; hand count; bunch-spray schedule [S3]; fruit-fill 3–4.5 months (up to 6 in cool climates) [S17] | Field worker, agronomist | `P` — flowering/shooting date per bunch (basis of harvest-age estimate), bunch count, PPP records [S1][S56] |
| 6 | `ban_bunch_bagging_tagging` | Bunch bagging & ribbon tagging | Perforated polyethylene bunch cover placed when the last hand appears (sun/pest/injury protection; ventilation so bunch temperature rise ≤5%); **colour plastic ribbon tied at bunch bottom coding the week of bagging** — the farm's harvest-age calendar (e.g. bagged in week 1 checked from week 10, harvested at latest week 14) [S1][S3][S20] | Bagging → harvest: ≈10–14 weeks by calendar [S20] | Ribbon colour = week code; bag ventilation; no pressure on first hands [S1] | Field worker | `P`/pre-lot — **bunch tag ID (ribbon)**, bagging date, block, planned harvest week; ribbon reconciliation at harvest is a documented control [S1] |
| 7 | `ban_propping` | Propping (bunch support) | Bearing plant supported with 1–2 wooden/bamboo props (V-forked pole placed under the bunch or along the pseudostem, or double-pole X) to prevent **doubling (pseudostem break), snap-off (corm break) and toppling/uprooting**; props kept clear of fruit to avoid scarring [S15][S16][S3][S43b] | From bunching until harvest | Prop position vs peduncle; bunch weight; wind exposure [S15][S16] | Field worker | `P` — activity record |
| 8 | `ban_harvest_bunch_cutting` | Harvest (bunch cutting) | Maturity verified (days from shooting + finger fullness; export caliper: middle finger of 2nd hand 38–46 mm, 1/32-in caliper [S3]; "three-quarters full" angularity [S4]); **field ripening test**: lateral finger from 2nd hand split — pulp must be whitish & odourless [S1]; pseudostem nicked/cut in one stroke 20–35 cm above top hand, bunch caught on padded shoulder/pad, 30 cm peduncle retained; transported by cableway or padded trailer (never on soil); ribbons collected and reconciled against bagging records; non-spec bunches rejected with cause logged [S1][S4][S3] | One event per bunch; weekly harvest rounds by ribbon code | Maturity index, caliper mm, ripening-test result, bunch weight, latex flow ceased before handling (~15 min) [S4] | Harvester (cutter + helper/backer), quality inspector, farm supervisor | **`H`** — commodity + variety (Cavendish), quantity (bunches), farm location + field/growing-area name, harvest date, immediate recipient (packhouse), ref. document; ribbon/tag reconciliation [S49][S50] |
| 9 | `ban_dehandling` | Dehandling (packhouse) | Bunches counted by ribbon colour and pre-washed under pressure; **deflowering** on the cable; **dehanding** in a tank of clean/disinfected water with a sharp curved dehanding knife, apical→basal hands, cutting smooth crowns; hands pre-classified large/medium/small into separate tubs; bunches failing spec rejected [S1][S3] | Same day as harvest; minutes per bunch | Knife sharpness/stainless; water cleanliness; no hand-to-hand impact [S1][S3] | Packhouse line worker, receiving inspector | Feed into **`IP`** — receipt data if tracked as raw commodity: date received, quantity, harvester business name & phone, farm + field (cf. §1.1330(a)) [S49] |
| 10 | `ban_washing_delatexing` | Washing, brushing & delatexing | Hands/clusters washed in flowing clean water to remove dirt and coagulate latex; latex drained ~10 min; second tank with **alum (≈1%)** or **sodium hypochlorite 75–125 ppm** for delatexing/disinfection [S3][S13]; ≥15 min full immersion for latex removal [S1]; optional foam/soap rub then rinse for peel cleanliness; water must flow to avoid spore build-up [S13] | 15–30 min immersion | Active chlorine 75–125 ppm [S3] / 1–2 mg/L active chlorine in bath water [S10]; alum ≈1% [S13]; water change frequency; potable water [S14] | Packhouse line worker, QA | `Q` — water quality/treatment record (KDE under GLOBALG.A.P. postharvest-treatment records) [S56] |
| 11 | `ban_crown_treatment` | Crown treatment (crown-rot control) | Crowns trimmed with clean stainless blade — **wide, even crown cut** (torn/rough crowns raise rot incidence); postharvest **fungicide dip/spray immediately after washing** (thiabendazole/benomyl/imazalil; e.g. Bavistin 1.5 g/L for 3–5 min [S13], 0.1% approved fungicide dip [S14]); treated fruit air-dried (not wiped); clean station, waste kept away; trimming in a clean environment vs field cuts crown-rot incidence substantially [S11] | Immediately after wash; **delay after crown trimming increases rot** [S11] | Active ingredient & dose; dip concentration/time; crown-cut quality; station sanitation; bath-water spore load [S10][S11] | Packhouse line worker, QA, phytosanitary officer | `Q`/`IP` input — postharvest treatment record (product, AI, dose, date) — FV-GFS 32.02.01 covers PPP **and postharvest treatments** [S56] |
| 12 | `ban_grading_cluster_packing` | Grading, cluster formation & box packing | Fingers selected 1-by-1 on tables against brand spec (diameter, length, quality); clusters formed compactly (3–7 fingers, crown retained); weighed/calibrated by size; packed in lined fibreboard boxes with paper pads separating 4–6 rows (~13–18 kg/box per market spec); liner bag fitted [S1][S3] | Continuous line throughput; same-day | Size grade (caliper), box weight & count, defect limits (no bruising, clean cut crown, no malformation) [S12][S3]; brand/market spec [S1] | Packers, graders, line supervisor | **`IP`** — TLC assigned (GTIN + batch/lot): product description, packed quantity, packing location (TLC source), date of initial packing, input links to harvest lots, ref. document (cf. §1.1330) [S49][S51] |
| 13 | `ban_palletizing_cooling` | Palletizing & cooling | Boxes palletized (e.g. 54 boxes/pallet [S1]); pallets loaded into refrigerated containers/rooms with airflow channels; **fruit cooled to 13–14 °C** as soon as possible after packing [S10]; temperature logger installed in the stow [S1] | Cooling within hours of packing; hold 13–15 °C [S1] | Pulp/room temperature 13–14 °C (transport/storage optimum 13–14 °C [S5]); stacking pattern for airflow; no sun exposure [S12] | Packhouse logistics, QA | **`C`** — cooling location, date of cooling, commodity, quantity, farm of harvest, immediate recipient (cf. §1.1325(b)) [S49][S51] |
| 14 | `ban_export_transport` | Refrigerated export transport | Reefer containers stowed for uniform air circulation; temperature maintained **13.5–15 °C** (13–14 °C typical setpoint) in transit to keep fruit green; CA (low O₂/high CO₂) optional; shipping documents: bill of lading, phytosanitary certificate, GLOBALG.A.P. certificate, commercial invoice [S1][S14][S4] | Sea transit ≈10–21 days depending on market | Container temperature logged continuously; ethylene exclusion; arrival maturity (green, hard) [S1][S5] | Exporter logistics, shipping line | **`S`** — TLC, quantity, product description, ship-from, ship-to (immediate subsequent recipient), ship date, TLC source, ref. document (§1.1340); EPCIS `shipping`/`transporting` events [S49][S51] |
| 15 | `ban_ripening` | Controlled ripening | At destination ripening facility: inspect grade & pulp temperature (14 °C), load forced-air ripening rooms; equilibrate pulp to 14–18 °C; **apply ethylene 100–150 ppm for 24–48 h at 15–20 °C, RH 90–95 %, CO₂ kept <1 %** (CO₂ >1 % inhibits ripening); ventilate room after gassing; hold on schedule (4-day at 18 °C down to 8-day at 14.5 °C programs) until colour stage 3–4; then cool to 14 °C [S5][S6][S7][S8][S9] | 4–10 days total [S7] | Ethylene ppm & exposure hours; **pulp temperature ≤20 °C**; CO₂ <1 %; RH 90–95 %; colour stage scale 1–7 (deliver at 3–4) [S6][S7][S9] | Ripening technician | `T` (voluntary model) — ripening program ID, input box-lot → output lot, ethylene/temperature log; FTL-excluded but modeled for chain continuity [S48] |
| 16 | `ban_dispatch_distribution` | Dispatch to retail / repacking | Ripened fruit dispatched to DC/retailers at colour stage 3–4 (≈2 days before colour break) [S9]; optional repack into consumer bags (new lot per FSMA/GS1 repack rules); sale at POS | ~1–3 days post-program | Colour stage, delivery temperature, remaining shelf life [S9] | Distributor, retailer | **`S`/`R`** + repack = **`T`** (new TLC linked to inputs) [S49][S52] |

### 1.3 Banana critical-control notes (for the process document)

- **Crown rot** (fungal complex on the wound left by cluster cutting) is the key postharvest quality risk; symptoms develop during shipping/ripening. Integrated control: deflowering, clean trimming, chlorinated bath water (1–2 mg/L active chlorine [S10]; efficacy of chlorination alone is documented as controversial [S11]), prompt fungicide treatment after trimming, station hygiene, prompt cooling to 13 °C [S10][S11].
- **Harvest-age control** (ribbon colour code + days-from-shooting + caliper) prevents premature ripening in transit — the master data element linking field to packhouse is the **bunch tag/ribbon** [S1][S20].

---

## 2. COFFEE — Arabica (Coffea arabica) & Robusta (Coffea canephora)

### 2.1 Chain summary

Field: **nursery → shade establishment → planting → establishment care → fertilization → pruning/desuckering → shade management → flowering/fruit development → pest & disease management → selective harvest**.
Post-harvest (full-washed): **reception/floatation → pulping → fermentation → washing/grading → drying → resting → hulling → cleaning/sorting/grading → storage → export**. Natural (dry) and pulped-natural (honey) variants are noted in-stage [S21][S23]. Green coffee is targeted at **11–12 % moisture** for storage/export [S21][S23][S25].
Species difference: cherry takes **6–8 months (Arabica) to 8–11 months (Robusta)** from flowering to ripe cherry [S34][S33]; Arabica is self-compatible, Robusta is a self-incompatible out-crosser (clonal blocks need mixed clones) [S34].

### 2.2 Stage table

| # | Stage key | Name | What physically happens | Duration / timing | Key quality & control parameters | Roles | CTE / KDE |
|---|---|---|---|---|---|---|---|
| 1 | `cof_nursery_propagation` | Nursery & seedling production | Seeds from certified sources sown in germination beds (under plastic/jute for 3 weeks, then shade) then transplanted to polybags; shade maintained; fertilization per growth stage; pest/disease scouting (damping-off, brown eye spot); **sun-hardening: shade gradually removed ~2 months before field planting** [S28][S31][S27] | Seedlings to planting: up to ~1 year; transplant-ready at 30–40 cm with 1–2 pairs primary branches [S31] | Substrate pH 5.4–6.8 (5.6–6.2 germination), EC 0.5–3 mS/cm [S28]; light 20–40 % at germination [S28]; 50 % shade net for hardening [S31]; 3–4 (clonal cuttings) / 4–6 (seed) pairs of true leaves [S30] | Nursery manager, technician | `P` — seed/planting-material lot, variety (e.g. Batian, Ruiru 11, clone code), nursery certification, sowing date [S52] |
| 2 | `cof_shade_establishment` | Shade-tree establishment | Shade trees established **at least 1 year before coffee planting**; rows throughout the garden; in agroforestry: ~8×8 m (Arabica) / ~6.5×6.5 m (Robusta) or one shade row per 4 coffee rows; alternative temporary shade (banana) at 6×6 m [S30][S32] | ≥1 year before planting; permanent | Shade-tree species/spacing; canopy height kept ≤4–5 m [S30] | Farm manager, extension officer | `P` — field map, shade-tree inventory |
| 3 | `cof_field_planting` | Field planting | Holes prepared and pegged; planted at start of main rains within 2–3 weeks of onset, morning/late afternoon; seedling soaked, pot removed without disturbing roots, collar at soil level (no deep planting), TSP/SSP/DAP handful in root zone away from stem, firm soil, temporary shade + mulch ring (not touching stem), watering; **gap replanting to full stand** [S30][S31] | Planting → first commercial crop: production profitable from ~5th year (first flowers in 3rd year) [S35] | Planting depth; fertilizer placement; mulch; survival/gap % [S30][S31] | Planting crew | `P` — field/growing area, planting date, plant population, material lot |
| 4 | `cof_field_establishment` | Young-block establishment care | Mulching (moisture, weed, temperature moderation), watering in dry spells (≈2×/week), hand weeding (half-moon hoe), pest checks [S31] | First 1–2 years | Mulch not touching stem; irrigation frequency [S31] | Field worker | `P` — activity records |
| 5 | `cof_fertilization` | Fertilization & nutrition | Programmed applications by age/season — e.g. 50 g CAN/seedling at 6 months, 80 g NPK 17:17:17/tree after 1 year [S31]; Robusta programs include lime where soil pH <5.5 plus organic manure pre-plant and split N applications [S27]; foliar feed after 4 months in nursery [S31] | 2–4 rounds/year by program | Dose per tree/ha; soil pH; split timing vs rainy season [S27][S31] | Field worker, agronomist | `P` — fertilizer application records (product, rate, date, block) [S56] |
| 6 | `cof_pruning_desuckering` | Pruning & desuckering | Systems: **single- vs multi-stem; capped vs uncapped (free growth)**; main pruning regulates primaries (max 3–4 stems/tree), tipping at ~1.8–2.1 m, secondary pruning (laterals carry 2 crops then removed), removal of dry/interlocking/inward branches, bearing-height maintenance (4.5–5.5 ft by zone) [S31]; **desuckering** removes water shoots with secateurs while young; every 2 months (capped) or 3–4 months (uncapped) [S31]; stumping of old unproductive stems; pruning after main harvest, before flowering [S32] | Annually + regular sucker rounds | Stem count; bearing height; cut hygiene (pruning saw) [S31][S32] | Pruning crew, supervisor | `P` — activity records (operation, block, date, crew) |
| 7 | `cof_shade_management` | Shade management | Shade trees pruned/thinned at start of rains for aeration & light (limits coffee leaf rust and twig borer); kept ≤4–5 m; avoid over-shading (internode elongation, lower yield) [S30][S32] | 1–2×/year | Canopy density; tree height [S30] | Field worker | `P` — activity records |
| 8 | `cof_flowering_fruit_development` | Flowering & cherry development | First rains after dry spell trigger mass flowering (white jasmine-scented flowers, last days); fruit develops over **6–8 months (Arabica) / 8–11 months (Robusta)** to bright-red cherry; staggered flowering means green, yellow, red, overripe cherries coexist [S34][S37][S35][S36] | Flowering → ripe cherry: 6–11 months by species | Flowering dates (harvest forecasting); cherry-development duration [S34] | Agronomist | `P` — flowering date records per block (harvest forecasting) |
| 9 | `cof_pest_disease_management` | Pest & disease management (IPM) | Monitoring & control of **coffee leaf rust (Hemileia)**, **coffee berry borer (CBB)**, black coffee twig borer, root mealybug, brown eye spot; cultural controls (sanitation picking of overripe/raisin cherries, pruning, shade balance), chemical control per label; harvest frequency used as CBB life-cycle break [S30][S31][S36] | Continuous; peak around harvest | PPP records (see FV-GFS 32.02.01 fields [S56]); PHI compliance; scouting thresholds | IPM scout, agronomist, applicator | `P` — **PPP application record**: crop/variety, location (farm+field), exact dates, trade name + AI, PHI, amount & rate, equipment, reason (target pest), applicator, authorizer, weather at application [S56] |
| 10 | `cof_harvest_picking` | Harvest (selective picking / stripping) | **Selective hand-picking** ("priming") of only bright-red ripe cherries — the quality method; repeated every 7–14 days; first pass "fly picking"; 4–6 main pickings at 10–15-day intervals + final strip of remaining cherry (CBB sanitation) [S33][S38][S36]; strip-picking (all cherries at once) and mechanical harvesting used for Robusta/flat terrain; cherries kept out of sun, in clean bags (never fertilizer bags), **processed same day** [S21] | Harvest window ≈10–12 weeks; ripe cherry at peak weight [S37][S36] | Ripe = deep red/glossy; unripe left on tree (does not ripen post-harvest); overripe/raisin picked separately; picker technique (twist, no peduncle damage) [S36][S38] | Pickers (paid per kg), harvest supervisor | **`H`** — commodity (coffee, species/variety), quantity (kg cherry), farm + field, harvest date, immediate recipient (wet mill/station), ref. document [S49]; picker/crew record |
| 11 | `cof_cherry_reception_sorting` | Reception, floatation & pre-cleaning | Cherries delivered to wet mill **ideally within 8 h of picking** [S23]; weighed; hand sorting of debris; **floatation/siphon tanks** separate light/floaters (insect-damaged, empty, dry cherries) and stones; size grading/winnowing optional [S23][S21] | Same day | Delivery time cherry→mill; floaters %; clean water [S21][S23] | Mill operator, weigher | `Q`/pre-`IP` — reception record: kg received per lot/day, farmer/plot source, floaters % (internal traceability) |
| 12 | `cof_pulping` | Pulping (depulping) | Mechanical pulper removes exocarp + pulp, leaving beans in mucilage (parchment); unripe-cherry separation where fitted; pulper adjusted to cherry size to limit pulper cuts [S21][S23] | Same day as reception | Pulper calibration; pulper-cut %; water use 2–10 L/kg cherry (full-wash) [S21] | Mill operator | `T`-adjacent (wet-mill internal transformation; lot continuity kept) |
| 13 | `cof_fermentation` | Fermentation (mucilage breakdown) | Parchment in fermentation tanks; microbial breakdown of mucilage; **10–48 h typical (commonly 12–36 h)** depending on altitude/temperature; controlled by feel test (parchment rubs clean = done), smell, tank temperature; semi-wash (demucilager) skips fermentation entirely [S23][S26][S21] | 10–48 h (full-wash); 0 h (semi-wash) | Duration; ambient/water temperature; **over-fermentation → sour/off flavours** [S23]; clean tank paint/water [S22] | Mill operator, quality supervisor | `Q` — fermentation record: tank, start/end time, duration, temperature/feel test result (lot-linked) |
| 14 | `cof_washing_grading` | Washing & water grading | Parchment washed in concrete channels with paddles to remove all fermented mucilage; **re-graded by weight/density in channels** (heavier = better); soaking where practiced [S22][S21] | 1–2 h | Water cleanliness; grade separation by density [S22] | Mill operator | `Q` — wash record; grade streams become separate sub-lots |
| 15 | `cof_drying` | Drying (patio / raised bed / mechanical) | Parchment dried on concrete patios, tarps or raised mesh tables, raked/turned continuously; **8–15 days to 11–12 % moisture** (mechanical dryers ≈40 °C max) [S23]; Kenya staged protocol: skin drying (55→45 % MC), white drying (44→35 %, shaded 10:30–15:00 on hot days), soft black (35→25 %, sun only, 48–50 h), hard black (25→12 %), conditioning (12→11 %) [S22]; naturals (whole cherry) dry 14–21 days (18–20 days [S21]); cover against rain/night dew (rewetting → mould) [S21][S23] | 8–15 days parchment; 14–21 days cherry | **Target moisture 11–12 %** (10–12 % per CQI [S25]; parchment "jade green" bean, bite test [S21]); drying rate (too fast → cracked parchment; too slow → fermented/mouldy); bean temp ≤40 °C mechanical [S23] | Dryer operator, farm workers (turning shifts) | `Q` — drying record: method, start/end, turning log, **final moisture % (moisture meter)**, lot ID |
| 16 | `cof_resting_conditioning` | Resting / curing | Dried parchment (or natural cherry) rested in silos/bags to homogenize moisture and improve cup; **15–60 days** (naturals longer) [S23] | 15–60 days | Moisture uniformity; ventilation; mould risk if MC uncontrolled [S23] | Warehouse operator | `Q` — storage/conditioning record |
| 17 | `cof_hulling` | Hulling / milling | Huller removes dry parchment + silver skin (or the whole dried husk for naturals); machine calibrated to bean size; over-dry beans break, wet beans crush; winnowing of remaining husk [S21][S23] | Hours (batch) | **Moisture at hulling 11–12 %** (rattle test) [S23]; machine calibration; breakage % [S21] | Mill operator | `T` — hulling input parchment lot → green-bean lot (mass balance: 5 kg cherry → ~1 kg green [S37]) |
| 18 | `cof_cleaning_grading_sorting` | Cleaning, grading & sorting | Air cleaning (dust/husk); **screen sizing** (screens measured in 1/64 in; green beans 12–19 screens) [S23]; density sorting on shaking tables; colour sorting (optical + hand-sorting for defects); foreign-matter/destoning (magnets) [S23][S21] | Hours–days per lot | Screen size distribution; defect counts (black, sour, broken, insect); density bands [S23] | Sorter, machine operator, QC | `Q` — grading record per lot: screen profile, defect counts, density/colour results |
| 19 | `cof_quality_classification` | Quality evaluation & classification | Visual + **cupping** evaluation; classification criteria: processing method, screen size, defect count, altitude, density, region, variety, cup quality [S23]; blending lots to buyer spec (uniform size/density/moisture) [S23] | Per lot/contract | Cup score; defect tolerance per grade (e.g. commercial grades); blend spec [S23] | Q-grader / QC, exporter | `Q` — classification & cupping record; **grade/lot spec becomes the trade item description** |
| 20 | `cof_storage` | Storage of green coffee | Green coffee bagged (jute) or bulk-siloed; stored dry, off the floor, away from odour sources; monitored for moisture and pests; moisture verified with meter before shipment [S23][S21] | Weeks–months | **Moisture 10–12 %** at shipment [S25][S21]; RH/temperature; odour isolation; fumigation records if any [S23] | Warehouse operator | `Q`/`S` prep — inventory lot, storage location, moisture checks |
| 21 | `cof_export_shipping` | Export shipping | Lots containerized (bags or bulk); docs: contract (FCC/CMAA-style grade terms), ICO/phytosanitary certificates, weight & moisture certificate; fungus risk from temp/humidity swings in transit managed [S23] | Transit per destination | Container hygiene; moisture; lot identity maintained [S23] | Exporter logistics | **`S`** — TLC, qty, product description, ship-from/ship-to, date, TLC source, ref. doc (§1.1340) [S49]; EPCIS `shipping` [S51] |

### 2.3 Coffee variant notes

- **Natural (dry) process:** skip 12–14 → dry whole cherry 14–21 days to 11–12 % → hull (removes whole husk) [S23][S21].
- **Pulped natural / semi-wash:** pulping → mechanical demucilaging (no fermentation) → drying [S21][S23].
- Grading/classification stage is common to all variants [S23].

---

## 3. CACAO — Theobroma cacao

### 3.1 Chain summary

**Nursery (seed/clone) → grafting → hardening → planting → shade management → weeding → formative pruning → sanitary pruning → phytosanitary → flowering/pollination → harvest (pod maturity index) → pod breaking → fermentation (5–7 d, turning) → drying (to 6–8 % / ≤7.5 % moisture) → grading (cut test) → bagging/storage → export.** Pods are ready **135–170 days after pollination**; harvest maturity is judged by pod colour change [S44].

### 3.2 Stage table

| # | Stage key | Name | What physically happens | Duration / timing | Key quality & control parameters | Roles | CTE / KDE |
|---|---|---|---|---|---|---|---|
| 1 | `cac_nursery_seedling` | Nursery & seedling production | Healthy pods from high-yielding mother trees (e.g. 50–100 pods/tree/yr; pod ≥350 g, thin husk, >35 bold beans [S44]) opened; **seeds sown immediately after mucilage removal**, shallow horizontal, in black polybags (25×12.5 cm) of forest topsoil [S42][S44]; nursery under ~50 % shade; daily watering, weeding, removal of diseased seedlings (seedling blight = too much shade/wet) [S42] | 3–4 months in bags; 4–6 months to planting [S42][S44] | Shade 50 % (→70 % light before lifting); 10–15 % weak seedlings culled [S42]; pod/seed source identity | Nursery worker, agronomist | `P` — seed lot, mother-tree/clone ID, pod source, sowing date (genetic traceability) |
| 2 | `cac_grafting_clone_production` | Grafting / clonal propagation | **Patch budding or soft-wood (cleft) grafting** of elite clone buds onto 2–3-month rootstock seedlings; graft tied with polythene; scion from approved clone (clonal fidelity for yield/bean size/flavour/disease tolerance) [S43][S42][S44] | Grafted plants ready months later | Clone identity (e.g. NSIC-approved clones [S3b]); graft take %; budwood sanitation [S42] | Grafting technician | `P` — clone code, rootstock lot, grafting date (traceability of planting material) |
| 3 | `cac_hardening_off` | Hardening off | Shade reduced to 20–30 % a few weeks before field planting to acclimatize seedlings to direct sun [S42] | 2–4 weeks | Light level; no wilt [S42] | Nursery worker | `P` — nursery record |
| 4 | `cac_field_planting` | Field planting | Planting at start of wet season with good soil moisture; seedlings (3–4 months, not pot-bound) set with temporary shade (dry palm fronds / banana / Gliricidia); **infilling** of gaps from reserve stock; planting shock avoided (taproot care) [S42] | Planting → first flowering: 2 yrs (clones) / 4 yrs (seedlings) [S44] | Survival %; temporary shade; rainfall timing [S42] | Planting crew | `P` — field/growing-area ID, planting date, plant density, plant material lot |
| 5 | `cac_shade_management` | Shade management | Gliricidia/other shade trees thinned when seedlings 6–9 months; by 3–4 years only **~1 shade tree per 11 cacao trees (≈90/ha)**; temporary food-crop shade (banana) removed 9–12 months after planting in a wet period; mature cacao needs ~75 % sunlight to canopy, ≥10–15 % light filtered by shade, 5–10 % light at ground [S42] | Continuous → thinning at 6–9 months and 9–12 months | Shade %, tree ratio, light penetration [S42] | Farm worker | `P` — activity records |
| 6 | `cac_weeding_slashing` | Weeding & slashing | **Ring weeding** around seedlings (ring diameter = seedling height, 60–100 cm) every 6–12 weeks; slashing between rows before canopy closure; weeds recycled as mulch (without seed heads) [S42] | Every 6–12 weeks | Ring size; mulch practice [S42] | Farm worker | `P` — activity records |
| 7 | `cac_formative_pruning` | Formative pruning / training | Train to **one strong stem**; set first **jorquette at 1–1.5 m** (intercropping) by nipping; retain 4–5 strong fan branches per tier; select one vigorous chupon for next tier; remove competing stems/chupons [S43][S44] | From 6–12 months after planting (jorquetting 6–12 months [S44]) | Jorquette height 1–1.5 m; fan count 4–5; single stem [S44] | Pruning worker, supervisor | `P` — activity records |
| 8 | `cac_sanitary_pruning` | Sanitary & structural pruning (mature) | Annual/periodic pruning: canopy architecture (umbrella/Y, spread 3.8–4.2 m, height 2.7–4 m), removal of dead/diseased branches, excess chupons within 60 cm of jorquette, water shoots, epiphytes, ant nests, rotten pods; **Bordeaux paste on large cuts** to block fungal entry; retain 20–30 leaves per developing pod; done after main harvest (Aug–Sep in India; light pruning mid-season by region) [S44][S43] | 1–3×/year (annual main + light rounds in humid zones [S44]) | Tree height 3.5–4 m [S42]; leaf:pod ratio 20–30; wound treatment [S44] | Pruning worker | `P` — activity records (incl. fungicide paste use) |
| 9 | `cac_phytosanitary_management` | Phytosanitary management | Monitoring/control of **black pod (Phytophthora)**, **cocoa pod borer**, swollen shoot virus, mirids/capsids, rodents/birds; removal & destruction of infected/damaged pods during harvest rounds; hygiene pruning; PPP applications per label [S42][S44] | Continuous; peak with pod load | PPP record fields (FV-GFS 32.02.01 [S56]); infected-pod removal rate; vector control | IPM scout, agronomist | `P` — PPP application record + phytosanitary observations |
| 10 | `cac_flowering_pollination` | Flowering & pollination | Year-round flowering (main flush Dec–Mar under Indian conditions [S44]); tiny flowers on trunk/branches (cushions); pollinated by ceratopogonid midges; fruit development **135–170 days from pollination to mature pod** [S44] | 135–170 days | Flower/cherelle counts; pod-set; weather | Agronomist | `P` — phenology records (harvest forecasting) |
| 11 | `cac_harvest_pod_picking` | Harvest (pod picking) | Maturity judged by **pod colour change** (green→yellow/orange, red→orange; cultivar-specific); ripe pods cut at the stalk with a sharp knife/machete/harvester (never pulled/twisted — flower-cushion damage → canker); harvest rounds every 10–15 days (weekly at peak); diseased/damaged/unripe/overripe pods separated and discarded [S44][S43][S42]; over-ripe pods cause viviparous germination [S44] | Rounds every 10–15 days; pods can stay on tree ~1 month after maturity [S44] | **Pod maturity index = colour (+ days after pollination)**; pod condition; separation of rejects [S44][S46] | Harvest worker (picking rounds), supervisor | **`H`** — commodity (cacao), qty (pods/kg wet beans), farm + plot, harvest date, immediate recipient (breaking/fermentation site), ref. doc [S49] |
| 12 | `cac_pod_breaking` | Pod storage & pod breaking | Harvested pods may be stored **2–4 days max before opening** (short pod storage promotes pre-fermentation; beyond 4 days degrades quality) [S44]; pods broken crosswise with wooden mallet/machete; beans extracted with placenta/husk removed; husk composted/used as feed [S44] | Breaking within 2–4 days of harvest | Pod storage days; bean separation quality; discard of flat/germinated/mouldy beans [S39] | Bean extractor, supervisor | `Q`/`IP` prep — pod-lot → wet-bean lot: kg wet beans, pod count, opening date (conversion ~25–45 beans/pod [S44]) |
| 13 | `cac_fermentation` | Fermentation | Wet beans loaded into clean, drained, insulated **boxes (or heaps)** within 24 h of pod opening, adequate bean mass for heat build-up, covered with 2+ layers of banana/plantain leaves; exothermic fermentation; **turning schedule: first turn at 24–48 h, then every 2–3 days** (box systems transfer between boxes); monitored daily via temperature, acidity (pH), odour, colour, cut tests; endpoint: **peak 45–50 °C, pH ≈4.5 (from pulp ~3.5), purple → light pink/brown beans, fruity → acetic aroma** [S40][S39][S47] | **5–7 days** typical (Forastero/Trinitario 5–7 d; Criollo 2–3 d) [S41][S40][S39]; >120 h risks over-fermentation [S39] | Temperature peak 45–50 °C [S40][S39]; pH trajectory; turning count/times (e.g. Forastero turns at 48 & 96 h [S47]); min bean mass; no water contact [S39] | Fermentation manager, farm workers | `Q`/`T` — fermentation record per lot: box/heap ID, load time, **turning schedule + times**, daily temperatures, pH, end date, cut-test snapshot |
| 14 | `cac_drying` | Drying (sun / solar / artificial) | Drying begins **immediately after fermentation** to stop fermentation; beans spread ≤3–5 cm thick (≤6 cm / 40 kg wet beans per m² per ICCO), turned 3–4× daily (≈every 2 h daylight, tempered at night), heaped & covered at night/rain; solar dryers/covered platforms for fine flavour (slow, even, 5–7 days); artificial dryers **≤60 °C (UWI)** / bean temp ≤65 °C (ICCO), heat-exchanger type only (no direct-fire smoke → PAH/odour contamination); protected from rodents/birds/livestock, elevated platforms [S40][S39][S41] | Sun: 5–10 days (6–10 d ICCO; 5–7 d fine flavour) | **Moisture endpoint 6–8 %** (UWI) / **≤7.5 %** (ISO 2451) [S40][S39]; drying rate (fast drying traps acid → acidic beans; <6 % → breakage; >8 % → mould/OTA risk) [S45][S39]; layer thickness; turning count | Drying supervisor, farm workers | `Q` — drying record: method, start/end, turning log, **moisture meter readings**, no-mixing-of-stages identification [S39] |
| 15 | `cac_grading_cut_test` | Grading & cut test | **Cut test (ISO 2451:2017): 300 beans cut lengthwise** (FDA method: 100 beans) examined in daylight; defect classes counted: mouldy, slaty, insect-damaged, germinated, flat (+ clusters, broken, smoky); producing-country grades: **Grade I ≤3 % mouldy / ≤3 % slaty / ≤3 % combined insect+germinated+flat; Grade II ≤4 % / ≤8 % / ≤6 %**; moisture ≤7.5 %; bean count grading (Large ≤100, Medium 101–120 beans/100 g); international trade classes via FCC/CMAA contracts (Good fermented ≤5 % slaty / ≤5 % mouldy+insect) [S39][S45][S41] | Per lot, pre-shipment | Cut-test %; moisture; bean count/100 g; foreign matter, odour [S39] | QC grader, warehouse, exporter QC | `Q` — grading record per lot: cut-test counts (300 beans), moisture %, grade assigned, bean count |
| 16 | `cac_bagging_storage` | Bagging & storage | Dried graded beans bagged (jute, standard export bags) or bulk-stored; stored dry, ventilated, off the ground, protected from rain/pests/odours; moisture <8 % maintained to prevent secondary mould/OTA [S39][S41] | Weeks–months | Moisture <7.5–8 %; storage hygiene; lot segregation (no mixing of drying stages/lots) [S39] | Warehouse operator | `Q`/`S` prep — bag/lot IDs, weights, storage location, moisture checks |
| 17 | `cac_export_shipping` | Export shipping | Sampling per **ISO 2292**, moisture per ISO methods; quality claims per **ISO 2451** and FCC/CMAA contract terms; container loading with humidity control (fungus risk from temp swings); docs: contract, certificate of origin, phytosanitary, weight/quality certificate [S39][S41] | Transit per destination | Lot identity; container conditions [S41] | Exporter logistics | **`S`** — TLC, qty, product description, ship-from/ship-to, date, TLC source, ref. doc [S49]; EPCIS `shipping` [S51] |

---

## 4. Benchmark: crop-management / farm-management software

### 4.1 Tool profiles (documented features only)

| Tool | Crop-process modelling | Notable documented features | Source |
|---|---|---|---|
| **Agworld** | Crop plans per field/season; **crop templates** and activity templates; plan → work order → completed record chain | Agronomic planning, budgeting (planned vs actual, cost categories), scheduling (work orders to operators/machines/contractors), accurate spray records (from recommendations), full field histories by season, compliance reports, offline mobile, inventory (Shed add-on) | [S58] |
| **Cropio / Cropwise Operations** (Syngenta; Cropio folded into Cropwise) | Crops, seasons, **production cycles and growth-stage/growth-scale tracking** (per public API docs) | Satellite NDVI monitoring, scouting tasks & reports with threat findings, machinery telematics & task planning, weather, yield/harvest weighings & transport, VRA maps, compliance support (crop-protection records), 80+ integrations | [S66] |
| **Granular** (Corteva) | Workflow templates for standardized agronomic activities tied to fields & seasons | Field/task execution tracking, prescription-to-work tracking, input & spray activity logs, financial planning/profitability, inventory, agronomic reporting roll-up per farm/season, integrations/exports | [S70][S70b] |
| **Conservis** | Production records by field/season/enterprise | True cost of production (field records + inventory + yield), harvest scheduling & grain inventory, integrations (John Deere Ops Center, Climate FieldView, CDMS, DTN), FSA/crop-insurance reporting, ESG metrics (tillage, N, water) | [S63] |
| **Farmable** | Digital twin: farms/fields/blocks (geoshape); jobs by date/block | Spray & fertilizer journals (product, registration no., rate, water volume, equipment, weather, reason), GlobalG.A.P./FSMA 204/EU recordkeeping claims, **QR harvest labels → traceable lot codes linked to field-of-origin**, EPPO crop codes + **BBCH growth stage codes**, scouting/IPM notes, fertilization plans from soil samples, labour/timesheets, weather-aware spraying (Delta-T), offline mobile, enterprise multi-farm portal | [S59] |
| **Ekylibre** (open source, AGPL) | **Activities → Activity productions → Interventions**; annual vs perennial activities; campaigns; **seasons & tactics**; technical itineraries (standard intervention sequences) | Intervention lifecycle (request → planned → done → validated), parameters (targets/inputs/tools/doers/outputs), working zones & periods, cost calculation (input/tool/labour/service; per ha), phytosanitary register export, intervention & traceability book PDF exports, **parcel–product batch traceability**, quality (analyses, observations, incidents, gradings), sensors, AGRO-EDI, plot cartography (PostGIS) | [S61] |
| **Odoo agro addons** (community modules on Odoo Apps) | Crop plans per farm/season; **crop protocols = operations by day after sowing** auto-instantiated as dated tasks; crop-specific workflows (transplanted crops get nursery stage etc.); growth stages with codes (e.g. **BBCH**) and days-from-planting; Kharif/Rabi/Zaid season models | Plots on map (OSM/GPS/GeoJSON), field operations with stock issues (lots), spray records with **PHI/REI enforcement** (harvest before interval requires manager override), field observations → treatment planning, harvest as stock lots traced to plot, cost/ha & yield vs target, EUDR GeoJSON export, field-record PDFs for audits, Odoo Project/Task/Stock/Accounting integration, farmer portals | [S62] |
| **Trimble Ag Software** | Farm recordkeeping across fields/seasons | Field mapping, guidance data management, input tracking, desktop+cloud+mobile integrated | [S69][S70] |
| **Croptracker** | Fruit & vegetable operations: block-level field map, production-practice tracking per block | Spray records (REI/PHI alerts, tank-mix calculator, inventory), harvest yield records (bin-level, block & picker), harvest tags/QR/bin-tagging, **Produce Packing Traceability Records — creates traceability lot codes and records KDEs at CTEs**, processing (cleaning, peeling, drying), storage & receiving records, shipping traceability records (BOL/waybill), labour/punch clock/piece rates, harvest estimates, QC inspection templates, recall report from lot code | [S60] |
| **FarmLogs / Bushel Farm** | Simple field/activity records | Field mapping, activity tracking (planting, spraying, harvest), rainfall history, satellite imagery & crop health, input cost tracking, profit/loss, work orders (paid tiers) | [S64][S65] |
| **SatCrop** (satcrop.be, BE) | Narrow: satellite biomass/N-status models with **crop-stage estimation** | Nitrogen dose calculation, intra-field VRA modulation, wheat/potato focus; **no farm-record or traceability module documented** | [S67] |
| **AgriCircle** (CH) | Field-history oriented precision farming | VRA of herbicides/seeds, field history, data analytics, emissions, ISOBUS interop; documentation is sparse | [S68] |
| **365FarmNet** | Field planning, activity documentation, crop planning | Machinery documentation (ISOXML, mixed fleet), yield analysis, compliance reports, John Deere/AGCO/CLAAS links. **Discontinued 2026-11-30; users migrated to CLAAS connect** | [S64][S65] |

### 4.2 Feature matrix

Legend: **Y** = documented core feature; **P** = partial/narrow/add-on; **–** = not documented publicly. Columns refer to features F1–F16 defined below the matrix.

| Tool | F1 | F2 | F3 | F4 | F5 | F6 | F7 | F8 | F9 | F10 | F11 | F12 | F13 | F14 | F15 | F16 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Agworld | Y | P | Y | Y | Y | Y | Y | Y | P | – | Y | P | Y | P | Y | P |
| Cropio/Cropwise Ops | Y | Y | Y | Y | Y | P | Y | Y | P | – | P | Y | P | P | P | Y |
| Granular | Y | P | Y | Y | Y | Y | P | Y | – | – | Y | P | P | Y | P | Y |
| Conservis | P | – | Y | P | P | P | – | Y | – | – | Y | Y | P | Y | – | Y |
| Farmable | P | Y | Y | Y | Y | Y | Y | Y | Y | – | – | Y | Y | Y | Y | P |
| Ekylibre | Y | P | Y | Y | Y | Y | Y | Y | Y | P | Y | Y | Y | Y | P | Y |
| Odoo agro addons | Y | Y | Y | Y | Y | Y | Y | Y | Y | Y | Y | Y | Y | Y | P | Y |
| Trimble Ag | P | – | Y | P | Y | Y | P | Y | – | – | P | P | P | Y | P | Y |
| Croptracker | Y | P | Y | Y | Y | Y | P | Y | Y | Y | P | Y | Y | Y | Y | Y |
| FarmLogs/Bushel | P | – | Y | P | Y | P | Y | Y | – | – | Y | – | – | P | P | P |
| SatCrop | – | P | P | – | P | Y | – | – | – | – | – | – | – | – | – | P |
| AgriCircle | P | – | Y | P | P | Y | – | P | – | – | – | – | – | – | – | P |
| 365FarmNet (discont. 2026) | P | – | Y | Y | Y | P | – | Y | – | – | P | Y | P | P | P | Y |

**Feature definitions**

| ID | Feature | Notes |
|---|---|---|
| F1 | Crop/season/production-cycle model | Crop plan per field × season; annual vs perennial; rotations |
| F2 | Growth-stage model (BBCH/phenology) | Ordered stages, codes (BBCH/EPPO), days-from-planting, stage observations |
| F3 | Field/plot GIS registry | Boundaries, blocks, maps, area calc, GeoJSON/shapefile |
| F4 | Task scheduling & work orders | Plan→assign→execute→validate; templates; priorities |
| F5 | Spray/PPP records | Product, AI, registration no., rate, dose, equipment, weather, applicator, **PHI/REI** |
| F6 | Fertilizer/nutrition planning | Soil-sample-based plans, split applications, rates |
| F7 | Scouting & observations | Pest/disease/weed/deficiency, photos, GPS, severity → treatment |
| F8 | Harvest/yield records | Yield by block/lot; bins/tags; estimates vs actual |
| F9 | Lot traceability & CTE/KDE capture | Traceability lot codes (GTIN+lot), harvest/cooling/packing/shipping KDEs |
| F10 | Packing/processing records | Transformations, repack, commingling links, processing steps (washing/drying/fermentation) |
| F11 | Cost & budget tracking | Planned vs actual, cost per ha/unit, margins |
| F12 | Labour & equipment records | Time sheets, piece rates, machines/hours |
| F13 | Compliance & audit reporting | GlobalG.A.P., FSMA 204, phytosanitary register, mock recall |
| F14 | Input & product inventory | Stock lots of seed/PPP/fertilizer; auto-decrement on use |
| F15 | Offline mobile capture | Field data entry without connectivity |
| F16 | API / integrations | Import/export, machinery (ISOBUS/ISOXML), ERP links |

### 4.3 Must-have feature set for a complete crop-process module (SomaFoodTracking)

Derived from the convergence of the strongest tools (Agworld, Farmable, Croptracker, Ekylibre, Odoo addons) plus standards demands:

1. **Crop/season model with canonical stage catalogue** — crop-specific, ordered, versioned process templates (F1) — exactly the `ban_* / cof_* / cac_*` keys above; each template instantiates a dated stage/activity schedule (Odoo "crop protocols" pattern [S62]).
2. **Growth-stage tracking (BBCH/phenology codes)** with stage-observation records (F2) [S59][S62][S66].
3. **GIS field/plot registry** — farm → block hierarchy, boundaries, GeoJSON, area (F3) — mandatory for harvest KDE "field or growing area name" [S49].
4. **Task/work-order engine** — plan → assign (operator/machine) → execute → validate, with templates and rescheduling (F4) [S58][S61].
5. **Spray/PPP register with PHI/REI enforcement** — full FV-GFS 32.02.01 field set + weather + applicator + authorizer; block harvest when interval not expired (F5) [S56][S62].
6. **Fertilizer/nutrition plans** with soil-sample basis and actual-vs-plan (F6) [S59][S68].
7. **Scouting/observations → follow-up actions** — photos, GPS, severity; one-click treatment job (F7) [S59][S62][S66].
8. **Harvest records with lots & tags** — qty by block/lot/date/crew; barcode/QR tags (F8) [S60][S59].
9. **Traceability lot codes + CTE/KDE capture** — GTIN+lot (or internal TLC), harvest/cooling/initial-packing/shipping/receiving/transformation events with the §1.1325–1.1350 KDE sets, GS1-identifiable (GLN/GTIN/SSCC) (F9) [S49][S51][S52].
10. **Post-harvest process records** — washing, delatexing, fermentation (turning/temperature/pH), drying (moisture), grading (cut test/screens), ripening (ethylene program) as stage-linked quality records with input→output lot lineage (F10) — the differentiator vs generic FMS; supported by Odoo/Croptracker/Ekylibre patterns [S62][S60][S61].
11. **Cost tracking per stage/plot/ha** — planned vs actual (F11) [S58][S61][S62].
12. **Compliance reporting & mock-recall** — GlobalG.A.P. exports, phytosanitary register, FSMA-204-style sortable spreadsheet, recall-by-lot-code report, record retention ≥2 years (F13) [S56][S60][S59].

Cross-cutting (baked into all 12): offline mobile capture (F15) and open API/integration layer (F16), inventory of inputs (F14), and labour/equipment records (F12) [S59][S62][S60].

---

## 5. Standards mapping (record/stage-relevant parts)

### 5.1 FSMA 204 — 21 CFR 1 Subpart S: CTEs and KDEs [S49][S50]

| CTE | Rule cite | Core KDEs (abbreviated) |
|---|---|---|
| **Harvesting** | §1.1325(a) | Commodity + variety; quantity + UoM; farm location description; **field/growing-area name (grower's name)**; harvest date; immediate subsequent recipient; ref. document type/number; provide to initial packer |
| **Cooling (before initial packing)** | §1.1325(b) | Commodity; quantity; cooling location; cooling date; farm of harvest; immediate subsequent recipient; ref. document |
| **Initial packing** | §1.1330 | Received: commodity, date, quantity, farm, field, harvester name/phone, harvest date, cooling location/date; **TLC assigned**; product description of packed food; packed quantity; packing location (TLC source); date of initial packing; ref. document |
| **Shipping** | §1.1340 | TLC; quantity; product description; ship-to; ship-from; ship date; TLC source; ref. document (provided to recipient). Not applicable before initial packing |
| **Receiving** | §1.1345 | TLC; quantity; product description; previous source; receiving location; date; TLC source; ref. document |
| **Transformation** | §1.1350 | Inputs: TLC + description + quantity used per lot; Outputs: **new TLC**, transformation location, completion date, product description, quantity; ref. document. (Not initial packing or prior activities) |
| TLC assignment | §1.1320 | Assign TLC at **initial packing** or **transformation**; do not create new TLCs at other activities (e.g. shipping) |

Applicability to this platform: all three crops are outside the FTL (Section 0.3), but these KDE sets are adopted as the platform's canonical traceability schema (also matching GS1 and GLOBALG.A.P. one-up/one-back expectations).

### 5.2 GS1: EPCIS 2.0 / CBV 2.0 and fresh-produce traceability [S51][S52][S53]

- **EPCIS 2.0 (ISO/IEC 19988)** event model: `ObjectEvent`/`TransformationEvent` with `action`, `bizStep`, `readPoint`, `bizLocation`, `sourceList`/`destinationList`, `quantityList` (epcClass = GTIN(+batch/lot)), `bizTransactionList`, `eventTime` [S51][S53].
- **CBV 2.0 business steps** relevant to crop chains: `commissioning` (explicitly covers **harvesting/picking of fruit & vegetables** — first use of a class identifier), `creating_class_instance` (packing lots — repeatable), `packing`, `storing`, `shipping` (staging_outbound + loading + departing), `receiving`, `accepting`, `transporting`, `staging_outbound`, `loading`, `departing`, `arriving`, `unpacking`, `repackaging`, `inspecting`, `sampling`, `holding`, `other` (**GS1 US uses `other` for cooling**, since no dedicated cooling step exists in the CBV), `sensor_reporting` (e.g. reefer/ripening-room temperature data) [S53][S51].
- **GS1 US mapping of FSMA 204 CTEs → EPCIS** [S51]: Harvest = `creating_class_instance`/`commissioning` + follow-up `transporting`; Cooling = `receiving` + `other` (cooling) + `transporting`; Initial packing = `receiving` (inputs) + `creating_class_instance` (TLC output); Transformation = `creating_class_instance` with input/output quantity lists; Shipping = `shipping`; Receiving = `receiving`. Locations → **GLN**; parties → Party GLN; trade item → **GTIN** (+ batch/lot as GTIN+lot canonical Digital Link).
- **GS1 Fresh Fruit & Vegetable Traceability Guideline 2.0** [S52]: 6 CTEs in 4 event types — **Beginning of life (harvest), Transformation (input/output), Transportation (shipping/receiving), Depletion (consumption/disposal)**; KDE table (WHO: party GLN; WHAT: GTIN+lot/serial, quantity, net weight, SSCC; WHERE: location GLN; WHEN: CTE date/time; WHY: process, disposition, transaction ref.); **growers must capture production inputs**: crop protection materials with date & batch, seed, fertilizers, packaging material, harvesting crew, water source (§4.3.1) [S52]; granularity: type / batch-lot (GTIN+lot) / instance (GTIN+serial); on repack/commingling assign new GTIN+lot and keep input linkage [S52].

### 5.3 ISO 22000:2018 & ISO 22005:2007 [S54][S55]

| Requirement | Content | Platform implication |
|---|---|---|
| ISO 22000:2018 §8.3 | Traceability system uniquely identifies incoming materials and first distribution stage; relates received-material lots to end products; covers reworking; retains records ≥ shelf life; **verified/tested (incl. mass-balance reconciliation of ingredient vs end-product quantities)** | Lot-lineage model with quantity reconciliation; mock-recall test feature |
| ISO 22005:2007 §4 | Systems must document history/locate product; **one step forward / one backward** minimum; verifiable, consistent, cost-effective, compliant | One-up/one-down links per stage transition |
| ISO 22005 §5 (design) | Objectives, regulatory requirements, products/ingredients, **position in chain (suppliers/customers)**, flow of materials, information requirements, procedures, documentation, chain coordination | Supplier/customer registry; documented material flow per crop process |
| ISO 22005 §5.6 (procedures) | Product definition; **lot definition & identification**; documentation of material flow; data management & recording protocols; **information retrieval protocols**; nonconformity handling | Lot definition rules per crop (see stage tables); retrieval SLA (e.g. recall report) |
| ISO 22005 §6–8 | Traceability plan, responsibilities, training, monitoring, KPIs, internal audits, review (incl. traceability test results) | Document control + audit/test records in the process document |

### 5.4 GLOBALG.A.P. — IFA GFS v6 (F&V) + GRASP v2 [S56][S57]

| Ref | Requirement (record/stage-relevant) |
|---|---|
| FV-GFS 01.02 | Records up-to-date, securely stored, **retained ≥2 years** (or longer), valid/backup if electronic; cover ≥3 months before initial audit; reference all registered areas & activities; a single missing field = non-conformance [S56] |
| FV-GFS 06.01 | Traceability one step back / one step forward; **harvest information links each batch/lot to production records** (or specific producers); annual verification (mock or real recall) documented [S56] |
| FV-GFS 07 | Parallel ownership: segregate certified vs non-certified product; GGN on final products; dispatch verification; identification of purchased products (supplier, cert status, quantities, traceability codes) [S56] |
| FV-GFS 08 | **Mass balance**: sales records for all quantities; incoming/outgoing/stored quantities summarized (harvest↔shipment check) at least annually; pack-out or equivalent evidence [S56] |
| FV-GFS 32.02.01 | **PPP application record fields**: crop/variety; location (area + farm + field/facility); exact dates (start–end); trade name + active ingredient (or biocontrol organism); **PHI**; amount + rate/concentration; equipment type; reason (target pest); applicator name; technically responsible person. Applies to PPP, biocontrol agents **and postharvest treatments** [S56] |
| FV-GFS 32.02.02 | Weather at application (wind, sun/overcast, humidity) [S56] |
| FV-GFS 32.03.01 | Evidence of **PHI compliance** (PPP records × harvest dates; field warning systems for continuous harvests) [S56] |
| GRASP v2 P&C 11.x | Time-recording system: exact daily in/out times per worker, regular + overtime hours, breaks/holidays, worker instruction & access to summaries [S57] |
| GRASP v2 P&C 12.x | Working-hours records incl. **peak/harvesting season** indication; ≤48 h/week regular (avg ≤3 months), total ≤60 h with safeguards; rest breaks/days per law; supervisory-staff instructions documented [S57] |

### 5.5 Stage → CTE mapping (crop-agnostic pattern for SomaFoodTracking)

| Process phase | Banana stage keys | Coffee stage keys | Cacao stage keys | CTE / record class |
|---|---|---|---|---|
| Pre-harvest production | `ban_nursery_propagation` … `ban_propping` | `cof_nursery_propagation` … `cof_harvest_picking` (pre-cut) | `cac_nursery_seedling` … `cac_harvest_pod_picking` (pre-cut) | `P` — input/activity records (GS1 production-input capture [S52]; GLOBALG.A.P. FV-GFS 32 [S56]) |
| Harvest | `ban_harvest_bunch_cutting` | `cof_harvest_picking` | `cac_harvest_pod_picking` | `H` (§1.1325(a)); EPCIS `commissioning`/`creating_class_instance` [S51] |
| Cooling | `ban_palletizing_cooling` | — (optional pre-cooling) | — | `C` (§1.1325(b)); EPCIS `other` (cooling) [S51] |
| Initial packing / lot creation | `ban_grading_cluster_packing` | `cof_cleaning_grading_sorting` (green-bean lot) / bagging | `cac_grading_cut_test` → `cac_bagging_storage` | `IP` (§1.1330) — TLC assignment point |
| Processing / transformation | `ban_ripening`, repacking | `cof_pulping`→`cof_hulling` (cherry→green lot chain) | `cac_pod_breaking`→`cac_fermentation`→`cac_drying` | `T` (§1.1350) — input lots → new lot |
| Shipping | `ban_export_transport` | `cof_export_shipping` | `cac_export_shipping` | `S` (§1.1340) |
| Receiving (importer/processor) | (destination) | (roaster/importer) | (grinder/manufacturer) | `R` (§1.1345) |

### 5.6 Other referenced quality standards

- **ISO 2451:2017 (Cocoa beans — Specification)** + ISO 2292 (sampling): grade criteria on cut test (mouldy/slaty/insect/germinated/flat), moisture ≤7.5 %, bean-count size classes — implemented as the `cac_grading_cut_test` record spec [S39][S45].
- Coffee grading: screen sizes (1/64 in, 12–19), defect counts, density/cup classification — implemented in `cof_quality_classification` [S23].
- Banana: market/brand specs (caliper grades 38–46 mm etc.) — `ban_grading_cluster_packing` [S3][S1].

---

## 6. Cross-crop observations for the Django model

1. **A stage catalogue table** (`crop` FK, `stage_key` unique, `seq`, `name`, `description`, `typical_duration`, `parameters` JSON schema, `roles`, `cte_class`) seeded with the 16 + 21 + 17 keys above.
2. **Stage execution records** = the instance of a stage on a plot/lot: start/end, actors, parameter readings (moisture %, temperature, ppm, caliper…), linked `TraceabilityLot`s.
3. **Lot lineage graph** is created at harvest (field lot) and re-cut at each transformation (packing/fermentation/hulling/ripening) — matching §1.1320 (TLC only at initial packing/transform) [S49] and GS1 repack linkage rules [S52].
4. **Quality parameters are stage-templated**: each crop stage declares required measurement fields (e.g. `cac_fermentation`: turning log, daily temperature, pH, cut-test; `ban_ripening`: ethylene ppm, hours, pulp temp, CO₂; `cof_drying`: moisture %), enabling both ISO 22000 verification and GLOBALG.A.P. audits.
5. **Record retention**: ≥2 years (GLOBALG.A.P. FV-GFS 01.02) and ≥ shelf life for traceability records (ISO 22000 §8.3) [S56][S55] — implement as configurable retention policy per record class.

---

## 7. Compact reference — stage key lists

**Banana (16):** `ban_nursery_propagation`, `ban_planting_establishment`, `ban_desuckering`, `ban_deleafing`, `ban_flowering_bunch_development`, `ban_bunch_bagging_tagging`, `ban_propping`, `ban_harvest_bunch_cutting`, `ban_dehandling`, `ban_washing_delatexing`, `ban_crown_treatment`, `ban_grading_cluster_packing`, `ban_palletizing_cooling`, `ban_export_transport`, `ban_ripening`, `ban_dispatch_distribution`

**Coffee (21):** `cof_nursery_propagation`, `cof_shade_establishment`, `cof_field_planting`, `cof_field_establishment`, `cof_fertilization`, `cof_pruning_desuckering`, `cof_shade_management`, `cof_flowering_fruit_development`, `cof_pest_disease_management`, `cof_harvest_picking`, `cof_cherry_reception_sorting`, `cof_pulping`, `cof_fermentation`, `cof_washing_grading`, `cof_drying`, `cof_resting_conditioning`, `cof_hulling`, `cof_cleaning_grading_sorting`, `cof_quality_classification`, `cof_storage`, `cof_export_shipping`

**Cacao (17):** `cac_nursery_seedling`, `cac_grafting_clone_production`, `cac_hardening_off`, `cac_field_planting`, `cac_shade_management`, `cac_weeding_slashing`, `cac_formative_pruning`, `cac_sanitary_pruning`, `cac_phytosanitary_management`, `cac_flowering_pollination`, `cac_harvest_pod_picking`, `cac_pod_breaking`, `cac_fermentation`, `cac_drying`, `cac_grading_cut_test`, `cac_bagging_storage`, `cac_export_shipping`

---

## 8. Sources

**Banana**
- [S1] FAO — Technical Guide for the Production of Export Bananas in Sudan (G. Gutiérrez): https://www.fao.org/fileadmin/templates/banana/documents/Docs_Resources_2015/TR4/Technical_Guide_for_Export_Banana_Production_in_Sudan.pdf
- [S2] DA-HVCDP Philippines — Banana Production Manual: https://hvcdp.da.gov.ph/wp-content/uploads/2022/05/Banana-Production-Manual.pdf
- [S3] BPI-Davao — Banana Production Guide (Herradura et al., 2025): https://buplant.da.gov.ph/wp-content/uploads/2025/01/Banana-Production-Guide.pdf
- [S3b] DA-HVCDP Philippines — Cacao Production Guide (clone list): https://hvcdp.da.gov.ph/wp-content/uploads/2022/05/CACAO-Production-Guide.pdf
- [S4] NHB India — Banana (Fruits fact sheet; maturity & export harvest): https://nhb.gov.in/pdf/fruits/banana/ban004.pdf
- [S5] UC Davis Postharvest — Produce Facts: Banana: https://postharvest.ucdavis.edu/produce-facts-sheets/banana
- [S6] Postharvest Academy — Banana ripening manual: https://postharvestacademy.net/uploads/3/1/6/8/3168676/banana_ripening_manual.pdf
- [S7] GCCA — Bananas (2024): https://www.gcca.org/wp-content/uploads/2024/07/Bananas-2024.pdf
- [S8] FAO — Post-harvest handling (ripening of bananas, Table 9.2): https://openknowledge.fao.org/server/api/core/bitstreams/2ad8b44d-ecae-416a-8c11-49dc359cab67/content/X5014e0b.htm
- [S9] FreshKnowledge (WUR) — Controlled ripening of bananas (2025): https://www.freshknowledge.eu/posts/controlled-ripening-of-bananas
- [S10] KALRO/NAVCDP — Crown Rot Disease of Banana (factsheet 073/2024): https://www.kalro.org/navcdp/docs/banana/Crown%20Rot%20Disease%20of%20Banana%20%20factsheet.pdf
- [S11] Phytopathology/Disease — Crown Rot of Bananas: Pre-harvest Factors and Integrated Control (Plant Disease 94(6)): https://apsjournals.apsnet.org/doi/pdf/10.1094/pdis-94-6-0648
- [S12] APART Assam — Post-Harvest Management of Banana: https://fpcapart.assam.gov.in/uploads/documents/APART%20leaflet%20PHM%20of%20Banana-application-.pdf
- [S13] APEDA — Banana sea-shipment report (dehandling/washing/chlorine/fungicide protocol): https://apeda.gov.in/sites/default/files/study_reports/BANANA%20%281%29.pdf
- [S14] CAHSA — Guideline to Facilitate Intra-Regional Trade of Banana & Plantain in the Caribbean: https://cahfsa.org/wp-content/uploads/2022/10/BANANA-PLANTAIN-Guideline-for-Facilitation-of-IntraRegional-Trade-in-the-Caribbean.pdf
- [S15] NARO Uganda — Banana Production Manual (propping): http://naroinfohub.naro.go.ug/LoadPDF/repPDF.ashx?Id=338&download=1
- [S16] JICA/SHEP PLUS Kenya — Banana Production (propping 3.3.2): https://www.jica.go.jp/Resource/project/english/kenya/015/materials/c8h0vm0000f7o8cj-att/materials_18.pdf
- [S17] Yara Australia — Agronomic principles in banana production: https://www.yara.com.au/crop-nutrition/bananas/agronomic-principles-in-banana-production/
- [S18] Univ. of Hawaii CTAHR — Banana General Information: https://cms.ctahr.hawaii.edu/ckm/Home/Crops/Fruits-and-Nuts/Banana/Banana-General-Information
- [S19] NSW DPI — Banana Growing Guide: Cavendish Bananas: https://www.dpi.nsw.gov.au/__data/assets/pdf_file/0006/251898/Banana-growing-guide-cavendish-bananas-Complete.pdf
- [S20] BLE/Dole (L. Landwehr, 2025) — Qualitätsproduktion von Bananen in Lateinamerika (ribbon harvest calendar): https://www.ble.de/SharedDocs/Downloads/DE/Ernaehrung-Lebensmittel/Vermarktungsnormen/Veranstaltungen/InternationaleArbeitstagung2025/Landwehr_Bananen.pdf

**Coffee**
- [S21] FAO — Arabica Coffee Manual for Lao PDR: https://www.fao.org/4/AE939E/ae939e08.htm
- [S22] FAO — Coffee Post-Harvest Handling and Processing in Kenya (Annex 5; drying stages): https://www.fao.org/4/X6939E/X6939e11.htm
- [S23] ITC — The Coffee Guide / Intracen West Africa Post-Harvest Manual (2024): https://www.intracen.org/sites/default/files/media/file/media_file/2024/04/09/west_africa_post-harvesting_manual.pdf
- [S24] World Bank — Coffee post-harvest (FAU14): https://documents1.worldbank.org/curated/en/311271467993475518/pdf/FAU14.pdf
- [S25] CQI Q Processing (ITC MARKUP II) — Coffee Processing Theory student booklet: https://www.eacmarkup.org/images/resources/handbook/ITC-MARKUP-II_Coffee-Processing-theory-CQI-QP2-preparatory-course-student-booklet.pdf
- [S26] CoffeeScience (UFLA) — Post-harvest processing of coffee: an overview: https://coffeescience2.ufla.br/index.php/Coffeescience/article/download/1976/2349/12739
- [S27] Ministry of Agriculture Uganda — Coffee manual (2026): https://agriculture.go.ug/wp-content/uploads/2026/01/coffee_manual.pdf
- [S28] World Coffee Research — Good Practice Guide: Nurseries (2021): https://cdn2.assets-servd.host/worldcoffee-research/production/documents/Guide-2-Nurseries-v2-2021-EN_052122.pdf
- [S29] UCDA/MAAIF — Clonal Robusta Coffee Nursery Manual: https://www.agriculture.go.ug/wp-content/uploads/2020/09/UCDA-MAAIF-Clonal-Robusta-Coffee-Nursery-Manual.pdf
- [S30] UCDA Uganda — Robusta Coffee Handbook: https://ugandacoffee.go.ug/sites/default/files/2022-03/Robusta%20Coffee%20Handbook.pdf
- [S31] Kenya Coffee Sustainability Manual (Global Coffee Platform): https://www.globalcoffeeplatform.org/wp-content/uploads/2021/03/KCS-MANUAL-review-03112020.pdf
- [S32] Organic Africa — Improving productivity of coffee gardens: https://www.organic-africa.net/organic-agriculture/organic-agriculture/crop-management/coffee/improving-productivity-of-coffee-gardens.html
- [S33] Kerala Agricultural University (CELKAU) — Coffee harvesting: https://www.celkau.in/crops/plantation/coffee/harvesting.php
- [S34] EOLSS — Pohlan & Janssens, Growth and Production of Coffee: https://www.eolss.net/Sample-Chapters/C10/E1-05A-32-00.pdf
- [S35] FAO — Coffee: an Introduction to the Botany, Agronomy… (X6939E01): https://www.fao.org/4/x6939e/X6939E01.htm
- [S36] ACIAR Monograph 220 — Smallholder Coffee Production in PNG, Unit 3 (Harvesting & Processing): https://www.aciar.gov.au/sites/default/files/2025-04/FTG_Unit3-M1-PDF_harvest-%26-process.pdf
- [S37] findr.coffee — Coffee harvest: when and how coffee cherries are picked: https://kaffeefindr.ch/en/know/harvest.html
- [S38] ATI Philippines — Coffee Technoguide (harvesting systems): https://ati2.da.gov.ph/ati-4b/content/sites/default/files/2022-11/Coffee%20Technoguide%20w%20page%20numbers.pdf

**Cacao**
- [S39] Joint Cocoa Research Fund — Cocoa Beans: Chocolate & Cocoa Industry Quality Requirements (2024; ISO 2451 grades): https://jointcocoaresearchfund.eu/fileadmin/downloads-25/guide/Cocoa-Beans-Guide-2024-en.pdf
- [S40] FAO/CRC UWI (Sukha, 2025) — Cocoa post-harvest processing and flavour development: https://openknowledge.fao.org/server/api/core/bitstreams/29f4c945-993e-4d3c-8f1b-e41aa0730a6a/content
- [S41] ICCO — Harvesting & Post-harvest: https://www.icco.org/harvesting-post-harvest-new/
- [S42] ACIAR — Pacific Islands Cocoa Book (nursery, grafting, pruning, harvest): https://research.aciar.gov.au/tadep/wp-content/uploads/2021/02/Pacific-Islands-Cocoa-Book.pdf
- [S43] CPCRI India — Cocoa Cultivation Practices: https://cpcri.gov.in/filemgr/webfs/publication/cocoa_cultivation_practices_kvk_folder(eng).pdf
- [S44] CPCRI India — Cocoa Guide 2018 (pruning; 135–170 days pod maturity): https://cpcri.icar.gov.in/filemgr/webfs/publication/COCOA_GUIDE_2018.pdf
- [S45] The Grading and Quality of Dried Cocoa Beans (2019; cut test 300/100 beans; moisture 6.5–7.5 %): https://www.researchgate.net/publication/334348305_The_Grading_and_Quality_of_Dried_Cocoa_Beans
- [S46] Organic Africa — Postharvest handling of cocoa: https://www.organic-africa.net/organic-agriculture/organic-agriculture/crop-management/cocoa/postharvest-handling-of-cocoa.html
- [S47] Santiago Cocoa — Initial processing of cocoa beans (turning schedules): https://santiagococoa.com/initial-processing-of-cocoa-beans/

**Standards & regulation**
- [S48] FDA — Food Traceability List: https://www.fda.gov/food/food-safety-modernization-act-fsma/food-traceability-list
- [S49] eCFR — 21 CFR Part 1 Subpart S (Additional Traceability Records): https://www.ecfr.gov/current/title-21/chapter-I/subchapter-A/part-1/subpart-S
- [S50] FDA — FSMA Final Rule: Requirements for Additional Traceability Records (CTE/KDE overview): https://www.fda.gov/food/food-safety-modernization-act-fsma/fsma-final-rule-requirements-additional-traceability-records-certain-foods
- [S51] GS1 US — EPCIS Recommendations for FSMA 204 Critical Tracking Events: https://documents.gs1us.org/adobe/assets/deliver/urn:aaid:aem:0c934e38-7cd7-4a86-aac3-c54b4c9ef293/EPCIS-Recommendations-FSMA-204-Critical-Tracking-Events.pdf
- [S52] GS1 — Fresh Fruit and Vegetable Traceability Guideline (Release 2.0, 2021): https://www.gs1.org/standards/fresh-fruit-and-vegetable-traceability-guideline/current-standard
- [S53] GS1 — Core Business Vocabulary (CBV) 2.0 (ISO/IEC 19988): https://ref.gs1.org/standards/cbv/2.0.0/
- [S54] ISO — ISO 22005:2007 Traceability in the feed and food chain: https://www.iso.org/standard/36297.html
- [S55] ISO — ISO 22000:2018 Food safety management systems (clause 8.3 traceability): https://ukqac.uk/settings/pdf/79.PDF
- [S56] GLOBALG.A.P. — IFA GFS Principles & Criteria for Fruit and Vegetables v6.0 (2024): https://documents.globalgap.org/documents/240902_IFA_GFS_PCs_FV_v6_0_Aug24_en.pdf
- [S57] GLOBALG.A.P. — GRASP Principles & Criteria v2.0 (2022): https://documents.globalgap.org/documents/220929_GRASP_PCs_v2_0_Sep22_en.pdf

**Software benchmark**
- [S58] Agworld — Growers / Planning / Scheduling product pages: https://www.agworld.com/solutions/growers/ , https://www.agworld.com/products/planning/ , https://www.agworld.com/products/scheduling/
- [S59] Farmable — Features explained (helpcenter, 2026) & product pages: https://farmable.tech/help/en/articles/12984974-farmable-features-explained , https://farmable.tech/ , https://farmable.tech/grower/spray-compliance
- [S60] Croptracker — Farm management, Harvest management, Spray record keeping: https://www.croptracker.com/product/farm-management-software.html , https://www.croptracker.com/product/harvest-management-software.html , https://www.croptracker.com/product/farm-management-software/spray-record-keeping.html
- [S61] Ekylibre — Features, GitHub (AGPL), technical model (DeepWiki): https://ekylibre.com/eng/features/ , https://github.com/ekylibre/ekylibre , https://deepwiki.com/ekylibre/ekylibre/2-agricultural-management
- [S62] Odoo Apps Store — agro modules (viyug_agri_hub 19.0, flexigo_agriculture_management_suite 20.0, odoo_agriculture 20.0, grev_od_crops_farm 19.0, sm_agriculture_management 20.0, agricultural_management 19.0): https://apps.odoo.com/apps/modules/19.0/viyug_agri_hub etc.
- [S63] Farm Progress — Ag software: 3 major FMS players (Conservis, 2023): https://www.farmprogress.com/technology/ag-software-3-major-players-on-the-fms-market-
- [S64] Tech Billow — FarmLogs / 365FarmNet / Agrivi comparison (2026): https://techbillow.com/6-agricultural-software-platforms-compared-farmlogs-365farmnet-and-agrivi-for-crop-planning-farm-records-and-field-operations/
- [S65] softwr — 365FarmNet vs FarmLogs (2026; 365FarmNet discontinuation notice): https://www.softwr.com/compare/365farmnet-vs-farmlogs
- [S66] Cropwise Operations (Cropio successor) & Cropio brief/API docs: https://www.cropwise.com/operations , https://ww1.prweb.com/prfiles/2015/10/13/13018991/Cropio%20brief.pdf , https://apis.io/providers/cropio/
- [S67] SatCrop (satcrop.be) — satellite nitrogen advisory: https://satcrop.be/
- [S68] Medium (AgTech startups overview) & Saxon state survey — AgriCircle entries: https://medium.com/remote-sensing-in-agriculture/european-data-driven-agtech-startups-766871185a63 , https://publikationen.sachsen.de/bdb/artikel/39272/documents/60414
- [S69] UGA Precision Ag Extension — Ag data management software features (Trimble etc., 2021): https://precisionagirrigation.extension.uga.edu/2021/11/ag-data-management-software-features-and-few-options/
- [S70] Statpit — Best Agricultural Management Software (2026; Granular/Agworld secondary reviews): https://statpit.com/best/agricultural-management-software/ ; [S70b] Ardelia — 100 Best Farm Management Apps (2026; Granular/Cropio/365FarmNet/Trimble/Conservis entries): https://getardelia.com/blog/100-best-farm-management-apps
