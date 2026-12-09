# SPDX-License-Identifier: Apache-2.0
"""Feature toggles (docs/32 §1.3) + screen-exposure matrix (docs/32 §4).

Five features can be toggled per tenant: `pos` · `logistics` · `labs` ·
`cannabis` · `market`. Each lights up specific screens/sections — the exposure
map below is the docs/32 §4 matrix transcribed as DATA (screen × feature), so
the engine and the spec cannot drift apart.

Toggle semantics (normative, docs/32 §1.3):
1. Evaluated at the COMMAND layer for writes and at the UI layer for display
   (hidden, never shown-disabled).
2. Turning a feature OFF never deletes data or history; it hides entry points
   and blocks new writes. Turning it ON is immediate and audited.
3. `cannabis` implies license gating (the capability gate, docs/31 §10).
4. Toggles are audited settings changes, never re-provisioning.

Fail-closed: a missing toggle row means OFF.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from apps.core.models import AuditLog, Tenant, TenantFeature

#: The five feature keys (docs/32 §1.3) — the only legal toggle values.
FEATURE_KEYS: tuple[str, ...] = ("pos", "logistics", "labs", "cannabis", "market")

FEATURE_MEANING: dict[str, str] = {
    "pos": "POS feature — farm-gate POS module (product SomaPos)",
    "logistics": "Logistics feature — dispatch, guia 06 hand-off, POD, delivery routes",
    "labs": "Labs feature — LIMS: sampling, chain-of-custody, analyte rows, COA, release gates",
    "cannabis": "Cannabis vertical overlay — license gates (AM 003-2025 Lic. 1-7), THC, seed-to-sale",
    "market": "Market listing — list produce on Soma Market",
}


class FeatureDisabled(PermissionError):
    """The command requires a feature that is off for this tenant."""


def _validate(feature: str) -> str:
    if feature not in FEATURE_KEYS:
        raise ValueError(f"unknown feature {feature!r} — legal keys: {FEATURE_KEYS}")
    return feature


def set_feature(tenant: Tenant, feature: str, enabled: bool, *, actor: str = "") -> TenantFeature:
    """Set one toggle for one tenant — an audited settings change, never
    re-provisioning (docs/32 §1.3)."""
    _validate(feature)
    row, _created = TenantFeature.objects.update_or_create(
        tenant=tenant, feature=feature, defaults={"enabled": bool(enabled), "updated_by": actor}
    )
    AuditLog.objects.create(
        tenant=tenant,
        actor=actor,
        action="feature.set",
        target=f"feature:{feature}",
        payload={"feature": feature, "enabled": bool(enabled)},
    )
    return row


def feature_enabled(tenant: Tenant, feature: str) -> bool:
    """Current toggle value — fail-closed: a missing row means OFF."""
    _validate(feature)
    return TenantFeature.objects.filter(tenant=tenant, feature=feature, enabled=True).exists()


def require_feature(tenant: Tenant, feature: str, *, actor: str = "") -> None:
    """Command-layer gate for writes (AC-23): raises FeatureDisabled and writes
    an audited refusal when the feature is off."""
    _validate(feature)
    if feature_enabled(tenant, feature):
        return
    AuditLog.objects.create(
        tenant=tenant,
        actor=actor,
        action="feature.refused",
        target=f"feature:{feature}",
        payload={"feature": feature, "reason": "feature is off for this tenant"},
    )
    raise FeatureDisabled(
        f"feature '{feature}' is off for this tenant ({FEATURE_MEANING[feature]}). "
        "Enable it in Settings to perform this action."
    )


# --- screen exposure matrix (docs/32 §4, transcribed as data) ----------------
#
# For every screen: is the base screen visible with NO feature, and which
# sections/visibility each feature adds. `(off ⇒ hidden)` rows carry
# `visible_with` — the feature that lights the screen itself up.


@dataclass(frozen=True)
class ScreenSpec:
    screen_id: str
    title: str
    base_visible: bool = True
    #: feature -> sections it adds (docs/32 §4 "§ …" cells)
    sections_by_feature: dict[str, tuple[str, ...]] = field(default_factory=dict)
    #: feature whose ON state makes the whole screen visible (off ⇒ hidden)
    visible_with: str = ""


SCREENS: tuple[ScreenSpec, ...] = (
    ScreenSpec("SCR-SFT-01", "Login"),
    ScreenSpec(
        "SCR-SFT-02",
        "Farms registry",
        sections_by_feature={
            "pos": ("integration card gains POS channel state",),
            "logistics": ("dispatch address fields",),
            "cannabis": ("license badge on farm card",),
            "market": ("market seller badge",),
        },
    ),
    ScreenSpec(
        "SCR-SFT-03",
        "Farm dashboard",
        sections_by_feature={
            "pos": ("today at the till tile",),
            "logistics": ("dispatches today",),
            "labs": ("pending lab results",),
            "cannabis": ("compliance alerts",),
            "market": ("market orders tile",),
        },
    ),
    ScreenSpec(
        "SCR-SFT-04",
        "Farm detail",
        sections_by_feature={
            "pos": ("sellable-lots count",),
            "logistics": ("outbound loads",),
            "labs": ("COA coverage",),
            "cannabis": ("license status",),
            "market": ("listings",),
        },
    ),
    ScreenSpec(
        "SCR-SFT-05",
        "Land & map",
        sections_by_feature={
            "logistics": ("delivery-zone overlay",),
            "cannabis": ("plot area vs license minimum (Lic. 2/3/4)",),
            "market": ("proximity data for ranking (read)",),
        },
    ),
    ScreenSpec(
        "SCR-SFT-06",
        "People",
        sections_by_feature={
            "pos": ("cashier/supervisor role presets",),
            "logistics": ("driver roles",),
            "labs": ("lab roles",),
            "cannabis": ("compliance officer role",),
            "market": ("market roles (sell/buy/logistics)",),
        },
    ),
    ScreenSpec(
        "SCR-SFT-07",
        "Resources",
        sections_by_feature={
            "pos": ("till/terminal resources",),
            "logistics": ("vehicles/routes",),
            "labs": ("lab equipment",),
        },
    ),
    ScreenSpec(
        "SCR-SFT-08",
        "Sensors",
        sections_by_feature={
            "logistics": ("cold-chain metrics (Voyant)",),
            "labs": ("lab-env monitoring",),
            "cannabis": ("grow-room metrics",),
            "market": ("cold-chain on dispatch",),
        },
    ),
    ScreenSpec(
        "SCR-SFT-09",
        "Inputs",
        sections_by_feature={
            "pos": ("internal channel products",),
            "labs": ("input compliance records",),
            "cannabis": ("restricted-input flags",),
            "market": ("supplier listings",),
        },
    ),
    ScreenSpec(
        "SCR-SFT-10",
        "Crops list",
        sections_by_feature={
            "pos": ("lot availability chip",),
            "logistics": ("dispatch-ready chip",),
            "labs": ("lab-state chip",),
            "cannabis": ("license-gated crop types",),
            "market": ("listed chip",),
        },
    ),
    ScreenSpec(
        "SCR-SFT-11",
        "Crop form",
        sections_by_feature={"cannabis": ("license selector + gates",)},
    ),
    ScreenSpec(
        "SCR-SFT-12",
        "Crop detail",
        sections_by_feature={
            "pos": ("harvest -> sellable lot",),
            "logistics": ("dispatch records",),
            "labs": ("quality/labs panel",),
            "cannabis": ("cannabis overlay card",),
            "market": ("list on market",),
        },
    ),
    ScreenSpec(
        "SCR-SFT-13",
        "Compliance viewer",
        sections_by_feature={
            "pos": ("comprobante on sale events",),
            "logistics": ("guia 06 on dispatch events",),
            "labs": ("COA evidence links",),
            "cannabis": ("license refs per event",),
            "market": ("cross-tenant chain join",),
        },
    ),
    ScreenSpec(
        "SCR-SFT-14",
        "Recall & blast radius",
        sections_by_feature={
            "pos": ("downstream POS sales",),
            "logistics": ("in-transit lots",),
            "labs": ("COA evidence pull",),
            "cannabis": ("destruction records",),
            "market": ("cross-tenant blast radius",),
        },
    ),
    ScreenSpec(
        "SCR-SFT-15",
        "Cannabis screens (licenses, THC certificates, destruction)",
        base_visible=False,
        visible_with="cannabis",
    ),
    ScreenSpec(
        "SCR-SFT-16",
        "Settings",
        sections_by_feature={
            "pos": ("POS settings",),
            "logistics": ("logistics settings",),
            "labs": ("labs settings",),
            "cannabis": ("cannabis thresholds",),
            "market": ("market settings",),
        },
    ),
    ScreenSpec(
        "SOMAPOS",
        "SomaPos screens (docs/33)",
        base_visible=False,
        visible_with="pos",
        sections_by_feature={
            "cannabis": ("purchase limits",),
            "market": ("market orders as sales source",),
        },
    ),
)


@dataclass(frozen=True)
class ScreenExposure:
    """What one screen shows for one tenant's current toggles (§4 evaluation)."""

    screen_id: str
    title: str
    visible: bool
    sections: tuple[str, ...] = ()


def exposed_screens(tenant: Tenant) -> dict[str, ScreenExposure]:
    """Evaluate the §4 matrix against the tenant's toggles.

    `visible` honors the (off ⇒ hidden) rows; `sections` lists ONLY the
    feature-gated sections currently lit (the base screen sections are always
    there when the screen is visible)."""
    active = set(
        TenantFeature.objects.filter(tenant=tenant, enabled=True).values_list("feature", flat=True)
    )
    exposure: dict[str, ScreenExposure] = {}
    for spec in SCREENS:
        visible = spec.base_visible
        if spec.visible_with:
            visible = spec.visible_with in active
        sections = tuple(
            label
            for feature in FEATURE_KEYS
            for label in spec.sections_by_feature.get(feature, ())
            if feature in active
        )
        exposure[spec.screen_id] = ScreenExposure(
            screen_id=spec.screen_id, title=spec.title, visible=visible, sections=sections
        )
    return exposure
