# SPDX-License-Identifier: Apache-2.0
"""AM 003-2025 license catalog + capability gate matrix (docs/31 §10.2) — FROZEN DATA.

Ecuador, AM 003-2025, exactly **seven** license types (verified names). The
catalog is the single source the seed migration and the capability gate read —
it may not be extended by code, only corrected against the regulation.

**There is NO transport license under AM 003-2025.** Transport of cannabis/hemp
material falls under other regulation (⏳ legal verification). Any earlier
generic list mentioning transport is SUPERSEDED by this seven-type catalog —
never invent a transport license.

Gate matrix (docs/31 §10.2 "Unlocks / Blocked without it" columns), as
operations → acceptable license types (ANY-OF):

| operation                    | required (any-of)   | source |
|------------------------------|---------------------|--------|
| planting_sowing              | Lic. 2, Lic. 3, Lic. 4 | planting/cultivation/sowing events |
| propagation_genetics         | Lic. 2, Lic. 6      | nursery/propagation + breeding/germplasm |
| processing_derivatives       | Lic. 5              | processing/derivative-production events |
| commercialization            | Lic. 7              | commercialization of derivatives/biomass/flower |
| export                       | Lic. 7              | export-sale events |
| acquisition_resale           | Lic. 7              | acquisition-for-resale events |
| propagation_material_trade   | Lic. 1              | import/commercialization of propagation material |

Non-cannabis crops have NO requirements at all (docs/31 §10.1): license gating
is strictly a cannabis-vertical feature.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class LicenseTypeDef:
    """One AM 003-2025 license type (verified name + conditions)."""

    code: str  # stable machine code: lic_1 … lic_7
    number: int  # "Lic. N" as printed in the regulation
    name: str  # verified name (docs/31 §10.2 table)
    unlocks: str
    blocked_without: str
    conditions: str = ""  # min-area / form conditions, recorded as attributes


#: The EXACT seven types — nothing else may be provisioned or invented.
LICENSE_TYPES: tuple[LicenseTypeDef, ...] = (
    LicenseTypeDef(
        code="lic_1",
        number=1,
        name="Import and commercialization of propagation material",
        unlocks=(
            "Import/commercialization events for seeds/propagation material; "
            "supplier intake of propagation material"
        ),
        blocked_without="Propagation-material import & sale events blocked",
    ),
    LicenseTypeDef(
        code="lic_2",
        number=2,
        name="Sowing and production of propagation material",
        unlocks=(
            "Nursery/propagation cycles (hmp_*/can_* propagation stages); seed-production lots"
        ),
        blocked_without="Sowing-for-seed and propagation-production events blocked",
        conditions="min. 5,000 m2",
    ),
    LicenseTypeDef(
        code="lic_3",
        number=3,
        name="Cultivation of non-psychoactive cannabis/hemp",
        unlocks="Cultivation stages on registered area (non-psychoactive segment)",
        blocked_without="Planting/cultivation events blocked",
        conditions="greenhouse >= 1,000 m2 / open sky >= 1 ha",
    ),
    LicenseTypeDef(
        code="lic_4",
        number=4,
        name="Industrial hemp cultivation",
        unlocks="Cultivation stages for industrial hemp (fiber/grain/CBD profiles, hmp_* packs)",
        blocked_without="Industrial-hemp cultivation events blocked",
        conditions="min. 5 ha",
    ),
    LicenseTypeDef(
        code="lic_5",
        number=5,
        name="Processing / derivatives",
        unlocks=(
            "Processing/derivative stages (extraction, drying, transformation — can_* post-harvest)"
        ),
        blocked_without="Processing & derivative-production events blocked",
        conditions="form FOR06",
    ),
    LicenseTypeDef(
        code="lic_6",
        number=6,
        name="Breeding, germplasm banks, research",
        unlocks="Breeding/germplasm/research records (cultivar registry, SomaVDB seam)",
        blocked_without="Breeding, germplasm-bank and research events blocked",
    ),
    LicenseTypeDef(
        code="lic_7",
        number=7,
        name="Acquisition of derivatives/biomass/flower for commercialization or export",
        unlocks=(
            "Acquisition-for-resale events; commercialization & export sales of "
            "derivatives/biomass/flower"
        ),
        blocked_without="Acquisition-for-resale and export-sale events blocked",
    ),
)

LICENSE_TYPE_BY_CODE: dict[str, LicenseTypeDef] = {t.code: t for t in LICENSE_TYPES}


def license_label(code: str) -> str:
    """Human label "Lic. N" for a license code ('' when unknown)."""
    spec = LICENSE_TYPE_BY_CODE.get(code)
    return f"Lic. {spec.number}" if spec is not None else ""


#: Operation -> acceptable license codes (ANY-OF). Frozen (docs/31 §10.2).
GATE_MATRIX: dict[str, tuple[str, ...]] = {
    "planting_sowing": ("lic_2", "lic_3", "lic_4"),
    "propagation_genetics": ("lic_2", "lic_6"),
    "processing_derivatives": ("lic_5",),
    "commercialization": ("lic_7",),
    "export": ("lic_7",),
    "acquisition_resale": ("lic_7",),
    "propagation_material_trade": ("lic_1",),
}


@dataclass(frozen=True)
class Requirement:
    """One gate row: this operation needs ANY-OF these license types."""

    operation: str
    required: tuple[str, ...] = field(default_factory=tuple)

    @property
    def labels(self) -> tuple[str, ...]:
        return tuple(license_label(code) for code in self.required)
