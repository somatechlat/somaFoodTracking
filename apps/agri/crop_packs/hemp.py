# SPDX-License-Identifier: Apache-2.0
"""Industrial-hemp chains (``hmp_*``, AM 003-2025) — shared field stages + 3 packs.

Structural split of the former ``apps/agri/crop_packs.py`` (REQ-QUAL-04): the
stage rows below are moved verbatim — the ``hmp_*`` stage keys are FROZEN as
researched and must never be renamed.
"""
from __future__ import annotations

from apps.agri.crop_packs.base import CropPack, CropStage

# --- cannabis vertical packs (docs/plans/2026-12-08-cannabis-chains-research.md)
#
# Stage keys `hmp_*` (14, three product packs sharing the field stages) and
# `can_*` (15, controlled-environment) are FROZEN exactly as researched — never
# renamed. Gate columns (`operation`) follow docs/31 §10.2: planting/sowing
# needs Lic. 2/3/4, propagation/genetics needs Lic. 2/6, processing needs
# Lic. 5, commercialization/export needs Lic. 7 (AM 003-2025). There is NO
# transport license under AM 003-2025 — none is modeled, none may be invented.

_HMP_FIELD_ESTABLISHMENT = {
    "key": "hmp_field_establishment",
    "name": "Field establishment",
    "description": (
        "Firm, fine seedbed; soil test ahead of planting; deep well-drained soils preferred, "
        "pH 6.2-7.0; fertility per soil test (fiber: N 50-60 lb/A; grain: N 100-130, "
        "P 45-75, K 35-100 lb/A); previous-crop and field-location record (GACP field record)"
    ),
    "timing": "Pre-sowing",
    "control_summary": ("Soil pH; seedbed firmness; soil temperature >=50 F at sowing; drainage"),
    "roles": ("Farm manager", "agronomist"),
    "cte_code": "P",
    "cte_note": "field ID, soil test ref, fertility plan, establishment date",
    "operation": "planting_sowing",
}
_HMP_SOWING = {
    "key": "hmp_sowing",
    "name": "Sowing",
    "description": (
        "Direct seeding after frost risk; drill 1/4-1/2 in deep; rates by product: fiber "
        "40-60 lb/A pure live seed (rows 6-8 in), grain 435k-653k live seeds/A "
        "(10-15 seeds/ft2); certified low-THC cultivar"
    ),
    "timing": "Mid-April to early June (soil >=50 F); grain late May to late June",
    "control_summary": (
        "Seeding rate; depth; target plant population; seed lot + cultivar identity "
        "(genetic traceability)"
    ),
    "roles": ("Planting crew",),
    "cte_code": "P",
    "cte_note": "seed lot, cultivar, rate, sowing date, field",
    "operation": "planting_sowing",
}
_HMP_STAND_MANAGEMENT = {
    "key": "hmp_stand_management",
    "name": "Stand management & crop protection",
    "description": (
        "Stand counts; weed control by competitive canopy; irrigation where available; "
        "scouting; plant-protection products only where registered; input records per GACP "
        "(name/product, date, quantity, reason, person)"
    ),
    "timing": "Vegetative, continuous",
    "control_summary": "Stand count vs target; weed pressure; input applications (product, dose, reason)",
    "roles": ("Farm worker", "IPM scout"),
    "cte_code": "P",
    "cte_note": "agronomic activity (+ input_application where inputs used)",
    "operation": "planting_sowing",
}
_HMP_SEXING_ROGUEING = {
    "key": "hmp_sexing_rogueing",
    "name": "Sexing & rogueing",
    "description": (
        "In floral/CBD production, male plants are removed before pollen release - "
        "pollination sets seed and reduces cannabinoid content; monoecious cultivars "
        "differ; rogue off-types for stand uniformity"
    ),
    "timing": "Pre-flowering",
    "control_summary": "% males removed; cultivar sex expression; rogue counts",
    "roles": ("Farm worker",),
    "cte_code": "P",
    "cte_note": "agronomic activity (sexing round, counts)",
    "operation": "planting_sowing",
}
_HMP_MATURITY_MONITORING = {
    "key": "hmp_maturity_monitoring",
    "name": "Maturity monitoring & compliance testing",
    "description": (
        "Product-specific maturity indices: fiber - cut window early bloom to early seed "
        "set (~20% female flowering); grain - 70-80% seed maturity, harvest before "
        "shattering/rain; CBD - stigma white-to-amber transition + trichome assessment; "
        "pre-harvest total-THC compliance sampling with disposal route if above threshold"
    ),
    "timing": "Final 2-4 weeks pre-harvest",
    "control_summary": (
        "Maturity index per product; compliance sample ID + lab THC result vs jurisdiction "
        "threshold; shattering/weather risk"
    ),
    "roles": ("Agronomist", "compliance officer", "sampler"),
    "cte_code": "Q",
    "cte_note": "pre-harvest inspection: maturity observations, compliance sample ref, test result",
    "operation": "",
}
_HMP_FIBER_HARVEST_CUTTING = {
    "key": "hmp_fiber_harvest_cutting",
    "name": "Fiber harvest (cutting)",
    "description": (
        "Cut between early bloom and seed set; sickle-bar/disc mower (standard swathers "
        "cannot handle 8-12 ft stands); cut 2-4 in above soil; lay uniform windrows, "
        "stalks oriented one way; standing moisture ~40% at cut then field dry"
    ),
    "timing": "70-100 DAP; late Aug to early Sep",
    "control_summary": "Cut height; windrow evenness/layer thickness; cut date vs maturity window",
    "roles": ("Harvest crew",),
    "cte_code": "H",
    "cte_note": "commodity (hemp fiber), biomass qty, field, cut date, immediate recipient",
    "operation": "",
}
_HMP_FIELD_RETTING = {
    "key": "hmp_field_retting",
    "name": "Field (dew) retting",
    "description": (
        "Controlled microbial pectin breakdown separating bast from hurd; stalks left on "
        "ground, flipped/tedded ~every 6 days; retting typically 21-28 days; readiness = "
        "snap test (hurd chips fall, bast bends); retting stops below 15% moisture"
    ),
    "timing": "2-4 weeks (weather-driven)",
    "control_summary": (
        "Retting days; flip count; snap-test outcome; moisture <15% before baling; weather log"
    ),
    "roles": ("Harvest crew", "supervisor"),
    "cte_code": "Q",
    "cte_note": "retting status record per field lot",
    "operation": "",
}
_HMP_BALING_STORAGE = {
    "key": "hmp_baling_storage",
    "name": "Baling & storage",
    "description": (
        "Bale at ~10% moisture (12-14% acceptable); round/square bales; store off the "
        "ground, protected from rain - no outdoor plastic (wicking/rot); bale IDs to "
        "processor"
    ),
    "timing": "After retting",
    "control_summary": "Bale moisture <=10-14%; storage hygiene; bale identity/lots",
    "roles": ("Warehouse operator",),
    "cte_code": "IP",
    "cte_note": "lot_creation (bale lots: count, weight, moisture, storage location)",
    "operation": "",
}
_HMP_GRAIN_HARVEST = {
    "key": "hmp_grain_harvest",
    "name": "Grain harvest",
    "description": (
        "Straight-combine at 70-80% seed maturity when shattering begins; harvest before "
        "heavy rain/wind; seed moisture 10-20% at combine; combine settings approx. grain "
        "sorghum, slow 2-3 mph, head below grain heads; clean equipment (food-safety "
        "sanitation)"
    ),
    "timing": "Early Sep to early Oct",
    "control_summary": "% seed maturity; grain moisture at combine; shattering loss; equipment cleanliness",
    "roles": ("Harvest crew",),
    "cte_code": "H",
    "cte_note": "grain qty, moisture, date, field, recipient (dryer)",
    "operation": "",
}
_HMP_GRAIN_DRYING = {
    "key": "hmp_grain_drying",
    "name": "Grain drying & aeration",
    "description": (
        "Begin drying within ~1.5 h of harvest; aeration within 3-4 h; forced air/dryers; "
        "dryer air <=140 F with grain temperature <=100 F (toasting/oil damage); target "
        "8-10% moisture for storage; never leave in wagons overnight"
    ),
    "timing": "Hours to days",
    "control_summary": (
        "Grain temp <=100 F/38 C; drying air temp; final moisture 8-10%; time harvest to dryer"
    ),
    "roles": ("Drying supervisor",),
    "cte_code": "T",
    "cte_note": "processing: wet grain lot -> dry grain lot (weights, moisture in/out)",
    "operation": "processing_derivatives",
}
_HMP_GRAIN_CLEANING_STORAGE = {
    "key": "hmp_grain_cleaning_storage",
    "name": "Cleaning & storage",
    "description": (
        "Clean to remove bracts/debris; store at 8-10% moisture (9-10% long-term); "
        "periodic aeration and heating checks (high-oil seed); locked/authorized storage "
        "+ documented movement where regulated; pathogen limits (E. coli, fecal "
        "coliforms, Salmonella not allowed)"
    ),
    "timing": "Weeks to months",
    "control_summary": ("Moisture 8-10%; bin temperature monitoring; lot segregation; sanitation"),
    "roles": ("Warehouse operator",),
    "cte_code": "IP",
    "cte_note": "lot creation + grading/inspection (moisture, purity, pathogen panel ref)",
    "operation": "",
}
_HMP_CBD_HARVEST = {
    "key": "hmp_cbd_harvest",
    "name": "CBD flower harvest",
    "description": (
        "Conventional method mirrors tobacco harvest: cut at base, hang whole plant; hand "
        "harvest protects floral material; harvest at flower maturity - stigma/amber + "
        "trichome assessment; move wet material to drying promptly"
    ),
    "timing": "At flower maturity (bud-to-flower)",
    "control_summary": (
        "Maturity assessment; cut method (whole-plant vs fresh-flower); wet weight per "
        "batch; time to drying"
    ),
    "roles": ("Harvest crew",),
    "cte_code": "H",
    "cte_note": "fresh flower/plant qty, date, field, recipient (drying room)",
    "operation": "",
}
_HMP_FLOWER_DRYING = {
    "key": "hmp_flower_drying",
    "name": "Drying (field-CBD)",
    "description": (
        "Hang plants/buds in dark, ventilated space: 16-23 C and 50-60% RH; industrial "
        "tray/hang drying 15-25 C, 40-60% RH, <=12% moisture at ~6 days; monitor every "
        "3-7 days; fast drying traps chlorophyll/off-flavors; keep dark (light degrades resin)"
    ),
    "timing": "7-14 days",
    "control_summary": "Temp 16-23 C; RH 50-60%; end moisture 10-13%; darkness; airflow",
    "roles": ("Drying supervisor",),
    "cte_code": "Q",
    "cte_note": "drying record: T/RH/duration, start & end weights, moisture readings",
    "operation": "processing_derivatives",
}
_HMP_FLOWER_CURING = {
    "key": "hmp_flower_curing",
    "name": "Curing (field-CBD)",
    "description": (
        "Dried flower sealed in containers; hold water activity 0.55-0.65 aw (ASTM "
        "D8197-22: <0.65 prevents mould, >0.55 prevents breakage); transfer from drying "
        "at approx. 0.58-0.62 aw; reference cure approx. 18 C/60% RH ~2 weeks; ventilate "
        "per readings; finished flower moisture <13%"
    ),
    "timing": ">=2 weeks",
    "control_summary": ("aw 0.55-0.65; container RH 55-65%; temperature stable/cool; burping log"),
    "roles": ("Processing operator",),
    "cte_code": "Q",
    "cte_note": "curing record: container fill, aw readings, duration",
    "operation": "processing_derivatives",
}

