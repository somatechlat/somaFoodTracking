# SPDX-License-Identifier: Apache-2.0
"""Sustainability & carbon (FR-SFT-29..32) — factor library and per-lot footprints."""
from __future__ import annotations

from django.db import models

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id


def _gen_efc_id() -> str:
    return prefixed_id("efc")


def _gen_fpt_id() -> str:
    return prefixed_id("fpt")


class EmissionFactor(models.Model):
    """Versioned CO2e factor (kg per unit) — methodology rows are data (FR-SFT-30)."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_efc_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="emission_factors")
    activity = models.CharField(max_length=120, help_text="e.g. transport.tkm, fertilizer.n_kg")
    factor_kg_co2e = models.DecimalField(max_digits=12, decimal_places=6)
    unit = models.CharField(max_length=30, help_text="e.g. t·km, kg, kWh")
    source = models.CharField(max_length=120, blank=True, help_text="Methodology/source citation")
    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["activity", "-valid_from"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "activity", "unit", "valid_from"], name="uniq_factor_version"
            )
        ]


class Footprint(models.Model):
    """Computed carbon footprint for one lot or event (FR-SFT-31)."""

    SCOPE_LOT = "lot"
    SCOPE_EVENT = "event"
    SCOPE_CHOICES = [(SCOPE_LOT, "Lot"), (SCOPE_EVENT, "Event")]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_fpt_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="footprints")
    scope = models.CharField(max_length=10, choices=SCOPE_CHOICES, default=SCOPE_LOT)
    lot = models.ForeignKey(
        "traceability.Lot",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="footprints",
    )
    event = models.ForeignKey(
        "traceability.Event",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="footprints",
    )
    total_kg_co2e = models.DecimalField(max_digits=14, decimal_places=6, default=0)
    breakdown = models.JSONField(default=dict, blank=True, help_text="Per-activity contributions")
    computed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-computed_at"]
