# SPDX-License-Identifier: Apache-2.0
"""Module catalog — the single source of truth for platform modules (SFT-37 §4.1).

A **module** is a named product on the SomaNetworkCore kernel (SomaFoodTracking,
SomaLogistics, SomaPOS, SomaMarket — DEC-L30). The catalog below is CODE: the
only legal module keys, the features that live *inside* each module, and the
module's configuration surface. Operators never edit the catalog (ISO 9001
§7.5 change control — code review is the change channel).

Contract (DEC-L30, SFT-37 §4):

* A tenant uses a module via a ``TenantModule`` subscription row — no row (or
  ``suspended``) means the module is **hidden, never shown-disabled**.
* Legacy flat feature toggles (docs/32 §1.3) map onto the model: ``logistics``,
  ``pos``, ``market`` are modules; ``labs`` and ``cannabis`` are features INSIDE
  ``food_tracking``. Assignment/provisioning writes the module row and its
  legacy toggle rows together so the stores cannot drift.
* Fail-closed everywhere: an unknown module key is never assignable.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ModuleFeature:
    """A toggle that lives INSIDE a module (never a module of its own)."""

    key: str
    name: str


@dataclass(frozen=True)
class ModuleManifest:
    """One module's catalog entry (SFT-37 §4.1)."""

    key: str
    product: str
    name: str
    features: tuple[ModuleFeature, ...] = field(default_factory=tuple)
    config_surface: str = ""


FOOD_TRACKING = ModuleManifest(
    key="food_tracking",
    product="SomaFoodTracking",
    name="Food tracking (farm to fork)",
    features=(
        ModuleFeature(key="labs", name="Labs (LIMS: sampling, COA, release gates)"),
        ModuleFeature(
            key="cannabis",
            name="Cannabis overlay (license gates, THC, seed-to-sale)",
        ),
    ),
    config_surface=(
        "crops & crop packs · cannabis segments · AM 003-2025 licenses · per-segment THC"
    ),
)

LOGISTICS = ModuleManifest(
    key="logistics",
    product="SomaLogistics",
    name="Logistics (dispatch, cold chain, guía 06)",
    config_surface="fleet · cold chain · guía 06 · routes (console ships per SFT-31 §8.1)",
)

POS = ModuleManifest(
    key="pos",
    product="SomaPOS",
    name="POS (farm-gate point of sale)",
    config_surface="lanes · farm-gate catalogue (console ships per SFT-31 §8.1)",
)

MARKET = ModuleManifest(
    key="market",
    product="SomaMarket",
    name="Market (buyer-facing listings)",
    config_surface="listing & payout settings (console ships per SFT-31 §8.1)",
)

#: The catalog — stable wizard/display order. Keyed by ``ModuleManifest.key``.
MODULE_MANIFESTS: dict[str, ModuleManifest] = {
    m.key: m for m in (FOOD_TRACKING, LOGISTICS, POS, MARKET)
}

#: Legacy docs/32 §1.3 toggle keys that ARE modules (DEC-L30 mapping).
LEGACY_MODULE_FEATURES: frozenset[str] = frozenset({"logistics", "pos", "market"})


def manifests() -> tuple[ModuleManifest, ...]:
    """All catalog modules in stable order."""
    return tuple(MODULE_MANIFESTS[k] for k in sorted(MODULE_MANIFESTS))


def manifest(key: str) -> ModuleManifest | None:
    """The manifest for ``key``, or ``None`` for unknown keys (fail-closed)."""
    return MODULE_MANIFESTS.get(key)


def is_module_key(key: str) -> bool:
    """True only for catalog module keys."""
    return key in MODULE_MANIFESTS
