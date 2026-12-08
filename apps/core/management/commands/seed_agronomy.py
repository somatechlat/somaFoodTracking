# SPDX-License-Identifier: Apache-2.0
"""Seed the built-in agronomy catalogs: crop profiles + input materials.

Content is REAL agronomy — JADAM Organic Farming (Young-Han Kim) inputs,
established permaculture practice, standard organic horticulture. Application
RATES are deliberately absent (label/local agronomic guidance decides them).
"""
from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import CropProfile, InputMaterial

JADAM = "JADAM Organic Farming (Young-Han Kim)"
PERMA = "Permaculture practice (Mollison / Holmgren)"
ORG_HORT = "Established organic horticulture"

INPUTS = [
    # --- JADAM -------------------------------------------------------------
    {
        "code": "JMS",
        "name": "Jadam Microbial Solution",
        "system": "jadam",
        "role": "microbial",
        "materials": "Indigenous microorganisms (forest leaf-mold), sea salt, potato.",
        "application": "Soil drench / foliar to boost indigenous soil microbial life.",
        "uom": "L",
        "suitable_stages": [
            "transplant",
            "vegetative",
            "flowering",
            "fruit_set",
            "bud_break",
            "fruit_development",
        ],
        "source": JADAM,
    },
    {
        "code": "JLF",
        "name": "Jadam Liquid Fertilizer",
        "system": "jadam",
        "role": "nutrient",
        "materials": "Fresh plant material (weeds, crop residues, fish residue), sea salt; fermented.",
        "application": "Liquid feed via soil drench or fertigation.",
        "uom": "L",
        "suitable_stages": [
            "transplant",
            "vegetative",
            "flowering",
            "fruit_set",
            "fruit_development",
            "ripening",
        ],
        "source": JADAM,
    },
    {
        "code": "JWA",
        "name": "Jadam Wetting Agent",
        "system": "jadam",
        "role": "wetting",
        "materials": "Saponin extracted from boiled soybean or potato.",
        "application": "Natural surfactant added to foliar sprays to improve coverage.",
        "uom": "L",
        "suitable_stages": ["vegetative", "flowering", "fruit_set", "ripening"],
        "source": JADAM,
    },
    {
        "code": "IMO1",
        "name": "IMO stage 1 — collection",
        "system": "jadam",
        "role": "microbial",
        "materials": "Boiled rice in a wooden box placed in a humid, shaded forest floor.",
        "application": "Collects wild indigenous microorganisms from the forest.",
        "uom": "kg",
        "suitable_stages": ["dormancy", "transplant", "vegetative"],
        "source": JADAM,
    },
    {
        "code": "IMO2",
        "name": "IMO stage 2 — sugar fermentation",
        "system": "jadam",
        "role": "microbial",
        "materials": "IMO1 + brown sugar.",
        "application": "Ferments and stabilizes the collected microbial population.",
        "uom": "kg",
        "suitable_stages": ["dormancy", "transplant", "vegetative"],
        "source": JADAM,
    },
    {
        "code": "IMO3",
        "name": "IMO stage 3 — bran culture",
        "system": "jadam",
        "role": "microbial",
        "materials": "IMO2 + rice bran (moistened), stacked to ferment.",
        "application": "Multiplies microbes on a solid carrier for field application.",
        "uom": "kg",
        "suitable_stages": ["transplant", "vegetative", "flowering"],
        "source": JADAM,
    },
    {
        "code": "IMO4",
        "name": "IMO stage 4 — lactic stage",
        "system": "jadam",
        "role": "microbial",
        "materials": "IMO3 + sea salt + liquid fertilizer, anaerobically fermented.",
        "application": "Finished microbial amendment for soil application.",
        "uom": "kg",
        "suitable_stages": ["transplant", "vegetative", "flowering"],
        "source": JADAM,
    },
    {
        "code": "FPJ",
        "name": "Fermented Plant Juice",
        "system": "jadam",
        "role": "nutrient",
        "materials": "Fast-growing plant tips (barley, sesame, mugwort) + brown sugar; fermented.",
        "application": "Diluted foliar feed for quick vegetative / flowering boost.",
        "uom": "L",
        "suitable_stages": [
            "vegetative",
            "flowering",
            "fruit_set",
            "fruit_development",
            "bud_break",
        ],
        "source": JADAM,
    },
    {
        "code": "OHN",
        "name": "Oriental Herbal Nutrient",
        "system": "jadam",
        "role": "disease",
        "materials": "Garlic, ginger, chili pepper, traditional liquor, brown sugar; fermented.",
        "application": "Foliar / drench for plant vigor and disease resistance.",
        "uom": "L",
        "suitable_stages": ["vegetative", "flowering", "ripening", "bud_break"],
        "source": JADAM,
    },
    {
        "code": "BRV",
        "name": "Brown Rice Vinegar",
        "system": "jadam",
        "role": "disease",
        "materials": "Fermented brown rice vinegar.",
        "application": "Mild-acid foliar for disease suppression (e.g. powdery mildew).",
        "uom": "L",
        "suitable_stages": ["flowering", "fruit_set", "ripening"],
        "source": JADAM,
    },
    {
        "code": "HWPE",
        "name": "Hot Water Pepper Extract",
        "system": "jadam",
        "role": "pest",
        "materials": "Hot-water extract of chili peppers.",
        "application": "Contact repellent against soft-bodied insects.",
        "uom": "L",
        "suitable_stages": ["vegetative", "flowering", "fruit_set"],
        "source": JADAM,
    },
    {
        "code": "CAOH",
        "name": "Calcium hydroxide (slaked lime)",
        "system": "mineral",
        "role": "mineral",
        "materials": "Mineral calcium hydroxide.",
        "application": "Calcium supply; Bordeaux-mixture component with copper sulfate; pH adjust.",
        "uom": "kg",
        "suitable_stages": ["transplant", "fruit_set", "dormancy"],
        "source": ORG_HORT,
    },
    # --- Permaculture ------------------------------------------------------
    {
        "code": "COMPOST",
        "name": "Compost",
        "system": "permaculture",
        "role": "soil",
        "materials": "Balanced carbon/nitrogen plant residues and manure, thermophilic or cold pile.",
        "application": "Soil building before planting; top-dress around plants.",
        "uom": "t/ha",
        "suitable_stages": ["dormancy", "transplant", "post_harvest", "vegetative"],
        "source": PERMA,
    },
    {
        "code": "VERMI",
        "name": "Vermicompost",
        "system": "permaculture",
        "role": "nutrient",
        "materials": "Earthworm castings (Eisenia fetida) from organic residues.",
        "application": "Fine nutrient-rich top-dress or transplant amendment.",
        "uom": "t/ha",
        "suitable_stages": ["transplant", "vegetative", "fruit_set"],
        "source": PERMA,
    },
    {
        "code": "BIOCHAR",
        "name": "Biochar",
        "system": "permaculture",
        "role": "soil",
        "materials": "Pyrolysed biomass, charged (pre-inoculated) with compost or compost tea.",
        "application": "Soil carbon amendment mixed into the root zone — never applied raw.",
        "uom": "t/ha",
        "suitable_stages": ["dormancy", "transplant"],
        "source": PERMA,
    },
    {
        "code": "MULCH",
        "name": "Mulch (straw / wood chip / leaf)",
        "system": "permaculture",
        "role": "mulch",
        "materials": "Straw, wood chips, leaves or pruned biomass.",
        "application": "Surface cover for moisture retention, weed suppression, soil life.",
        "uom": "m³/ha",
        "suitable_stages": ["transplant", "vegetative", "dormancy", "post_harvest"],
        "source": PERMA,
    },
    {
        "code": "GREENMANURE",
        "name": "Green manure / cover crop",
        "system": "permaculture",
        "role": "soil",
        "materials": "Clover, vetch, rye, buckwheat — legumes fix nitrogen.",
        "application": "Off-season or undersown cover; chopped and left or turned in.",
        "uom": "kg/ha",
        "suitable_stages": ["post_harvest", "dormancy"],
        "source": PERMA,
    },
    {
        "code": "COMFREY",
        "name": "Comfrey tea",
        "system": "permaculture",
        "role": "nutrient",
        "materials": "Comfrey leaves (Symphytum officinale, dynamic accumulator) fermented in water.",
        "application": "Potassium-rich liquid feed around fruiting plants.",
        "uom": "L",
        "suitable_stages": ["flowering", "fruit_set", "fruit_development"],
        "source": PERMA,
    },
    {
        "code": "SHEETMULCH",
        "name": "Sheet mulch (no-dig bed)",
        "system": "permaculture",
        "role": "soil",
        "materials": "Cardboard + compost + mulch layers.",
        "application": "Builds new beds without tillage; suppresses weeds.",
        "uom": "m²",
        "suitable_stages": ["dormancy"],
        "source": PERMA,
    },
    {
        "code": "WOODVINEGAR",
        "name": "Wood vinegar (pyroligneous acid)",
        "system": "permaculture",
        "role": "pest",
        "materials": "Condensate from wood pyrolysis, filtered and rested.",
        "application": "Highly diluted foliar / soil conditioner; pest deterrent.",
        "uom": "L",
        "suitable_stages": ["vegetative", "flowering"],
        "source": PERMA,
    },
]

