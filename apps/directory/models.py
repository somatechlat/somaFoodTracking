# SPDX-License-Identifier: Apache-2.0
"""SomaDirectory — organizations, facilities, licenses (FR-SFT-33/44, SFT-06 §7).

Orgs are anchored to Odoo partners via `erp_ref` (Soma enriches traceability
attributes here; it never writes back to Odoo masters — SFT-04 F9).
"""
from __future__ import annotations

from django.db import models

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id


def _gen_fac_id() -> str:
    return prefixed_id("fac")

def _gen_lic_id() -> str:
    return prefixed_id("lic")

def _gen_org_id() -> str:
    return prefixed_id("org")


class Organization(models.Model):
    KIND_FARM = "farm"
    KIND_PROCESSOR = "processor"
    KIND_LOGISTICS = "logistics"
    KIND_RETAILER = "retailer"
    KIND_EXPORTER = "exporter"
    KIND_LAB = "lab"
    KIND_CHOICES = [
        (KIND_FARM, "Farm / producer"),
        (KIND_PROCESSOR, "Processor"),
        (KIND_LOGISTICS, "Logistics / warehouse"),
        (KIND_RETAILER, "Retailer"),
        (KIND_EXPORTER, "Exporter"),
        (KIND_LAB, "Laboratory"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_org_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="organizations")
    name = models.CharField(max_length=200)
    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    erp_ref = models.CharField(max_length=64, blank=True, help_text="Odoo res.partner id (anchor)")
    country = models.CharField(max_length=2, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "erp_ref"], name="uniq_org_erp_ref",
                                    condition=~models.Q(erp_ref=""))
        ]

    def __str__(self) -> str:
        return self.name


class Facility(models.Model):
    """Physical site: farm plot block, plant, warehouse, store (CTE location KDEs)."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_fac_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="facilities")
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="facilities")
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=64, blank=True, help_text="Field identifier / location code (KDE)")
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "facilities"

    def __str__(self) -> str:
        return f"{self.name} ({self.code})" if self.code else self.name


class License(models.Model):
    """Operating license per organization (cannabis overlay requirement CM-SFT-15,
    useful for every regulated kind — data, not schema)."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_lic_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="licenses")
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="licenses")
    number = models.CharField(max_length=100)
    license_type = models.CharField(max_length=100)
    jurisdiction = models.CharField(max_length=100, blank=True)
    issued_on = models.DateField(null=True, blank=True)
    expires_on = models.DateField(null=True, blank=True)
    document_hash = models.CharField(max_length=64, blank=True, help_text="SHA-256 of the stored certificate (FR-SFT-28)")

    class Meta:
        ordering = ["expires_on"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "organization", "number"], name="uniq_license_number")
        ]

    def __str__(self) -> str:
        return f"{self.number} ({self.license_type})"
