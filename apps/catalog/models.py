# SPDX-License-Identifier: Apache-2.0
"""SomaVDB (varieties) and SomaPDB (product interchange profiles) — FR-SFT-46/47.

Reference data is tenant-scoped. Cannabis strain attributes (lineage, chemotype)
live as data rows here for cannabis-overlay tenants only (SFT-06 §6).
"""
from __future__ import annotations

from django.db import models

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id


def _gen_prod_id() -> str:
    return prefixed_id("prod")


def _gen_var_id() -> str:
    return prefixed_id("var")


class Variety(models.Model):
    """Cultivar / variety record (SomaVDB). `crop_type` is data — crop-as-data rule (FR-SFT-07)."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_var_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="varieties")
    name = models.CharField(max_length=200)
    crop_type = models.CharField(max_length=100)
    external_ref = models.CharField(
        max_length=100, blank=True, help_text="Upstream VDB/registry reference"
    )
    attributes = models.JSONField(
        default=dict, blank=True, help_text="e.g. lineage, chemotype for cannabis overlay"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["crop_type", "name"]
        verbose_name_plural = "varieties"

    def __str__(self) -> str:
        return f"{self.name} ({self.crop_type})"


class ProductProfile(models.Model):
    """Product interchange profile (SomaPDB): identity, category, pack sizes (SFT-06 §7)."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_prod_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="products")
    name = models.CharField(max_length=200)
    gtin = models.CharField(
        max_length=14, blank=True, help_text="GS1 GTIN where applicable (FR-SFT-09)"
    )
    category = models.CharField(max_length=100, blank=True)
    variety = models.ForeignKey(
        Variety, null=True, blank=True, on_delete=models.SET_NULL, related_name="products"
    )
    erp_ref = models.CharField(
        max_length=64, blank=True, help_text="Odoo product.product id (anchor)"
    )
    attributes = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "gtin"], name="uniq_product_gtin", condition=~models.Q(gtin="")
            ),
            models.UniqueConstraint(
                fields=["tenant", "erp_ref"],
                name="uniq_product_erp_ref",
                condition=~models.Q(erp_ref=""),
            ),
        ]

    def __str__(self) -> str:
        return self.name


class CropProfile(models.Model):
    """Built-in crop profile — the personalization backbone of the UI.

    Global reference data (not tenant-scoped): the agronomy of a tomato does not
    change per tenant. Each profile drives lifecycle stages, suggested inputs per
    stage, dashboard KPIs and the crop's UI color across the whole app.
    Cannabis profiles additionally carry the seed-to-sale overlay fields
    (plant tags, chemotype, dry/cure) used only by cannabis tenants (SFT-06).
    """

    CATEGORY_FOOD = "food"
    CATEGORY_CANNABIS = "cannabis"
    CATEGORY_CHOICES = [(CATEGORY_FOOD, "Food crop"), (CATEGORY_CANNABIS, "Cannabis")]

    crop_type = models.SlugField(unique=True, help_text="Machine key, e.g. 'tomato', 'cannabis'")
    display_name = models.CharField(max_length=100)
    botanical_family = models.CharField(max_length=100)
    rotation_group = models.CharField(
        max_length=32, help_text="Rotation class: leaf / fruit / root / legume / perennial"
    )
    category = models.CharField(max_length=16, choices=CATEGORY_CHOICES, default=CATEGORY_FOOD)
    ui_color = models.CharField(
        max_length=7, default="#FF4D00", help_text="Crop identity color used across the UI"
    )
    lifecycle = models.JSONField(
        default=list, help_text="Ordered stages: [{key,label,cta}] — drives the lifecycle stepper"
    )
    stage_inputs = models.JSONField(
        default=dict,
        help_text="{stage_key: [InputMaterial.code]} — catalog inputs fitted per stage",
    )
    stage_activities = models.JSONField(
        default=dict, help_text="{stage_key: [activity labels]} — what to do at each stage"
    )
    dashboard_kpis = models.JSONField(
        default=list, help_text="KPI keys surfaced on this crop's dashboard"
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["display_name"]

    def __str__(self) -> str:
        return self.display_name


class InputMaterial(models.Model):
    """Agronomy input catalog — JADAM, permaculture and standard organic inputs.

    Real materials only (JADAM Organic Farming, Y.-H. Kim; established
    permaculture practice). Application RATES are never prescribed here — they
    follow label/local agronomic guidance (honest-data rule).
    """

    SYSTEM_JADAM = "jadam"
    SYSTEM_PERMACULTURE = "permaculture"
    SYSTEM_ORGANIC = "organic"
    SYSTEM_MINERAL = "mineral"
    SYSTEM_CHOICES = [
        (SYSTEM_JADAM, "JADAM"),
        (SYSTEM_PERMACULTURE, "Permaculture"),
        (SYSTEM_ORGANIC, "Organic"),
        (SYSTEM_MINERAL, "Mineral"),
    ]

    code = models.CharField(
        max_length=16, unique=True, help_text="Short code, e.g. JMS, JLF, FPJ, compost"
    )
    name = models.CharField(max_length=200)
    system = models.CharField(max_length=16, choices=SYSTEM_CHOICES)
    role = models.CharField(
        max_length=32, help_text="microbial / nutrient / wetting / pest / soil / mulch / disease"
    )
    materials = models.TextField(help_text="Real ingredients/materials used to make or source it")
    application = models.TextField(
        help_text="How and when it is applied — method, not invented rates"
    )
    uom = models.CharField(max_length=32, blank=True, help_text="Typical unit, e.g. L/ha")
    suitable_stages = models.JSONField(
        default=list, blank=True, help_text="Crop lifecycle stage keys where this input fits"
    )
    source = models.CharField(
        max_length=200,
        blank=True,
        help_text="Where this practice comes from (book/tradition), never invented",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["system", "code"]

    def __str__(self) -> str:
        return f"{self.code} — {self.name}"
