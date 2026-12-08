# SPDX-License-Identifier: Apache-2.0
"""Crop process-pack catalogue — banana · coffee · cacao (+ any-crop builder).

MATERIALISED REFERENCE DATA (docs/29_CROP_PROCESS_PACKS.md is the source of
truth; this module is the same stage tables in machine form — stage keys and
their order must match the document exactly). Stage keys are STABLE: they are
referenced by stage schedules/records and the audit trail; never rename —
supersede with a new pack version instead (FR-SFT-147).

Every stage carries the practice as researched from primary sources (FAO,
ITC/CQI, ICCO, UWI/CRC, GLOBALG.A.P., GS1, FDA) — see
docs/plans/2026-12-07-crop-processes-benchmark-research.md for citations.

Banana, coffee and cacao are outside the FDA Food Traceability List; their CTE
bindings are applied voluntarily (GS1/GlobalG.A.P.-aligned) so every crop pack
produces the same traceability chain.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class CropStage:
    """One stage of a crop process pack (immutable reference row)."""

    key: str
    order: int
    name: str
    description: str
    timing: str
    control_summary: str
    roles: tuple[str, ...] = field(default_factory=tuple)
    cte_code: str = ""
    cte_note: str = ""


@dataclass(frozen=True)
class CropPack:
    """A versioned, ordered stage catalogue for one crop."""

    crop_key: str
    crop_name: str
    version: int
    stages: tuple[CropStage, ...]

    def __post_init__(self) -> None:
        keys = [s.key for s in self.stages]
        if len(keys) != len(set(keys)):
            raise ValueError(f"{self.crop_key}: duplicate stage keys")
        orders = [s.order for s in self.stages]
        if orders != sorted(orders) or len(set(orders)) != len(orders):
            raise ValueError(f"{self.crop_key}: stage orders must be unique and ascending")

    def stage(self, key: str) -> CropStage:
        for s in self.stages:
            if s.key == key:
                return s
        raise KeyError(key)


BANANA_PACK = CropPack(
    crop_key="banana",
    crop_name="Banana (export dessert, Cavendish)",
    version=1,
    stages=(
        CropStage(
            key="ban_nursery_propagation",
            order=1,
            name="Nursery & planting material production",
            description="Planting material produced either from in-vitro/meristem tissue-culture plantlets (lab → nursery hardening) or from sword suckers/corms extracted from pest- and disease-free mother blocks/seedbeds; corms cut to seedpiece (base diameter ≥ ~15 cm / 6 in), roots trimmed for inspection",
            timing="Nursery stage; material used as soon as hardened & pest-free; extract→plant interval kept minimal (protect from sun)",
            control_summary="Variety/clonal identity (Cavendish AAA), freedom from TR4/BBTV and nematodes/weevil damage; corm integrity; sanitation of tools",
            roles=(
                "Nursery technician",
                "agronomist",
                "phytosanitary inspector",
            ),
            cte_code="P",
            cte_note="planting-material lot ID, source nursery, variety, plant-health certificate (GS1 F&V guideline: capture seed/planting inputs)",
        ),
        CropStage(
            key="ban_planting_establishment",
            order=2,
            name="Planting & stand establishment",
            description="Land prepared; planting holes laid out by rope at set spacing; seedpiece placed ≥5 cm deep, oriented so followers emerge predictably; hole tamped to remove air pockets; 1 kg compost/hole where used; watered 2–3 days after planting; replanting inspection at 3 weeks replacing failures (normal loss 2–3%)",
            timing="Planting → first flowering: 9–12 months",
            control_summary="Planting density (1,500–3,000 production units/ha); soil moisture at planting; gap rate ≤3%",
            roles=(
                "Planting crew",
                "farm manager",
            ),
            cte_code="P",
            cte_note='field/growing-area ID, planting date, plant population, material lot (KDE base for later harvest records: "name of the field… used by the grower")',
        ),
        CropStage(
            key="ban_desuckering",
            order=3,
            name="Desuckering & follower selection",
            description="First selection of daughter/follower suckers at ~2 months; definitive follower selection at ~5 months; then cyclical maintenance desuckering every 8–10 weeks removing all unwanted suckers with sharp spade/machete (deep cuts, outside-in), plus dry-leaf sanitation; suckers removed before 300 mm height",
            timing="Continuous; every 8–10 weeks",
            control_summary="Exactly one follower per production unit; sucker height <300 mm; tool sanitation",
            roles=(
                "Field worker",
                "plantation supervisor",
            ),
            cte_code="P",
            cte_note="activity record: block, date, crew, operation (GLOBALG.A.P. agronomic activity records)",
        ),
        CropStage(
            key="ban_deleafing",
            order=4,
            name="Deleafing / leaf sanitation",
            description="Senescent, mechanically damaged and diseased leaves removed; healthy leaves trimmed rather than removed when >50% functional leaf area; no leaf parts left touching bunches",
            timing="At least monthly rounds; continue within 12 weeks after bunch protection",
            control_summary="Maintain 8–15 functional leaves (10–12 at flowering); ≥6 clean leaves at harvest",
            roles=("Field worker",),
            cte_code="P",
            cte_note="activity record; links to Sigatoka PPP records",
        ),
        CropStage(
            key="ban_flowering_bunch_development",
            order=5,
            name="Flowering, bunch development & fruit care",
            description='Inflorescence grows up the pseudostem and emerges (≈9–10 months after shoot appearance); female hands fill into fruit; deflowering/debudding: male bud removed when the "false"/deformed hand appears (prevents cigar-end rot/bugtok), floral relics and bracts removed, deformed fingers removed; bunch spray against fruit pests at weekly intervals until bud removal',
            timing='Bunch emergence ("shooting") → harvest: 90–120 days; cultivar maturity indices e.g. Grand Naine ≈4 mo 13 d from shooting',
            control_summary="Days-from-shooting counter; hand count; bunch-spray schedule; fruit-fill 3–4.5 months (up to 6 in cool climates)",
            roles=(
                "Field worker",
                "agronomist",
            ),
            cte_code="P",
            cte_note="flowering/shooting date per bunch (basis of harvest-age estimate), bunch count, PPP records",
        ),
        CropStage(
            key="ban_bunch_bagging_tagging",
            order=6,
            name="Bunch bagging & ribbon tagging",
            description="Perforated polyethylene bunch cover placed when the last hand appears (sun/pest/injury protection; ventilation so bunch temperature rise ≤5%); colour plastic ribbon tied at bunch bottom coding the week of bagging — the farm's harvest-age calendar (e.g. bagged in week 1 checked from week 10, harvested at latest week 14)",
            timing="Bagging → harvest: ≈10–14 weeks by calendar",
            control_summary="Ribbon colour = week code; bag ventilation; no pressure on first hands",
            roles=("Field worker",),
            cte_code="P",
            cte_note="/pre-lot — bunch tag ID (ribbon), bagging date, block, planned harvest week; ribbon reconciliation at harvest is a documented control",
        ),
        CropStage(
            key="ban_propping",
            order=7,
            name="Propping (bunch support)",
            description="Bearing plant supported with 1–2 wooden/bamboo props (V-forked pole placed under the bunch or along the pseudostem, or double-pole X) to prevent doubling (pseudostem break), snap-off (corm break) and toppling/uprooting; props kept clear of fruit to avoid scarring",
            timing="From bunching until harvest",
            control_summary="Prop position vs peduncle; bunch weight; wind exposure",
            roles=("Field worker",),
            cte_code="P",
            cte_note="activity record",
        ),
        CropStage(
            key="ban_harvest_bunch_cutting",
            order=8,
            name="Harvest (bunch cutting)",
            description='Maturity verified (days from shooting + finger fullness; export caliper: middle finger of 2nd hand 38–46 mm, 1/32-in caliper; "three-quarters full" angularity); field ripening test: lateral finger from 2nd hand split — pulp must be whitish & odourless; pseudostem nicked/cut in one stroke 20–35 cm above top hand, bunch caught on padded shoulder/pad, 30 cm peduncle retained; transported by cableway or padded trailer (never on soil); ribbons collected and reconciled against bagging records; non-spec bunches rejected with cause logged',
            timing="One event per bunch; weekly harvest rounds by ribbon code",
            control_summary="Maturity index, caliper mm, ripening-test result, bunch weight, latex flow ceased before handling (~15 min)",
            roles=(
                "Harvester (cutter + helper/backer)",
                "quality inspector",
                "farm supervisor",
            ),
            cte_code="H",
            cte_note="H — commodity + variety (Cavendish), quantity (bunches), farm location + field/growing-area name, harvest date, immediate recipient (packhouse), ref. document; ribbon/tag reconciliation",
        ),
        CropStage(
            key="ban_dehandling",
            order=9,
            name="Dehandling (packhouse)",
            description="Bunches counted by ribbon colour and pre-washed under pressure; deflowering on the cable; dehanding in a tank of clean/disinfected water with a sharp curved dehanding knife, apical→basal hands, cutting smooth crowns; hands pre-classified large/medium/small into separate tubs; bunches failing spec rejected",
            timing="Same day as harvest; minutes per bunch",
            control_summary="Knife sharpness/stainless; water cleanliness; no hand-to-hand impact",
            roles=(
                "Packhouse line worker",
                "receiving inspector",
            ),
            cte_code="IP",
            cte_note="Feed into IP — receipt data if tracked as raw commodity: date received, quantity, harvester business name & phone, farm + field (cf. §1.1330(a))",
        ),
        CropStage(
            key="ban_washing_delatexing",
            order=10,
            name="Washing, brushing & delatexing",
            description="Hands/clusters washed in flowing clean water to remove dirt and coagulate latex; latex drained ~10 min; second tank with alum (≈1%) or sodium hypochlorite 75–125 ppm for delatexing/disinfection; ≥15 min full immersion for latex removal; optional foam/soap rub then rinse for peel cleanliness; water must flow to avoid spore build-up",
            timing="15–30 min immersion",
            control_summary="Active chlorine 75–125 ppm / 1–2 mg/L active chlorine in bath water; alum ≈1%; water change frequency; potable water",
            roles=(
                "Packhouse line worker",
                "QA",
            ),
            cte_code="Q",
            cte_note="water quality/treatment record (KDE under GLOBALG.A.P. postharvest-treatment records)",
        ),
        CropStage(
            key="ban_crown_treatment",
            order=11,
            name="Crown treatment (crown-rot control)",
            description="Crowns trimmed with clean stainless blade — wide, even crown cut (torn/rough crowns raise rot incidence); postharvest fungicide dip/spray immediately after washing (thiabendazole/benomyl/imazalil; e.g. Bavistin 1.5 g/L for 3–5 min, 0.1% approved fungicide dip); treated fruit air-dried (not wiped); clean station, waste kept away; trimming in a clean environment vs field cuts crown-rot incidence substantially",
            timing="Immediately after wash; delay after crown trimming increases rot",
            control_summary="Active ingredient & dose; dip concentration/time; crown-cut quality; station sanitation; bath-water spore load",
            roles=(
                "Packhouse line worker",
                "QA",
                "phytosanitary officer",
            ),
            cte_code="Q",
            cte_note="/IP input — postharvest treatment record (product, AI, dose, date) — FV-GFS 32.02.01 covers PPP and postharvest treatments",
        ),
        CropStage(
            key="ban_grading_cluster_packing",
            order=12,
            name="Grading, cluster formation & box packing",
            description="Fingers selected 1-by-1 on tables against brand spec (diameter, length, quality); clusters formed compactly (3–7 fingers, crown retained); weighed/calibrated by size; packed in lined fibreboard boxes with paper pads separating 4–6 rows (~13–18 kg/box per market spec); liner bag fitted",
            timing="Continuous line throughput; same-day",
            control_summary="Size grade (caliper), box weight & count, defect limits (no bruising, clean cut crown, no malformation); brand/market spec",
            roles=(
                "Packers",
                "graders",
                "line supervisor",
            ),
            cte_code="IP",
            cte_note="IP — TLC assigned (GTIN + batch/lot): product description, packed quantity, packing location (TLC source), date of initial packing, input links to harvest lots, ref. document (cf. §1.1330)",
        ),
        CropStage(
            key="ban_palletizing_cooling",
            order=13,
            name="Palletizing & cooling",
            description="Boxes palletized (e.g. 54 boxes/pallet); pallets loaded into refrigerated containers/rooms with airflow channels; fruit cooled to 13–14 °C as soon as possible after packing; temperature logger installed in the stow",
            timing="Cooling within hours of packing; hold 13–15 °C",
            control_summary="Pulp/room temperature 13–14 °C (transport/storage optimum 13–14 °C); stacking pattern for airflow; no sun exposure",
            roles=(
                "Packhouse logistics",
                "QA",
            ),
            cte_code="C",
            cte_note="C — cooling location, date of cooling, commodity, quantity, farm of harvest, immediate recipient (cf. §1.1325(b))",
        ),
        CropStage(
            key="ban_export_transport",
            order=14,
            name="Refrigerated export transport",
            description="Reefer containers stowed for uniform air circulation; temperature maintained 13.5–15 °C (13–14 °C typical setpoint) in transit to keep fruit green; CA (low O₂/high CO₂) optional; shipping documents: bill of lading, phytosanitary certificate, GLOBALG.A.P. certificate, commercial invoice",
            timing="Sea transit ≈10–21 days depending on market",
            control_summary="Container temperature logged continuously; ethylene exclusion; arrival maturity (green, hard)",
            roles=(
                "Exporter logistics",
                "shipping line",
            ),
            cte_code="S",
            cte_note="S — TLC, quantity, product description, ship-from, ship-to (immediate subsequent recipient), ship date, TLC source, ref. document (§1.1340); EPCIS shipping/transporting events",
        ),
        CropStage(
            key="ban_ripening",
            order=15,
            name="Controlled ripening",
            description="At destination ripening facility: inspect grade & pulp temperature (14 °C), load forced-air ripening rooms; equilibrate pulp to 14–18 °C; apply ethylene 100–150 ppm for 24–48 h at 15–20 °C, RH 90–95 %, CO₂ kept <1 % (CO₂ >1 % inhibits ripening); ventilate room after gassing; hold on schedule (4-day at 18 °C down to 8-day at 14.5 °C programs) until colour stage 3–4; then cool to 14 °C",
            timing="4–10 days total",
            control_summary="Ethylene ppm & exposure hours; pulp temperature ≤20 °C; CO₂ <1 %; RH 90–95 %; colour stage scale 1–7 (deliver at 3–4)",
            roles=("Ripening technician",),
            cte_code="T",
            cte_note="(voluntary model) — ripening program ID, input box-lot → output lot, ethylene/temperature log; FTL-excluded but modeled for chain continuity",
        ),
        CropStage(
            key="ban_dispatch_distribution",
            order=16,
            name="Dispatch to retail / repacking",
            description="Ripened fruit dispatched to DC/retailers at colour stage 3–4 (≈2 days before colour break); optional repack into consumer bags (new lot per FSMA/GS1 repack rules); sale at POS",
            timing="~1–3 days post-program",
            control_summary="Colour stage, delivery temperature, remaining shelf life",
            roles=(
                "Distributor",
                "retailer",
            ),
            cte_code="S",
            cte_note="S/R + repack = T (new TLC linked to inputs)",
        ),
    ),
)

COFFEE_PACK = CropPack(
    crop_key="coffee",
    crop_name="Coffee (Arabica & Robusta)",
    version=1,
    stages=(
        CropStage(
            key="cof_nursery_propagation",
            order=1,
            name="Nursery & seedling production",
            description="Seeds from certified sources sown in germination beds (under plastic/jute for 3 weeks, then shade) then transplanted to polybags; shade maintained; fertilization per growth stage; pest/disease scouting (damping-off, brown eye spot); sun-hardening: shade gradually removed ~2 months before field planting",
            timing="Seedlings to planting: up to ~1 year; transplant-ready at 30–40 cm with 1–2 pairs primary branches",
            control_summary="Substrate pH 5.4–6.8 (5.6–6.2 germination), EC 0.5–3 mS/cm; light 20–40 % at germination; 50 % shade net for hardening; 3–4 (clonal cuttings) / 4–6 (seed) pairs of true leaves",
            roles=(
                "Nursery manager",
                "technician",
            ),
            cte_code="P",
            cte_note="seed/planting-material lot, variety (e.g. Batian, Ruiru 11, clone code), nursery certification, sowing date",
        ),
        CropStage(
            key="cof_shade_establishment",
            order=2,
            name="Shade-tree establishment",
            description="Shade trees established at least 1 year before coffee planting; rows throughout the garden; in agroforestry: ~8×8 m (Arabica) / ~6.5×6.5 m (Robusta) or one shade row per 4 coffee rows; alternative temporary shade (banana) at 6×6 m",
            timing="≥1 year before planting; permanent",
            control_summary="Shade-tree species/spacing; canopy height kept ≤4–5 m",
            roles=(
                "Farm manager",
                "extension officer",
            ),
            cte_code="P",
            cte_note="field map, shade-tree inventory",
        ),
        CropStage(
            key="cof_field_planting",
            order=3,
            name="Field planting",
            description="Holes prepared and pegged; planted at start of main rains within 2–3 weeks of onset, morning/late afternoon; seedling soaked, pot removed without disturbing roots, collar at soil level (no deep planting), TSP/SSP/DAP handful in root zone away from stem, firm soil, temporary shade + mulch ring (not touching stem), watering; gap replanting to full stand",
            timing="Planting → first commercial crop: production profitable from ~5th year (first flowers in 3rd year)",
            control_summary="Planting depth; fertilizer placement; mulch; survival/gap %",
            roles=("Planting crew",),
            cte_code="P",
            cte_note="field/growing area, planting date, plant population, material lot",
        ),
        CropStage(
            key="cof_field_establishment",
            order=4,
            name="Young-block establishment care",
            description="Mulching (moisture, weed, temperature moderation), watering in dry spells (≈2×/week), hand weeding (half-moon hoe), pest checks",
            timing="First 1–2 years",
            control_summary="Mulch not touching stem; irrigation frequency",
            roles=("Field worker",),
            cte_code="P",
            cte_note="activity records",
        ),
        CropStage(
            key="cof_fertilization",
            order=5,
            name="Fertilization & nutrition",
            description="Programmed applications by age/season — e.g. 50 g CAN/seedling at 6 months, 80 g NPK 17:17:17/tree after 1 year; Robusta programs include lime where soil pH <5.5 plus organic manure pre-plant and split N applications; foliar feed after 4 months in nursery",
            timing="2–4 rounds/year by program",
            control_summary="Dose per tree/ha; soil pH; split timing vs rainy season",
            roles=(
                "Field worker",
                "agronomist",
            ),
            cte_code="P",
            cte_note="fertilizer application records (product, rate, date, block)",
        ),
        CropStage(
            key="cof_pruning_desuckering",
            order=6,
            name="Pruning & desuckering",
            description="Systems: single- vs multi-stem; capped vs uncapped (free growth); main pruning regulates primaries (max 3–4 stems/tree), tipping at ~1.8–2.1 m, secondary pruning (laterals carry 2 crops then removed), removal of dry/interlocking/inward branches, bearing-height maintenance (4.5–5.5 ft by zone); desuckering removes water shoots with secateurs while young; every 2 months (capped) or 3–4 months (uncapped); stumping of old unproductive stems; pruning after main harvest, before flowering",
            timing="Annually + regular sucker rounds",
            control_summary="Stem count; bearing height; cut hygiene (pruning saw)",
            roles=(
                "Pruning crew",
                "supervisor",
            ),
            cte_code="P",
            cte_note="activity records (operation, block, date, crew)",
        ),
        CropStage(
            key="cof_shade_management",
            order=7,
            name="Shade management",
            description="Shade trees pruned/thinned at start of rains for aeration & light (limits coffee leaf rust and twig borer); kept ≤4–5 m; avoid over-shading (internode elongation, lower yield)",
            timing="1–2×/year",
            control_summary="Canopy density; tree height",
            roles=("Field worker",),
            cte_code="P",
            cte_note="activity records",
        ),
        CropStage(
            key="cof_flowering_fruit_development",
            order=8,
            name="Flowering & cherry development",
            description="First rains after dry spell trigger mass flowering (white jasmine-scented flowers, last days); fruit develops over 6–8 months (Arabica) / 8–11 months (Robusta) to bright-red cherry; staggered flowering means green, yellow, red, overripe cherries coexist",
            timing="Flowering → ripe cherry: 6–11 months by species",
            control_summary="Flowering dates (harvest forecasting); cherry-development duration",
            roles=("Agronomist",),
            cte_code="P",
            cte_note="flowering date records per block (harvest forecasting)",
        ),
        CropStage(
            key="cof_pest_disease_management",
            order=9,
            name="Pest & disease management (IPM)",
            description="Monitoring & control of coffee leaf rust (Hemileia), coffee berry borer (CBB), black coffee twig borer, root mealybug, brown eye spot; cultural controls (sanitation picking of overripe/raisin cherries, pruning, shade balance), chemical control per label; harvest frequency used as CBB life-cycle break",
            timing="Continuous; peak around harvest",
            control_summary="PPP records (see FV-GFS 32.02.01 fields); PHI compliance; scouting thresholds",
            roles=(
                "IPM scout",
                "agronomist",
                "applicator",
            ),
            cte_code="P",
            cte_note="PPP application record: crop/variety, location (farm+field), exact dates, trade name + AI, PHI, amount & rate, equipment, reason (target pest), applicator, authorizer, weather at application",
        ),
        CropStage(
            key="cof_harvest_picking",
            order=10,
            name="Harvest (selective picking / stripping)",
            description='Selective hand-picking ("priming") of only bright-red ripe cherries — the quality method; repeated every 7–14 days; first pass "fly picking"; 4–6 main pickings at 10–15-day intervals + final strip of remaining cherry (CBB sanitation); strip-picking (all cherries at once) and mechanical harvesting used for Robusta/flat terrain; cherries kept out of sun, in clean bags (never fertilizer bags), processed same day',
            timing="Harvest window ≈10–12 weeks; ripe cherry at peak weight",
            control_summary="Ripe = deep red/glossy; unripe left on tree (does not ripen post-harvest); overripe/raisin picked separately; picker technique (twist, no peduncle damage)",
            roles=(
                "Pickers (paid per kg)",
                "harvest supervisor",
            ),
            cte_code="H",
            cte_note="H — commodity (coffee, species/variety), quantity (kg cherry), farm + field, harvest date, immediate recipient (wet mill/station), ref. document; picker/crew record",
        ),
        CropStage(
            key="cof_cherry_reception_sorting",
            order=11,
            name="Reception, floatation & pre-cleaning",
            description="Cherries delivered to wet mill ideally within 8 h of picking; weighed; hand sorting of debris; floatation/siphon tanks separate light/floaters (insect-damaged, empty, dry cherries) and stones; size grading/winnowing optional",
            timing="Same day",
            control_summary="Delivery time cherry→mill; floaters %; clean water",
            roles=(
                "Mill operator",
                "weigher",
            ),
            cte_code="Q",
            cte_note="/pre-IP — reception record: kg received per lot/day, farmer/plot source, floaters % (internal traceability)",
        ),
        CropStage(
            key="cof_pulping",
            order=12,
            name="Pulping (depulping)",
            description="Mechanical pulper removes exocarp + pulp, leaving beans in mucilage (parchment); unripe-cherry separation where fitted; pulper adjusted to cherry size to limit pulper cuts",
            timing="Same day as reception",
            control_summary="Pulper calibration; pulper-cut %; water use 2–10 L/kg cherry (full-wash)",
            roles=("Mill operator",),
            cte_code="T",
            cte_note="-adjacent (wet-mill internal transformation; lot continuity kept)",
        ),
        CropStage(
            key="cof_fermentation",
            order=13,
            name="Fermentation (mucilage breakdown)",
            description="Parchment in fermentation tanks; microbial breakdown of mucilage; 10–48 h typical (commonly 12–36 h) depending on altitude/temperature; controlled by feel test (parchment rubs clean = done), smell, tank temperature; semi-wash (demucilager) skips fermentation entirely",
            timing="10–48 h (full-wash); 0 h (semi-wash)",
            control_summary="Duration; ambient/water temperature; over-fermentation → sour/off flavours; clean tank paint/water",
            roles=(
                "Mill operator",
                "quality supervisor",
            ),
            cte_code="Q",
            cte_note="fermentation record: tank, start/end time, duration, temperature/feel test result (lot-linked)",
        ),
        CropStage(
            key="cof_washing_grading",
            order=14,
            name="Washing & water grading",
            description="Parchment washed in concrete channels with paddles to remove all fermented mucilage; re-graded by weight/density in channels (heavier = better); soaking where practiced",
            timing="1–2 h",
            control_summary="Water cleanliness; grade separation by density",
            roles=("Mill operator",),
            cte_code="Q",
            cte_note="wash record; grade streams become separate sub-lots",
        ),
        CropStage(
            key="cof_drying",
            order=15,
            name="Drying (patio / raised bed / mechanical)",
            description="Parchment dried on concrete patios, tarps or raised mesh tables, raked/turned continuously; 8–15 days to 11–12 % moisture (mechanical dryers ≈40 °C max); Kenya staged protocol: skin drying (55→45 % MC), white drying (44→35 %, shaded 10:30–15:00 on hot days), soft black (35→25 %, sun only, 48–50 h), hard black (25→12 %), conditioning (12→11 %); naturals (whole cherry) dry 14–21 days (18–20 days); cover against rain/night dew (rewetting → mould)",
            timing="8–15 days parchment; 14–21 days cherry",
            control_summary='Target moisture 11–12 % (10–12 % per CQI; parchment "jade green" bean, bite test); drying rate (too fast → cracked parchment; too slow → fermented/mouldy); bean temp ≤40 °C mechanical',
            roles=(
                "Dryer operator",
                "farm workers (turning shifts)",
            ),
            cte_code="Q",
            cte_note="drying record: method, start/end, turning log, final moisture % (moisture meter), lot ID",
        ),
        CropStage(
            key="cof_resting_conditioning",
            order=16,
            name="Resting / curing",
            description="Dried parchment (or natural cherry) rested in silos/bags to homogenize moisture and improve cup; 15–60 days (naturals longer)",
            timing="15–60 days",
            control_summary="Moisture uniformity; ventilation; mould risk if MC uncontrolled",
            roles=("Warehouse operator",),
            cte_code="Q",
            cte_note="storage/conditioning record",
        ),
        CropStage(
            key="cof_hulling",
            order=17,
            name="Hulling / milling",
            description="Huller removes dry parchment + silver skin (or the whole dried husk for naturals); machine calibrated to bean size; over-dry beans break, wet beans crush; winnowing of remaining husk",
            timing="Hours (batch)",
            control_summary="Moisture at hulling 11–12 % (rattle test); machine calibration; breakage %",
            roles=("Mill operator",),
            cte_code="T",
            cte_note="hulling input parchment lot → green-bean lot (mass balance: 5 kg cherry → ~1 kg green)",
        ),
        CropStage(
            key="cof_cleaning_grading_sorting",
            order=18,
            name="Cleaning, grading & sorting",
            description="Air cleaning (dust/husk); screen sizing (screens measured in 1/64 in; green beans 12–19 screens); density sorting on shaking tables; colour sorting (optical + hand-sorting for defects); foreign-matter/destoning (magnets)",
            timing="Hours–days per lot",
            control_summary="Screen size distribution; defect counts (black, sour, broken, insect); density bands",
            roles=(
                "Sorter",
                "machine operator",
                "QC",
            ),
            cte_code="Q",
            cte_note="grading record per lot: screen profile, defect counts, density/colour results",
        ),
        CropStage(
            key="cof_quality_classification",
            order=19,
            name="Quality evaluation & classification",
            description="Visual + cupping evaluation; classification criteria: processing method, screen size, defect count, altitude, density, region, variety, cup quality; blending lots to buyer spec (uniform size/density/moisture)",
            timing="Per lot/contract",
            control_summary="Cup score; defect tolerance per grade (e.g. commercial grades); blend spec",
            roles=(
                "Q-grader / QC",
                "exporter",
            ),
            cte_code="Q",
            cte_note="classification & cupping record; grade/lot spec becomes the trade item description",
        ),
        CropStage(
            key="cof_storage",
            order=20,
            name="Storage of green coffee",
            description="Green coffee bagged (jute) or bulk-siloed; stored dry, off the floor, away from odour sources; monitored for moisture and pests; moisture verified with meter before shipment",
            timing="Weeks–months",
            control_summary="Moisture 10–12 % at shipment; RH/temperature; odour isolation; fumigation records if any",
            roles=("Warehouse operator",),
            cte_code="Q",
            cte_note="/S prep — inventory lot, storage location, moisture checks",
        ),
        CropStage(
            key="cof_export_shipping",
            order=21,
            name="Export shipping",
            description="Lots containerized (bags or bulk); docs: contract (FCC/CMAA-style grade terms), ICO/phytosanitary certificates, weight & moisture certificate; fungus risk from temp/humidity swings in transit managed",
            timing="Transit per destination",
            control_summary="Container hygiene; moisture; lot identity maintained",
            roles=("Exporter logistics",),
            cte_code="S",
            cte_note="S — TLC, qty, product description, ship-from/ship-to, date, TLC source, ref. doc (§1.1340); EPCIS shipping",
        ),
    ),
)

CACAO_PACK = CropPack(
    crop_key="cacao",
    crop_name="Cacao (Theobroma cacao)",
    version=1,
    stages=(
        CropStage(
            key="cac_nursery_seedling",
            order=1,
            name="Nursery & seedling production",
            description="Healthy pods from high-yielding mother trees (e.g. 50–100 pods/tree/yr; pod ≥350 g, thin husk, >35 bold beans) opened; seeds sown immediately after mucilage removal, shallow horizontal, in black polybags (25×12.5 cm) of forest topsoil; nursery under ~50 % shade; daily watering, weeding, removal of diseased seedlings (seedling blight = too much shade/wet)",
            timing="3–4 months in bags; 4–6 months to planting",
            control_summary="Shade 50 % (→70 % light before lifting); 10–15 % weak seedlings culled; pod/seed source identity",
            roles=(
                "Nursery worker",
                "agronomist",
            ),
            cte_code="P",
            cte_note="seed lot, mother-tree/clone ID, pod source, sowing date (genetic traceability)",
        ),
        CropStage(
            key="cac_grafting_clone_production",
            order=2,
            name="Grafting / clonal propagation",
            description="Patch budding or soft-wood (cleft) grafting of elite clone buds onto 2–3-month rootstock seedlings; graft tied with polythene; scion from approved clone (clonal fidelity for yield/bean size/flavour/disease tolerance)",
            timing="Grafted plants ready months later",
            control_summary="Clone identity (e.g. NSIC-approved clones); graft take %; budwood sanitation",
            roles=("Grafting technician",),
            cte_code="P",
            cte_note="clone code, rootstock lot, grafting date (traceability of planting material)",
        ),
        CropStage(
            key="cac_hardening_off",
            order=3,
            name="Hardening off",
            description="Shade reduced to 20–30 % a few weeks before field planting to acclimatize seedlings to direct sun",
            timing="2–4 weeks",
            control_summary="Light level; no wilt",
            roles=("Nursery worker",),
            cte_code="P",
            cte_note="nursery record",
        ),
        CropStage(
            key="cac_field_planting",
            order=4,
            name="Field planting",
            description="Planting at start of wet season with good soil moisture; seedlings (3–4 months, not pot-bound) set with temporary shade (dry palm fronds / banana / Gliricidia); infilling of gaps from reserve stock; planting shock avoided (taproot care)",
            timing="Planting → first flowering: 2 yrs (clones) / 4 yrs (seedlings)",
            control_summary="Survival %; temporary shade; rainfall timing",
            roles=("Planting crew",),
            cte_code="P",
            cte_note="field/growing-area ID, planting date, plant density, plant material lot",
        ),
        CropStage(
            key="cac_shade_management",
            order=5,
            name="Shade management",
            description="Gliricidia/other shade trees thinned when seedlings 6–9 months; by 3–4 years only ~1 shade tree per 11 cacao trees (≈90/ha); temporary food-crop shade (banana) removed 9–12 months after planting in a wet period; mature cacao needs ~75 % sunlight to canopy, ≥10–15 % light filtered by shade, 5–10 % light at ground",
            timing="Continuous → thinning at 6–9 months and 9–12 months",
            control_summary="Shade %, tree ratio, light penetration",
            roles=("Farm worker",),
            cte_code="P",
            cte_note="activity records",
        ),
        CropStage(
            key="cac_weeding_slashing",
            order=6,
            name="Weeding & slashing",
            description="Ring weeding around seedlings (ring diameter = seedling height, 60–100 cm) every 6–12 weeks; slashing between rows before canopy closure; weeds recycled as mulch (without seed heads)",
            timing="Every 6–12 weeks",
            control_summary="Ring size; mulch practice",
            roles=("Farm worker",),
            cte_code="P",
            cte_note="activity records",
        ),
        CropStage(
            key="cac_formative_pruning",
            order=7,
            name="Formative pruning / training",
            description="Train to one strong stem; set first jorquette at 1–1.5 m (intercropping) by nipping; retain 4–5 strong fan branches per tier; select one vigorous chupon for next tier; remove competing stems/chupons",
            timing="From 6–12 months after planting (jorquetting 6–12 months)",
            control_summary="Jorquette height 1–1.5 m; fan count 4–5; single stem",
            roles=(
                "Pruning worker",
                "supervisor",
            ),
            cte_code="P",
            cte_note="activity records",
        ),
        CropStage(
            key="cac_sanitary_pruning",
            order=8,
            name="Sanitary & structural pruning (mature)",
            description="Annual/periodic pruning: canopy architecture (umbrella/Y, spread 3.8–4.2 m, height 2.7–4 m), removal of dead/diseased branches, excess chupons within 60 cm of jorquette, water shoots, epiphytes, ant nests, rotten pods; Bordeaux paste on large cuts to block fungal entry; retain 20–30 leaves per developing pod; done after main harvest (Aug–Sep in India; light pruning mid-season by region)",
            timing="1–3×/year (annual main + light rounds in humid zones)",
            control_summary="Tree height 3.5–4 m; leaf:pod ratio 20–30; wound treatment",
            roles=("Pruning worker",),
            cte_code="P",
            cte_note="activity records (incl. fungicide paste use)",
        ),
        CropStage(
            key="cac_phytosanitary_management",
            order=9,
            name="Phytosanitary management",
            description="Monitoring/control of black pod (Phytophthora), cocoa pod borer, swollen shoot virus, mirids/capsids, rodents/birds; removal & destruction of infected/damaged pods during harvest rounds; hygiene pruning; PPP applications per label",
            timing="Continuous; peak with pod load",
            control_summary="PPP record fields (FV-GFS 32.02.01); infected-pod removal rate; vector control",
            roles=(
                "IPM scout",
                "agronomist",
            ),
            cte_code="P",
            cte_note="PPP application record + phytosanitary observations",
        ),
        CropStage(
            key="cac_flowering_pollination",
            order=10,
            name="Flowering & pollination",
            description="Year-round flowering (main flush Dec–Mar under Indian conditions); tiny flowers on trunk/branches (cushions); pollinated by ceratopogonid midges; fruit development 135–170 days from pollination to mature pod",
            timing="135–170 days",
            control_summary="Flower/cherelle counts; pod-set; weather",
            roles=("Agronomist",),
            cte_code="P",
            cte_note="phenology records (harvest forecasting)",
        ),
        CropStage(
            key="cac_harvest_pod_picking",
            order=11,
            name="Harvest (pod picking)",
            description="Maturity judged by pod colour change (green→yellow/orange, red→orange; cultivar-specific); ripe pods cut at the stalk with a sharp knife/machete/harvester (never pulled/twisted — flower-cushion damage → canker); harvest rounds every 10–15 days (weekly at peak); diseased/damaged/unripe/overripe pods separated and discarded; over-ripe pods cause viviparous germination",
            timing="Rounds every 10–15 days; pods can stay on tree ~1 month after maturity",
            control_summary="Pod maturity index = colour (+ days after pollination); pod condition; separation of rejects",
            roles=(
                "Harvest worker (picking rounds)",
                "supervisor",
            ),
            cte_code="H",
            cte_note="H — commodity (cacao), qty (pods/kg wet beans), farm + plot, harvest date, immediate recipient (breaking/fermentation site), ref. doc",
        ),
        CropStage(
            key="cac_pod_breaking",
            order=12,
            name="Pod storage & pod breaking",
            description="Harvested pods may be stored 2–4 days max before opening (short pod storage promotes pre-fermentation; beyond 4 days degrades quality); pods broken crosswise with wooden mallet/machete; beans extracted with placenta/husk removed; husk composted/used as feed",
            timing="Breaking within 2–4 days of harvest",
            control_summary="Pod storage days; bean separation quality; discard of flat/germinated/mouldy beans",
            roles=(
                "Bean extractor",
                "supervisor",
            ),
            cte_code="Q",
            cte_note="/IP prep — pod-lot → wet-bean lot: kg wet beans, pod count, opening date (conversion ~25–45 beans/pod)",
        ),
        CropStage(
            key="cac_fermentation",
            order=13,
            name="Fermentation",
            description="Wet beans loaded into clean, drained, insulated boxes (or heaps) within 24 h of pod opening, adequate bean mass for heat build-up, covered with 2+ layers of banana/plantain leaves; exothermic fermentation; turning schedule: first turn at 24–48 h, then every 2–3 days (box systems transfer between boxes); monitored daily via temperature, acidity (pH), odour, colour, cut tests; endpoint: peak 45–50 °C, pH ≈4.5 (from pulp ~3.5), purple → light pink/brown beans, fruity → acetic aroma",
            timing="5–7 days typical (Forastero/Trinitario 5–7 d; Criollo 2–3 d); >120 h risks over-fermentation",
            control_summary="Temperature peak 45–50 °C; pH trajectory; turning count/times (e.g. Forastero turns at 48 & 96 h); min bean mass; no water contact",
            roles=(
                "Fermentation manager",
                "farm workers",
            ),
            cte_code="Q",
            cte_note="/T — fermentation record per lot: box/heap ID, load time, turning schedule + times, daily temperatures, pH, end date, cut-test snapshot",
        ),
        CropStage(
            key="cac_drying",
            order=14,
            name="Drying (sun / solar / artificial)",
            description="Drying begins immediately after fermentation to stop fermentation; beans spread ≤3–5 cm thick (≤6 cm / 40 kg wet beans per m² per ICCO), turned 3–4× daily (≈every 2 h daylight, tempered at night), heaped & covered at night/rain; solar dryers/covered platforms for fine flavour (slow, even, 5–7 days); artificial dryers ≤60 °C (UWI) / bean temp ≤65 °C (ICCO), heat-exchanger type only (no direct-fire smoke → PAH/odour contamination); protected from rodents/birds/livestock, elevated platforms",
            timing="Sun: 5–10 days (6–10 d ICCO; 5–7 d fine flavour)",
            control_summary="Moisture endpoint 6–8 % (UWI) / ≤7.5 % (ISO 2451); drying rate (fast drying traps acid → acidic beans; <6 % → breakage; >8 % → mould/OTA risk); layer thickness; turning count",
            roles=(
                "Drying supervisor",
                "farm workers",
            ),
            cte_code="Q",
            cte_note="drying record: method, start/end, turning log, moisture meter readings, no-mixing-of-stages identification",
        ),
        CropStage(
            key="cac_grading_cut_test",
            order=15,
            name="Grading & cut test",
            description="Cut test (ISO 2451:2017): 300 beans cut lengthwise (FDA method: 100 beans) examined in daylight; defect classes counted: mouldy, slaty, insect-damaged, germinated, flat (+ clusters, broken, smoky); producing-country grades: Grade I ≤3 % mouldy / ≤3 % slaty / ≤3 % combined insect+germinated+flat; Grade II ≤4 % / ≤8 % / ≤6 %; moisture ≤7.5 %; bean count grading (Large ≤100, Medium 101–120 beans/100 g); international trade classes via FCC/CMAA contracts (Good fermented ≤5 % slaty / ≤5 % mouldy+insect)",
            timing="Per lot, pre-shipment",
            control_summary="Cut-test %; moisture; bean count/100 g; foreign matter, odour",
            roles=(
                "QC grader",
                "warehouse",
                "exporter QC",
            ),
            cte_code="Q",
            cte_note="grading record per lot: cut-test counts (300 beans), moisture %, grade assigned, bean count",
        ),
        CropStage(
            key="cac_bagging_storage",
            order=16,
            name="Bagging & storage",
            description="Dried graded beans bagged (jute, standard export bags) or bulk-stored; stored dry, ventilated, off the ground, protected from rain/pests/odours; moisture <8 % maintained to prevent secondary mould/OTA",
            timing="Weeks–months",
            control_summary="Moisture <7.5–8 %; storage hygiene; lot segregation (no mixing of drying stages/lots)",
            roles=("Warehouse operator",),
            cte_code="Q",
            cte_note="/S prep — bag/lot IDs, weights, storage location, moisture checks",
        ),
        CropStage(
            key="cac_export_shipping",
            order=17,
            name="Export shipping",
            description="Sampling per ISO 2292, moisture per ISO methods; quality claims per ISO 2451 and FCC/CMAA contract terms; container loading with humidity control (fungus risk from temp swings); docs: contract, certificate of origin, phytosanitary, weight/quality certificate",
            timing="Transit per destination",
            control_summary="Lot identity; container conditions",
            roles=("Exporter logistics",),
            cte_code="S",
            cte_note="S — TLC, qty, product description, ship-from/ship-to, date, TLC source, ref. doc; EPCIS shipping",
        ),
    ),
)


#: All built-in packs, keyed by crop key (master data — real agronomy, cited).
CROP_PACKS: dict[str, CropPack] = {
    "banana": BANANA_PACK,
    "coffee": COFFEE_PACK,
    "cacao": CACAO_PACK,
}


#: Legacy spellings -> canonical crop codes. The crop's common industry name is
#: **cacao** (the tree, pods and raw beans — "cocoa" names the PROCESSED products:
#: cocoa liquor/butter/powder). The product spelling `cocoa` is tolerated only as
#: a lookup alias so legacy data never forks the pack (A2A freeze 2026-12-08).
CROP_KEY_ALIASES = {"cocoa": "cacao"}


def get_pack(crop_key: str, version: int | None = None) -> CropPack | None:
    """The pack for a crop key — exact version, else None. Legacy spellings
    (e.g. `cocoa` -> `cacao`) resolve to the same pack."""
    pack = CROP_PACKS.get(CROP_KEY_ALIASES.get(crop_key, crop_key))
    if pack is not None and version is not None and pack.version != version:
        return None
    return pack


def generic_pack(crop_key: str, crop_name: str, stage_names: tuple[str, ...]) -> CropPack:
    """Build a minimal pack for ANY crop (FR-SFT-140) from operator-declared
    stage names. Stage keys are slugged from crop key + name and stay stable
    once created."""
    stages = []
    for i, name in enumerate(stage_names, start=1):
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        stages.append(
            CropStage(
                key=f"{crop_key}_{slug}",
                order=i,
                name=name,
                description=f"Operator-defined stage: {name}",
                timing="",
                control_summary="",
            )
        )
    return CropPack(crop_key=crop_key, crop_name=crop_name, version=1, stages=tuple(stages))