HEMP_FIBER_PACK = CropPack(
    crop_key="hemp_fiber",
    crop_name="Industrial hemp - fiber chain",
    version=1,
    stages=(
        CropStage(order=1, **_HMP_FIELD_ESTABLISHMENT),
        CropStage(order=2, **_HMP_SOWING),
        CropStage(order=3, **_HMP_STAND_MANAGEMENT),
        CropStage(order=4, **_HMP_MATURITY_MONITORING),
        CropStage(order=5, **_HMP_FIBER_HARVEST_CUTTING),
        CropStage(order=6, **_HMP_FIELD_RETTING),
        CropStage(order=7, **_HMP_BALING_STORAGE),
    ),
)

HEMP_GRAIN_PACK = CropPack(
    crop_key="hemp_grain",
    crop_name="Industrial hemp - grain chain",
    version=1,
    stages=(
        CropStage(order=1, **_HMP_FIELD_ESTABLISHMENT),
        CropStage(order=2, **_HMP_SOWING),
        CropStage(order=3, **_HMP_STAND_MANAGEMENT),
        CropStage(order=4, **_HMP_MATURITY_MONITORING),
        CropStage(order=5, **_HMP_GRAIN_HARVEST),
        CropStage(order=6, **_HMP_GRAIN_DRYING),
        CropStage(order=7, **_HMP_GRAIN_CLEANING_STORAGE),
    ),
)

HEMP_CBD_PACK = CropPack(
    crop_key="hemp_cbd",
    crop_name="Hemp - CBD flower chain",
    version=1,
    stages=(
        CropStage(order=1, **_HMP_FIELD_ESTABLISHMENT),
        CropStage(order=2, **_HMP_SOWING),
        CropStage(order=3, **_HMP_STAND_MANAGEMENT),
        CropStage(order=4, **_HMP_SEXING_ROGUEING),
        CropStage(order=5, **_HMP_MATURITY_MONITORING),
        CropStage(order=6, **_HMP_CBD_HARVEST),
        CropStage(order=7, **_HMP_FLOWER_DRYING),
        CropStage(order=8, **_HMP_FLOWER_CURING),
    ),
)
