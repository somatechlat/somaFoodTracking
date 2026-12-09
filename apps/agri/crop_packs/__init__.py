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

Package layout (REQ-QUAL-04 — structural split of the former single module;
the catalogue data itself is unchanged): ``base`` holds the row types and one
module per pack family (``banana`` / ``coffee`` / ``cacao`` / ``hemp`` /
``cannabis``) holds its frozen stage rows, while ``registry`` assembles the
catalogues and the multi-crop tenant systems.  Every public name is
re-exported here so ``from apps.agri.crop_packs import X`` keeps working.
"""
from apps.agri.crop_packs.banana import BANANA_PACK
from apps.agri.crop_packs.base import CropPack, CropStage
from apps.agri.crop_packs.cacao import CACAO_PACK
from apps.agri.crop_packs.cannabis import CANNABIS_PACK
from apps.agri.crop_packs.coffee import COFFEE_PACK
from apps.agri.crop_packs.hemp import HEMP_CBD_PACK, HEMP_FIBER_PACK, HEMP_GRAIN_PACK
from apps.agri.crop_packs.registry import (
    CANNABIS_SEGMENTS,
    CROP_KEY_ALIASES,
    CROP_OVERLAY_PACKS,
    CROP_PACKS,
    CROP_SYSTEMS,
    SEGMENT_PACK_KEYS,
    CropSystem,
    crop_scope,
    crop_system,
    generic_pack,
    get_pack,
    packs_for,
)

__all__ = [
    "BANANA_PACK",
    "CACAO_PACK",
    "CANNABIS_PACK",
    "CANNABIS_SEGMENTS",
    "COFFEE_PACK",
    "CROP_KEY_ALIASES",
    "CROP_OVERLAY_PACKS",
    "CROP_PACKS",
    "CROP_SYSTEMS",
    "HEMP_CBD_PACK",
    "HEMP_FIBER_PACK",
    "HEMP_GRAIN_PACK",
    "SEGMENT_PACK_KEYS",
    "CropPack",
    "CropStage",
    "CropSystem",
    "crop_scope",
    "crop_system",
    "generic_pack",
    "get_pack",
    "packs_for",
]
