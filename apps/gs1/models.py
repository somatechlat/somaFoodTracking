# SPDX-License-Identifier: Apache-2.0
"""GS1 identification key models — GTIN, GLN, SSCC (REQ-6).

One row per GS1 key per tenant.  Every key is validated with the real GS1
mod-10 check-digit algorithm (see :mod:`apps.gs1.identifiers`) — a wrong check
digit is rejected at the model layer, never stored.

Links to the rest of SFT are deliberately nullable: a GS1 key may exist before
(or independently of) the catalog/directory records it describes.
"""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import Tenant
from apps.gs1.identifiers import (
    CheckDigitError,
    validate_gln,
    validate_gtin,
    validate_sscc,
)


class Gtin(models.Model):
    """Global Trade Item Number (AI 01) — product identification.

    `gtin` is stored in its 14-digit AI 01 form (GS1 General Specifications);
    shorter GTIN forms are accepted by :func:`apps.gs1.identifiers.to_gtin14`.
    `company_prefix` records the GS1 Company Prefix so that EPC URIs (LGTIN)
    can be built without guessing — EPC TDS 2.3 §7.18 requires the split point.
    """

    id = models.BigAutoField(primary_key=True)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="gtins")
    gtin = models.CharField(
        max_length=14,
        help_text="14-digit GTIN (AI 01), check digit validated (GTIN-8/12/13 accepted at write time "
        "via identifiers.to_gtin14)",
    )
    company_prefix = models.CharField(
        max_length=12,
        help_text="GS1 Company Prefix digits (6-12), required to build LGTIN EPC URIs (TDS §7.18)",
    )
    product_name = models.CharField(max_length=200)
    product = models.ForeignKey(
        "catalog.ProductProfile",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="gtins",
    )
    # Django creates the FK attname at runtime; declared for type checkers.
    product_id: str | None
    # AI (37) Count of trade items — set when the trade item is quantified by
    # counted items ("count"), or a UN/ECE Rec 20 measure unit code when it is
    # quantified by measure ("measure"). Either may be left empty.
    count_ai37 = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="AI (37) Count of trade items (n..8) — when the GTIN is quantified by count",
    )
    measure_uom = models.CharField(
        max_length=3,
        blank=True,
        help_text="UN/ECE Rec 20 measure unit code (e.g. KGM, LTR) — when the GTIN is quantified by measure",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["gtin"]
        verbose_name = "GTIN"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "gtin"], name="uniq_gtin_per_tenant"),
        ]

    def clean(self) -> None:
        errors: dict[str, str] = {}
        try:
            self.gtin = validate_gtin(self.gtin)
        except CheckDigitError as exc:
            errors["gtin"] = str(exc)
        if self.gtin and len(self.gtin) != 14:
            errors["gtin"] = "GTIN must be stored in its 14-digit AI 01 form"
        prefix = self.company_prefix or ""
        if not prefix.isdigit() or not (6 <= len(prefix) <= 12):
            errors["company_prefix"] = "Company prefix must be 6-12 digits"
        elif self.gtin and len(self.gtin) == 14 and not self.gtin[1:].startswith(prefix):
            errors["company_prefix"] = (
                "Company prefix must be the leading digits of the GTIN item reference"
            )
        if errors:
            raise ValidationError(errors)

    def __str__(self) -> str:
        return f"{self.gtin} — {self.product_name}"


class Gln(models.Model):
    """Global Location Number (AI 414) — location / party identification.

    `extension` is the GLN extension component (AI 254); the pure identity of
    the location itself has no extension (SGLN extension ``0``).
    """

    id = models.BigAutoField(primary_key=True)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="glns")
    gln = models.CharField(max_length=13, help_text="13-digit GLN (AI 414), check digit validated")
    company_prefix = models.CharField(
        max_length=12,
        help_text="GS1 Company Prefix digits (6-12), required to build SGLN/PGLN EPC URIs",
    )
    extension = models.CharField(
        max_length=20,
        blank=True,
        help_text="GLN extension component (AI 254); empty = the location itself (SGLN extension 0)",
    )
    name = models.CharField(max_length=200)
    facility = models.ForeignKey(
        "directory.Facility",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="glns",
    )
    organization = models.ForeignKey(
        "directory.Organization",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="glns",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    # Django creates the FK attnames at runtime; declared for type checkers.
    facility_id: str | None
    organization_id: str | None

    class Meta:
        ordering = ["gln"]
        verbose_name = "GLN"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "gln", "extension"], name="uniq_gln_per_tenant"
            ),
        ]

    def clean(self) -> None:
        errors: dict[str, str] = {}
        try:
            self.gln = validate_gln(self.gln)
        except CheckDigitError as exc:
            errors["gln"] = str(exc)
        prefix = self.company_prefix or ""
        if not prefix.isdigit() or not (6 <= len(prefix) <= 12):
            errors["company_prefix"] = "Company prefix must be 6-12 digits"
        elif self.gln and not self.gln.startswith(prefix):
            errors["company_prefix"] = "Company prefix must be the leading digits of the GLN"
        if errors:
            raise ValidationError(errors)

    def __str__(self) -> str:
        return f"{self.gln} — {self.name}"


class Sscc(models.Model):
    """Serial Shipping Container Code (AI 00) — logistics unit identification."""

    STATUS_OPEN = "open"
    STATUS_CLOSED = "closed"
    STATUS_CONSOLIDATED = "consolidated"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_CLOSED, "Closed"),
        (STATUS_CONSOLIDATED, "Consolidated"),
    ]

    id = models.BigAutoField(primary_key=True)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="ssccs")
    sscc = models.CharField(max_length=18, help_text="18-digit SSCC (AI 00), check digit validated")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN)
    lots = models.ManyToManyField("traceability.Lot", blank=True, related_name="ssccs")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sscc"]
        verbose_name = "SSCC"
        verbose_name_plural = "SSCCs"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "sscc"], name="uniq_sscc_per_tenant"),
        ]

    def clean(self) -> None:
        try:
            self.sscc = validate_sscc(self.sscc)
        except CheckDigitError as exc:
            raise ValidationError({"sscc": str(exc)})

    def __str__(self) -> str:
        return self.sscc
