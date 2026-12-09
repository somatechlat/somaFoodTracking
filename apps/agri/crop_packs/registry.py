# SPDX-License-Identifier: Apache-2.0
"""Pack registries + multi-crop tenant systems (docs/31 §1.6 / §10.1 / §10.3).

Structural split of the former ``apps/agri/crop_packs.py`` (REQ-QUAL-04): the
catalogue contents below are unchanged — same pack codes, chains and
thresholds — and the pack families live in one module each.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from apps.agri.crop_packs.banana import BANANA_PACK
from apps.agri.crop_packs.base import CropPack, CropStage
from apps.agri.crop_packs.cacao import CACAO_PACK
from apps.agri.crop_packs.cannabis import CANNABIS_PACK
from apps.agri.crop_packs.coffee import COFFEE_PACK
from apps.agri.crop_packs.hemp import HEMP_CBD_PACK, HEMP_FIBER_PACK, HEMP_GRAIN_PACK

#: The FROZEN ISO process-pack catalogue (docs/29): banana, coffee, cacao —
#: exact stage keys and counts (the acceptance contract of the ISO crop-pack
#: document). The cannabis chains below are NOT part of this catalogue: they
#: are licensed overlay chains (docs/31 §10.3, AM 003-2025) kept separate.
CROP_PACKS: dict[str, CropPack] = {
    "banana": BANANA_PACK,
    "coffee": COFFEE_PACK,
    "cacao": CACAO_PACK,
}

#: Cannabis overlay chains (docs/31 §10.3): the controlled-environment `can_*`
#: chain plus the three hemp chains `hmp_*`. Resolved through
#: :data:`SEGMENT_PACK_KEYS` / :func:`get_pack` / :func:`packs_for` — gates and
#: provisioning read them as data, never as hard-coded logic.
CROP_OVERLAY_PACKS: dict[str, CropPack] = {
    "cannabis": CANNABIS_PACK,
    "hemp_fiber": HEMP_FIBER_PACK,
    "hemp_grain": HEMP_GRAIN_PACK,
    "hemp_cbd": HEMP_CBD_PACK,
}


#: Legacy spellings -> canonical crop codes. The crop's common industry name is
#: **cacao** (the tree, pods and raw beans — "cocoa" names the PROCESSED products:
#: cocoa liquor/butter/powder). The product spelling `cocoa` is tolerated only as
#: a lookup alias so legacy data never forks the pack (A2A freeze 2026-12-08).
CROP_KEY_ALIASES = {"cocoa": "cacao"}


def get_pack(crop_key: str, version: int | None = None) -> CropPack | None:
    """The pack for a crop key — exact version, else None. Legacy spellings
    (e.g. `cocoa` -> `cacao`) resolve to the same pack. Both the frozen ISO
    catalogue and the cannabis overlay chains resolve here."""
    key = CROP_KEY_ALIASES.get(crop_key, crop_key)
    pack = CROP_PACKS.get(key) or CROP_OVERLAY_PACKS.get(key)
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


# --- multi-crop tenant registry (docs/31 §1.6 + §10.1) ----------------------
#
# A tenant selects MULTIPLE crop systems; each selected system provisions its
# process pack(s). Cannabis is ONE crop system with segments that pick the
# active chains (docs/31 §10.3). The registry is data: gates and provisioning
# read it — nothing about crops is hard-coded in decision logic.


@dataclass(frozen=True)
class CropSystem:
    """One selectable crop system of the tenant wizard (multi-crop)."""

    key: str
    name: str
    pack_keys: tuple[str, ...]
    is_cannabis: bool = False
    segments: tuple[str, ...] = ()
    sri_anchor: str = ""  # SRI CIIU anchor where verified (docs/31 §10.1)


#: Cannabis segments (docs/31 §10.3): hemp = fiber/grain/CBD chains; medicinal
#: and adult-use = controlled-environment `can_*` chain.
CANNABIS_SEGMENTS = ("hemp", "medicinal", "adult_use")

#: Segment -> provisioned pack keys (chains activated per segment).
SEGMENT_PACK_KEYS: dict[str, tuple[str, ...]] = {
    "hemp": ("hemp_fiber", "hemp_grain", "hemp_cbd"),
    "medicinal": ("cannabis",),
    "adult_use": ("cannabis",),
}

CROP_SYSTEMS: dict[str, CropSystem] = {
    "banana": CropSystem(
        key="banana",
        name="Banana / plantain",
        pack_keys=("banana",),
        sri_anchor="A0122.01 (bananos / platanos)",
    ),
    "coffee": CropSystem(
        key="coffee",
        name="Coffee",
        pack_keys=("coffee",),
        sri_anchor="A0127.01 (cafe)",
    ),
    "cacao": CropSystem(
        key="cacao",
        name="Cacao",
        pack_keys=("cacao",),
        sri_anchor="",  # cacao anchor not verified yet (docs/31 §1.1, OI-3)
    ),
    "generic": CropSystem(
        key="generic",
        name="Generic crop (operator-defined stages)",
        pack_keys=(),  # built per crop season via generic_pack()
    ),
    "cannabis": CropSystem(
        key="cannabis",
        name="Cannabis / hemp (licensed, AM 003-2025)",
        pack_keys=("cannabis",),
        is_cannabis=True,
        segments=CANNABIS_SEGMENTS,
    ),
}


def crop_system(crop_key: str) -> CropSystem | None:
    """Registry lookup — exact system key, else None."""
    return CROP_SYSTEMS.get(crop_key)


def packs_for(crop_key: str, segment: str = "") -> tuple[CropPack, ...]:
    """Process packs provisioned for one selected crop system.

    Cannabis resolves its packs through the SEGMENT pack map (multi-crop is
    data-driven end to end); non-cannabis systems map straight to their packs;
    `generic` provisions none until the operator declares stages."""
    system = CROP_SYSTEMS.get(crop_key)
    if system is None:
        return ()
    if system.is_cannabis:
        pack_keys = SEGMENT_PACK_KEYS.get(segment, ())
    else:
        pack_keys = system.pack_keys
    return tuple(pack for key in pack_keys if (pack := get_pack(key)) is not None)


def crop_scope(crop_key: str) -> str:
    """Capability scope of a crop key: ``cannabis`` or ``food``.

    Resolves both system keys (`cannabis`) and pack keys (`hemp_cbd`) through
    the registry — license gating is strictly a cannabis-vertical feature
    (docs/31 §10.1)."""
    system = CROP_SYSTEMS.get(crop_key)
    if system is not None:
        return "cannabis" if system.is_cannabis else "food"
    cannabis_pack_keys = {key for keys in SEGMENT_PACK_KEYS.values() for key in keys}
    return "cannabis" if crop_key in cannabis_pack_keys else "food"