PROFILE_COMMON = {
    "lifecycle": [],
    "stage_inputs": {},
    "stage_activities": {},
    "dashboard_kpis": ["activities_logged", "inputs_used", "days_in_stage", "next_action"],
}

PROFILES = [
    {
        "crop_type": "tomato",
        "display_name": "Tomato",
        "botanical_family": "Solanaceae",
        "rotation_group": "fruit",
        "category": "food",
        "ui_color": "#E2452F",
        "lifecycle": [
            {"key": "transplant", "label": "Transplant", "cta": "Log transplant"},
            {"key": "vegetative", "label": "Vegetative growth", "cta": "Log activity"},
            {"key": "flowering", "label": "Flowering", "cta": "Log activity"},
            {"key": "fruit_set", "label": "Fruit set", "cta": "Log activity"},
            {"key": "ripening", "label": "Ripening", "cta": "Log activity"},
            {"key": "harvest", "label": "Harvest", "cta": "Log harvest"},
        ],
        "stage_inputs": {
            "transplant": ["COMPOST", "VERMI", "CAOH"],
            "vegetative": ["JMS", "JLF", "FPJ", "IMO3"],
            "flowering": ["FPJ", "OHN", "COMFREY"],
            "fruit_set": ["CAOH", "JLF", "COMFREY", "BRV"],
            "ripening": ["OHN", "BRV", "JWA"],
            "harvest": ["COMPOST"],
        },
        "stage_activities": {
            "transplant": ["Harden off seedlings", "Set plants at spacing"],
            "vegetative": ["Prune suckers", "Tie stakes / trellis"],
            "flowering": ["Shake for pollination", "Scout for hornworm"],
            "fruit_set": ["Check blossom-end rot (calcium)", "Thin crowded trusses"],
            "ripening": ["Harvest at breaker stage", "Scout splitting after rain"],
            "harvest": ["Record yield per lot"],
        },
        "notes": "Solanaceae — never follow potato/pepper/aubergine in the same bed "
        "within 2–3 years (family-avoidance rule). Calcium prevents "
        "blossom-end rot at fruit set.",
    },
    {
        "crop_type": "lettuce",
        "display_name": "Lettuce",
        "botanical_family": "Asteraceae",
        "rotation_group": "leaf",
        "category": "food",
        "ui_color": "#6FBF5B",
        "lifecycle": [
            {"key": "transplant", "label": "Sow / transplant", "cta": "Log sowing"},
            {"key": "vegetative", "label": "Vegetative growth", "cta": "Log activity"},
            {"key": "harvest", "label": "Harvest", "cta": "Log harvest"},
        ],
        "stage_inputs": {
            "transplant": ["COMPOST", "VERMI"],
            "vegetative": ["JLF", "FPJ", "JMS", "MULCH"],
            "harvest": ["COMPOST"],
        },
        "stage_activities": {
            "transplant": ["Direct seed or transplant at spacing"],
            "vegetative": [
                "Irrigate steadily (shallow roots)",
                "Watch for aphids",
                "Shade in heat",
            ],
            "harvest": ["Cut-and-come-again or whole head"],
        },
        "notes": "Short cycle leafy crop. Bolts in heat + long days — succession "
        "sow every 2–3 weeks for continuous supply.",
    },
    {
        "crop_type": "blueberry",
        "display_name": "Blueberry",
        "botanical_family": "Ericaceae",
        "rotation_group": "perennial",
        "category": "food",
        "ui_color": "#5B7BD5",
        "lifecycle": [
            {"key": "dormancy", "label": "Dormancy", "cta": "Log winter work"},
            {"key": "bud_break", "label": "Bud break", "cta": "Log activity"},
            {"key": "flowering", "label": "Flowering", "cta": "Log activity"},
            {"key": "fruit_development", "label": "Fruit development", "cta": "Log activity"},
            {"key": "ripening", "label": "Ripening", "cta": "Log activity"},
            {"key": "harvest", "label": "Harvest", "cta": "Log harvest"},
            {"key": "post_harvest", "label": "Post-harvest / pruning", "cta": "Log pruning"},
        ],
        "stage_inputs": {
            "dormancy": ["COMPOST", "MULCH", "BIOCHAR", "SHEETMULCH"],
            "bud_break": ["JMS", "IMO3"],
            "flowering": ["FPJ", "COMFREY"],
            "fruit_development": ["JLF", "FPJ", "MULCH"],
            "ripening": ["OHN", "MULCH"],
            "harvest": [],
            "post_harvest": ["COMPOST", "GREENMANURE", "MULCH"],
        },
        "stage_activities": {
            "dormancy": ["Prune old canes", "Renew mulch layer"],
            "bud_break": ["Check soil pH", "Scout for mummy berry"],
            "flowering": ["Ensure pollinator access", "Protect late frost"],
            "fruit_development": ["Net against birds", "Even irrigation"],
            "ripening": ["Pick in passes", "Chill promptly after picking"],
            "harvest": ["Record yield per lot"],
            "post_harvest": ["Renew mulch", "Plan cane renewal"],
        },
        "notes": "Perennial Ericaceae — requires acidic soil pH 4.5–5.5. Not part of "
        "annual vegetable rotation; the bed stays in place for years.",
    },
    {
        "crop_type": "cannabis",
        "display_name": "Cannabis",
        "botanical_family": "Cannabaceae",
        "rotation_group": "specialty",
        "category": "cannabis",
        "ui_color": "#9B6BC9",
        "lifecycle": [
            {"key": "clone", "label": "Clone / seedling", "cta": "Tag plant"},
            {"key": "vegetative", "label": "Vegetative", "cta": "Log activity"},
            {"key": "flower", "label": "Flowering", "cta": "Log activity"},
            {"key": "flush", "label": "Flush", "cta": "Log flush"},
            {"key": "harvest", "label": "Harvest", "cta": "Log harvest"},
            {"key": "dry", "label": "Dry", "cta": "Log drying"},
            {"key": "cure", "label": "Cure", "cta": "Log curing"},
        ],
        "stage_inputs": {
            "clone": ["JMS", "VERMI"],
            "vegetative": ["JMS", "JLF", "FPJ", "IMO3"],
            "flower": ["OHN", "JLF", "FPJ", "COMFREY"],
            "flush": [],
            "harvest": [],
            "dry": [],
            "cure": [],
        },
        "stage_activities": {
            "clone": ["Assign compliance plant tag", "Record mother plant + strain"],
            "vegetative": ["Set photoperiod 18/6", "Top / train canopy"],
            "flower": ["Switch photoperiod 12/12", "Scout for bud rot / mites"],
            "flush": ["Water-only period before harvest"],
            "harvest": ["Record wet weight per lot", "Attach tag to batch"],
            "dry": ["Control drying room temp/humidity"],
            "cure": ["Burp curing bins", "Record dry weight + loss"],
        },
        "notes": "Cannabis-overlay crop (SFT-06): compliance plant tags, chemotype "
        "(Type I/II/III), and THC/CBD lab results attach to the lot. "
        "Lifecycle extends past harvest (dry + cure) unlike food crops.",
    },
    {
        "crop_type": "pepper",
        "display_name": "Pepper",
        "botanical_family": "Solanaceae",
        "rotation_group": "fruit",
        "category": "food",
        "ui_color": "#F2A33C",
        "lifecycle": [
            {"key": "transplant", "label": "Transplant", "cta": "Log transplant"},
            {"key": "vegetative", "label": "Vegetative", "cta": "Log activity"},
            {"key": "flowering", "label": "Flowering", "cta": "Log activity"},
            {"key": "fruit_set", "label": "Fruit set", "cta": "Log activity"},
            {"key": "harvest", "label": "Harvest", "cta": "Log harvest"},
        ],
        "stage_inputs": {
            "transplant": ["COMPOST", "CAOH"],
            "vegetative": ["JMS", "JLF", "FPJ"],
            "flowering": ["FPJ", "OHN"],
            "fruit_set": ["JLF", "CAOH"],
            "harvest": [],
        },
        "stage_activities": {
            "transplant": ["Set plants after frost risk"],
            "vegetative": ["Trellis support"],
            "flowering": ["Scout thrips"],
            "fruit_set": ["Even irrigation"],
            "harvest": ["Pick at desired color stage"],
        },
        "notes": "Solanaceae — same family-avoidance rotation rule as tomato.",
    },
    {
        "crop_type": "cucumber",
        "display_name": "Cucumber",
        "botanical_family": "Cucurbitaceae",
        "rotation_group": "fruit",
        "category": "food",
        "ui_color": "#3FA37A",
        "lifecycle": [
            {"key": "transplant", "label": "Sow / transplant", "cta": "Log sowing"},
            {"key": "vegetative", "label": "Vegetative", "cta": "Log activity"},
            {"key": "flowering", "label": "Flowering", "cta": "Log activity"},
            {"key": "harvest", "label": "Harvest", "cta": "Log harvest"},
        ],
        "stage_inputs": {
            "transplant": ["COMPOST", "VERMI"],
            "vegetative": ["JLF", "JMS"],
            "flowering": ["FPJ", "BRV"],
            "harvest": [],
        },
        "stage_activities": {
            "transplant": ["Direct seed on trellis"],
            "vegetative": ["Train vines", "Steady water"],
            "flowering": ["Scout for mildew"],
            "harvest": ["Pick young and often"],
        },
        "notes": "Cucurbitaceae — heavy feeder, high water demand.",
    },
    {
        "crop_type": "basil",
        "display_name": "Basil",
        "botanical_family": "Lamiaceae",
        "rotation_group": "leaf",
        "category": "food",
        "ui_color": "#4CAF6E",
        "lifecycle": [
            {"key": "transplant", "label": "Sow / transplant", "cta": "Log sowing"},
            {"key": "vegetative", "label": "Vegetative", "cta": "Log activity"},
            {"key": "harvest", "label": "Harvest", "cta": "Log harvest"},
        ],
        "stage_inputs": {"transplant": ["COMPOST"], "vegetative": ["JLF", "FPJ"], "harvest": []},
        "stage_activities": {
            "transplant": ["Successive sowing every 3 weeks"],
            "vegetative": ["Pinch flower tips"],
            "harvest": ["Cut above leaf pair"],
        },
        "notes": "Lamiaceae — pinch flowers to keep leaves tender.",
    },
    {
        "crop_type": "strawberry",
        "display_name": "Strawberry",
        "botanical_family": "Rosaceae",
        "rotation_group": "perennial",
        "category": "food",
        "ui_color": "#D9557A",
        "lifecycle": [
            {"key": "transplant", "label": "Transplant", "cta": "Log transplant"},
            {"key": "vegetative", "label": "Vegetative", "cta": "Log activity"},
            {"key": "flowering", "label": "Flowering", "cta": "Log activity"},
            {"key": "fruit_development", "label": "Fruit development", "cta": "Log activity"},
            {"key": "harvest", "label": "Harvest", "cta": "Log harvest"},
        ],
        "stage_inputs": {
            "transplant": ["COMPOST", "VERMI", "MULCH"],
            "vegetative": ["JMS", "JLF"],
            "flowering": ["FPJ", "COMFREY"],
            "fruit_development": ["JLF", "MULCH"],
            "harvest": [],
        },
        "stage_activities": {
            "transplant": ["Set crowns at soil level"],
            "vegetative": ["Remove first flower trusses"],
            "flowering": ["Scout for grey mould"],
            "fruit_development": ["Straw mulch under fruit"],
            "harvest": ["Pick every 2–3 days"],
        },
        "notes": "Rosaceae perennial — renew beds every 3–4 years from runners.",
    },
]


class Command(BaseCommand):
    help = "Seed crop profiles and the JADAM/permaculture input catalog (idempotent)."

    @transaction.atomic
    def handle(self, *args, **options):
        for data in INPUTS:
            obj, created = InputMaterial.objects.update_or_create(code=data["code"], defaults=data)
            self.stdout.write(f"{'+' if created else '='} input {obj.code}")
        for data in PROFILES:
            defaults = {**PROFILE_COMMON, **{k: v for k, v in data.items() if k != "crop_type"}}
            obj, created = CropProfile.objects.update_or_create(
                crop_type=data["crop_type"], defaults=defaults
            )
            self.stdout.write(f"{'+' if created else '='} crop profile {obj.crop_type}")
        self.stdout.write(
            self.style.SUCCESS(
                f"OK: {InputMaterial.objects.count()} inputs, "
                f"{CropProfile.objects.count()} crop profiles"
            )
        )
