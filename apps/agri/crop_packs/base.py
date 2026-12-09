# SPDX-License-Identifier: Apache-2.0
"""Core row types of the crop process-pack catalogue (REQ-QUAL-04 split).

Structural split of the former single ``apps/agri/crop_packs.py`` module: the
types below are unchanged and the pack data lives in one module per pack
family (``banana`` / ``coffee`` / ``cacao`` / ``hemp`` / ``cannabis``).
"""
from __future__ import annotations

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
    #: Capability operation this stage falls under (docs/31 §10.2 gate table).
    #: Empty = ungated. Never hard-code gates on stage keys — this column IS
    #: the data the capability gate reads (cannabis vertical only).
    operation: str = ""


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
