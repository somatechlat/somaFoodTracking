# SPDX-License-Identifier: Apache-2.0
"""Typed farm areas — the AreaType catalog (FR-SFT-112).

A farm is not just crop land: every drawn area has exactly one AREA TYPE, and
the map colours every shape from this single catalog (FR-SFT-113). The ten
types below are the confirmed catalog (docs/plans/2026-12-07-farm-areas-map-
crud-multi-tenant-plan.md §0): code, human label, map colour and legend icon.

Single source of truth: the model choices, the map payload, the legend and the
forms all read from ``AREA_TYPES`` — never a second hardcoded list.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AreaTypeInfo:
    """One area type: identity, presentation (map colour + legend icon)."""

    code: str
    label: str
    color: str  # hex map colour (stroke + fill tint), distinct per type
    icon: str  # legend icon


AREA_TYPES: tuple[AreaTypeInfo, ...] = (
    AreaTypeInfo("crop", "Crop area", "#2E7D32", "🌾"),
    AreaTypeInfo("greenhouse", "Greenhouse", "#00897B", "🌿"),
    AreaTypeInfo("barn", "Barn / livestock structure", "#FF8F00", "🐄"),
    AreaTypeInfo("livestock_pasture", "Livestock pasture", "#9E9D24", "🐑"),
    AreaTypeInfo("input_production", "Input production (JADAM/compost)", "#7B1FA2", "🧪"),
    AreaTypeInfo("processing_plant", "Processing plant", "#5E35B1", "🏭"),
    AreaTypeInfo("post_harvest", "Post-harvest (wash/dry/pack)", "#FF4D00", "📦"),
    AreaTypeInfo("storage", "Storage / cold storage", "#1565C0", "🏬"),
    AreaTypeInfo("water", "Water infrastructure", "#00ACC1", "💧"),
    AreaTypeInfo("infrastructure", "Infrastructure / other", "#607D8B", "🏗"),
)

AREA_TYPE_CHOICES: tuple[tuple[str, str], ...] = tuple((t.code, t.label) for t in AREA_TYPES)

_BY_CODE: dict[str, AreaTypeInfo] = {t.code: t for t in AREA_TYPES}


def area_type_info(code: str) -> AreaTypeInfo:
    """Look up one area type. Raises ``KeyError`` for unknown codes — callers
    that render maps should always pass a stored ``Facility.area_type``."""
    return _BY_CODE[code]


def area_type_color(code: str) -> str:
    return _BY_CODE[code].color
