# SPDX-License-Identifier: Apache-2.0
"""Controlled-environment cannabis chain (``can_*``, medicinal / adult-use).

Structural split of the former ``apps/agri/crop_packs.py`` (REQ-QUAL-04): the
stage rows below are moved verbatim — the ``can_*`` stage keys are FROZEN as
researched and must never be renamed (gate columns follow docs/31 §10.2).
"""
from __future__ import annotations

from apps.agri.crop_packs.base import CropPack, CropStage

#: Controlled-environment cannabis (`can_*`, 15 frozen keys) — medicinal /
#: adult-use segments, GACP-governed (research 2026-12-08 §2).
CANNABIS_PACK = CropPack(
    crop_key="cannabis",
    crop_name="Cannabis - controlled environment (medicinal / adult-use)",
    version=1,
    stages=(
        CropStage(
            key="can_mother_stock_management",
            order=1,
            name="Mother-stock management",
            description=(
                "Mother plants held under vegetative light for clone supply; cultivar/strain "
                "identity and source documented (GACP propagation-material records); health "
                "screening; mother designation and retirement recorded"
            ),
            timing="Continuous",
            control_summary="Mother age/health status; cultivar identity; pest-free status",
            roles=("Cultivation lead",),
            cte_code="P",
            cte_note="mother register entries (plant ID, cultivar, source, dates)",
            operation="propagation_genetics",
        ),
        CropStage(
            key="can_propagation_cloning",
            order=2,
            name="Propagation (cloning/seed)",
            description=(
                "Rooted stem cuttings under low light approx. 2 weeks (most common commercial "
                "method); propagation env approx. 25 C with RH step-down 85->75->65%; seed "
                "propagation alternative (certified seed lots); each plant/batch receives a "
                "unique tag/ID for seed-to-sale identity"
            ),
            timing="2-3 weeks",
            control_summary="Temperature approx. 25 C; RH step-down; light level; rooting %; tag issuance",
            roles=("Propagation technician",),
            cte_code="P",
            cte_note="propagation batch: source mother, cutting count, rooting %, tag range",
            operation="propagation_genetics",
        ),
        CropStage(
            key="can_vegetative_growth",
            order=3,
            name="Vegetative growth",
            description=(
                "Long days maintain vegetative growth (>=14-16 h light; indoor standard "
                "18 h light/6 h dark); transplant approx. 14 DAP; approx. 25 C day, RH "
                "approx. 65%, CO2 approx. 500 ppm, PPFD ramped 100->300->500 umol*m-2*s-1; "
                "fertigation EC/pH recorded; IPM per GACP input records"
            ),
            timing="3-8 weeks (strain/strategy dependent)",
            control_summary="Photoperiod 18/6; T/RH/CO2/PPFD/DLI; fertigation EC + pH; IPM inputs",
            roles=("Cultivation technician",),
            cte_code="P",
            cte_note="agronomic activity (+ input_application for nutrition/IPM)",
            operation="planting_sowing",
        ),
        CropStage(
            key="can_flowering",
            order=4,
            name="Flowering",
            description=(
                "Short days induce flowering: 12 h light/12 h dark is the commercial "
                "standard; uninterrupted dark period 9-12 h is genetic-dependent; light "
                "leaks during dark period cause hermaphrodites; early flower 21-26 C / "
                "~50% RH; late flower RH 35-45% (Botrytis risk in dense colas); buds "
                "harvestable 5-10 weeks after first flowers"
            ),
            timing="6-12 weeks (strain)",
            control_summary=(
                "Photoperiod 12/12 + dark-period integrity; T 21-26 C; RH 50%->35-45%; "
                "airflow; hermaphrodite checks"
            ),
            roles=("Cultivation technician", "IPM"),
            cte_code="P",
            cte_note="flowering room records (photoperiod schedule, env logs, observations)",
            operation="planting_sowing",
        ),
        CropStage(
            key="can_preharvest_flush",
            order=5,
            name="Pre-harvest flush",
            description=(
                "Irrigation with plain water before harvest (common practice to stop "
                "nutrition); controlled study shows no significant effect on final "
                "cannabinoid levels - recorded for input-stop traceability, not as a "
                "quality claim"
            ),
            timing="Final days to 2 weeks",
            control_summary="Flush duration; last nutrient date; input stop recorded",
            roles=("Cultivation technician",),
            cte_code="P",
            cte_note="irrigation records (input stop date)",
            operation="planting_sowing",
        ),
        CropStage(
            key="can_harvest",
            order=6,
            name="Harvest",
            description=(
                "Harvest at maturity: stigma white-to-amber transition; trichome-head "
                "maturity (clear->cloudy->amber; brown heads = over-mature); cannabinoid "
                "concentration peaks then declines before mass plateaus - timing depends "
                "on end product (dried flower vs extract); whole-plant cut or wet-buck"
            ),
            timing="8-10 weeks flower (strain)",
            control_summary=(
                "Maturity assessment (stigma/trichome); harvest wet weight; plant-tag -> "
                "harvest-batch reconciliation; time to drying"
            ),
            roles=("Harvest crew", "QA"),
            cte_code="H",
            cte_note="harvest batch: wet qty, date, room/section, recipient (drying)",
            operation="",
        ),
        CropStage(
            key="can_drying",
            order=7,
            name="Drying",
            description=(
                "Dark, ventilated drying: 16-23 C / 50-60% RH; research range 15-20 C / "
                "50-60% RH, commonly 18-21 C / 50-55% RH; industrial tray/hang 15-25 C, "
                "40-60% RH, <=12% moisture at ~6 days; ~10-14 days wet-trim; VPD 7-9 mbar "
                "water-loss guidance"
            ),
            timing="7-14 days",
            control_summary=(
                "T 15-21 C; RH 50-60%; darkness; VPD; end moisture 10-13%; start/end weights"
            ),
            roles=("Drying supervisor",),
            cte_code="Q",
            cte_note="drying record: T/RH/VPD, duration, weights, moisture",
            operation="processing_derivatives",
        ),
        CropStage(
            key="can_curing",
            order=8,
            name="Curing",
            description=(
                "Dried flower in sealed containers; hold 0.55-0.65 aw (ASTM D8197-22); "
                "enter cure at approx. 0.58-0.62 aw; reference conditions approx. 18 C/60% "
                "RH for ~2 weeks; duration 2 weeks-1 month; ventilate per readings - no "
                "universal burping schedule exists; measure aw properly (equilibrium)"
            ),
            timing=">=2 weeks",
            control_summary=(
                "aw 0.55-0.65; container RH 55-65%; temperature stable/cool; burping log"
            ),
            roles=("Processing operator",),
            cte_code="Q",
            cte_note="curing record: containers, aw readings, duration",
            operation="processing_derivatives",
        ),
        CropStage(
            key="can_trimming",
            order=9,
            name="Trimming",
            description=(
                "Wet trim (before drying) or dry trim (after curing); machine or hand; "
                "outputs = trimmed flower + trim/fan-leaf residual (extraction feedstock or "
                "waste); weight reconciliation in vs out vs residual"
            ),
            timing="1-3 days per batch",
            control_summary="Trim method; weights in/out/residual; labor record; residual disposition",
            roles=("Trim crew",),
            cte_code="T",
            cte_note="processing: input lot -> trimmed flower lot + trim lot (qty conservation)",
            operation="processing_derivatives",
        ),
        CropStage(
            key="can_batch_testing",
            order=10,
            name="Batch testing (COA)",
            description=(
                "Representative sample pulled with chain-of-custody; ISO/IEC 17025 lab; COA "
                "panels - potency (THC/THCA/CBD/CBDA/CBG/CBN...), pesticides, heavy metals, "
                "mycotoxins, residual solvents, microbials, water activity/moisture, foreign "
                "matter; pre-harvest and release testing rules vary by program"
            ),
            timing="Per batch, pre-release",
            control_summary=(
                "Sampling plan; chain-of-custody integrity; panel scope; LOQ/LOD; pass/fail "
                "vs jurisdiction limits"
            ),
            roles=("QA", "sampler", "lab"),
            cte_code="Q",
            cte_note="quality_inspection + lab result refs (CAN-F5 analyte records)",
            operation="",
        ),
        CropStage(
            key="can_packaging_labeling",
            order=11,
            name="Packaging & labeling",
            description=(
                "Package into retail/wholesale units; labels carry lot/batch, net weight, "
                "test results summary, warnings and jurisdiction-mandated statements; "
                "package-level tags/IDs; weight checks per run"
            ),
            timing="Per batch",
            control_summary="Label content vs jurisdiction list; net-weight tolerances; package tag ranges",
            roles=("Packaging operator",),
            cte_code="IP",
            cte_note="packaging: product lot number, packaging type, quantity packed",
            operation="",
        ),
        CropStage(
            key="can_quarantine_release",
            order=12,
            name="Quarantine & release",
            description=(
                "Material is quarantined from harvest/packaging until COA pass; release -> "
                "saleable; fail -> retest (rules-limited) or destruction; finished flower "
                "failing aw (>0.65) requires further drying"
            ),
            timing="Per batch",
            control_summary="Quarantine start; COA linkage; decision (release/reject); aw compliance",
            roles=("QA", "compliance officer"),
            cte_code="Q",
            cte_note="quality_inspection + status transition record",
            operation="",
        ),
        CropStage(
            key="can_transfer_sale",
            order=13,
            name="Transfer / sale",
            description=(
                "License-to-license transfer with manifest (draft->committed->in transit->"
                "accepted); receiver acceptance; retail sale to consumer where legal, with "
                "patient/customer limits where the program defines them. AM 003-2025 has NO "
                "transport license - transport regime references stay pending legal "
                "confirmation (docs/31 §10.2 gap note)"
            ),
            timing="Per transfer",
            control_summary="Manifest completeness; vehicle/driver ref; quantity vs manifest; receiver acceptance",
            roles=("Logistics", "compliance"),
            cte_code="S",
            cte_note="shipment_dispatch (+ product_receiving at acceptance; retail_sale at consumer sale)",
            operation="commercialization",
        ),
        CropStage(
            key="can_destruction_waste",
            order=14,
            name="Destruction / waste",
            description=(
                "Destruction of waste, non-compliant or excess material (e.g. above-threshold "
                "hemp disposed per authority instructions); method, weight, reason, "
                "witnessed two-step confirmation"
            ),
            timing="As needed",
            control_summary="Waste type; reason code; method; weight; witness identity",
            roles=("Compliance officer", "witness"),
            cte_code="DEST",
            cte_note=(
                "CAN-F3 GAP: the platform CTE catalog has no `destruction` type yet - "
                "falls back to `reconciliation` events + witness evidence until it is added"
            ),
            operation="",
        ),
        CropStage(
            key="can_inventory_reconciliation",
            order=15,
            name="Inventory reconciliation",
            description=(
                "Periodic count vs ledger; variance investigation and adjustment with reason "
                "codes; supports regulatory audit reports"
            ),
            timing="Per cycle (weekly/monthly per program)",
            control_summary="Count method; variance tolerance; reason codes; reviewer",
            roles=("Warehouse", "compliance"),
            cte_code="REC",
            cte_note="reconciliation record",
            operation="",
        ),
    ),
)
