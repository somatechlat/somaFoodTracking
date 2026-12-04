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
    external_ref = models.CharField(max_length=100, blank=True, help_text="Upstream VDB/registry reference")
    attributes = models.JSONField(default=dict, blank=True, help_text="e.g. lineage, chemotype for cannabis overlay")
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
    gtin = models.CharField(max_length=14, blank=True, help_text="GS1 GTIN where applicable (FR-SFT-09)")
    category = models.CharField(max_length=100, blank=True)
    variety = models.ForeignKey(Variety, null=True, blank=True, on_delete=models.SET_NULL, related_name="products")
    erp_ref = models.CharField(max_length=64, blank=True, help_text="Odoo product.product id (anchor)")
    attributes = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "gtin"], name="uniq_product_gtin",
                                    condition=~models.Q(gtin="")),
            models.UniqueConstraint(fields=["tenant", "erp_ref"], name="uniq_product_erp_ref",
                                    condition=~models.Q(erp_ref="")),
        ]

    def __str__(self) -> str:
        return self.name
