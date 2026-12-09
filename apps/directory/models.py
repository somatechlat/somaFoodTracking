# SPDX-License-Identifier: Apache-2.0
"""SomaDirectory — organizations, facilities, licenses (FR-SFT-33/44, SFT-06 §7).

Orgs are anchored to Odoo partners via `erp_ref` (Soma enriches traceability
attributes here; it never writes back to Odoo masters — SFT-04 F9).
"""
from __future__ import annotations

from django.db import models

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id
from apps.directory.area_types import AREA_TYPE_CHOICES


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
    # Django creates the FK attname at runtime; declared for type checkers.
    tenant_id: str | None
    name = models.CharField(max_length=200)
    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    description = models.TextField(blank=True)
    erp_ref = models.CharField(max_length=64, blank=True, help_text="Odoo res.partner id (anchor)")
    ruc = models.CharField(
        max_length=13,
        blank=True,
        help_text="Ecuadorian RUC/cédula — live-verified via SRI (FR-SFT-115)",
    )
    legal_name = models.CharField(
        max_length=200, blank=True, help_text="Legal name (razón social) as registered in the SRI"
    )
    taxpayer_type = models.CharField(
        max_length=64, blank=True, help_text="SRI taxpayer type (e.g. PERSONA NATURAL)"
    )
    sri_status = models.CharField(
        max_length=32, blank=True, help_text="SRI registration status (e.g. ACTIVO)"
    )
    sri_checked_at = models.DateTimeField(
        null=True, blank=True, help_text="When the SRI lookup last verified these fields"
    )
    country = models.CharField(max_length=2, blank=True)
    # --- farm map (docs/22): the whole-property outline the manager draws on
    # the map. Only stored/drawn geometry is ever shown — nothing invented. ---
    boundary = models.JSONField(
        default=dict,
        blank=True,
        help_text="GeoJSON Polygon/MultiPolygon of the whole farm perimeter",
    )
    area_hectares = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        null=True,
        blank=True,
        help_text="Total farm area in hectares, computed from the drawn boundary",
    )
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "erp_ref"],
                name="uniq_org_erp_ref",
                condition=~models.Q(erp_ref=""),
            ),
            models.UniqueConstraint(
                fields=["tenant", "ruc"],
                name="uniq_org_ruc",
                condition=~models.Q(ruc=""),
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Facility(models.Model):
    """LAND MASTER — one georeferenced parcel/plot or physical site.

    The land registry of the system (FR-SFT-33): Farm → Sector → Facility.
    A parcel becomes usable by processes (crops) only once it belongs to a
    sector and carries its real coordinates/boundary (master-data-first rule).
    """

    id = models.CharField(primary_key=True, max_length=40, default=_gen_fac_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="facilities")
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="facilities"
    )
    sector = models.ForeignKey(
        "Sector",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="facilities",
        help_text="Sector/zone this parcel belongs to (required before use)",
    )
    name = models.CharField(max_length=200)
    code = models.CharField(
        max_length=64, blank=True, help_text="Field identifier / location code (KDE)"
    )
    area_type = models.CharField(
        max_length=32,
        choices=AREA_TYPE_CHOICES,
        default="crop",
        help_text="Typed area of the farm (FR-SFT-112) — colours the map (FR-SFT-113)",
    )
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    boundary = models.JSONField(
        default=dict,
        blank=True,
        help_text="GeoJSON Polygon/MultiPolygon geometry as digitized on the map",
    )
    area_hectares = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    soil_type = models.CharField(max_length=64, blank=True)
    slope_degrees = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    elevation_m = models.IntegerField(null=True, blank=True)
    water_source = models.CharField(max_length=100, blank=True)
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
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="licenses"
    )
    # Django creates the FK attname at runtime; declared for type checkers.
    tenant_id: str | None
    number = models.CharField(max_length=100)
    license_type = models.CharField(max_length=100)
    issuer = models.CharField(
        max_length=200, blank=True, help_text="Issuing authority (e.g. MAG, ARCSA)"
    )
    jurisdiction = models.CharField(max_length=100, blank=True)
    issued_on = models.DateField(null=True, blank=True)
    expires_on = models.DateField(null=True, blank=True)
    document_hash = models.CharField(
        max_length=64, blank=True, help_text="SHA-256 of the stored certificate (FR-SFT-28)"
    )
    # License selection is editable after creation (docs/31 §10.2 rule 4): a
    # removed license is soft-deactivated + audited, never deleted — history
    # stays, the gate stops honoring it for NEW events.
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["expires_on"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "organization", "number"], name="uniq_license_number"
            )
        ]

    def __str__(self) -> str:
        return f"{self.number} ({self.license_type})"


def _gen_lty_id() -> str:
    return prefixed_id("lty")


def _gen_lrq_id() -> str:
    return prefixed_id("lrq")


class LicenseType(models.Model):
    """AM 003-2025 license-type catalog — the EXACT seven types (docs/31 §10.2).

    Seeded from `apps.directory.license_catalog.LICENSE_TYPES` (frozen data,
    verified names). There is NO transport license under AM 003-2025 — one may
    never be added here."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_lty_id, editable=False)
    code = models.CharField(max_length=32, unique=True, help_text="lic_1 … lic_7")
    number = models.PositiveSmallIntegerField(help_text='"Lic. N" as printed in AM 003-2025')
    name = models.CharField(max_length=200, help_text="Verified name (AM 003-2025)")
    unlocks = models.TextField(blank=True)
    blocked_without = models.TextField(blank=True)
    conditions = models.CharField(
        max_length=200, blank=True, help_text="Min-area / form conditions (recorded attributes)"
    )
    legal_ref = models.CharField(max_length=64, default="AM 003-2025")

    class Meta:
        ordering = ["number"]
        verbose_name_plural = "license types"

    def __str__(self) -> str:
        return f"Lic. {self.number} — {self.name}"


class LicenseRequirement(models.Model):
    """Capability gate row: this operation needs ANY-OF these license types.

    Data-driven matrix (docs/31 §10.2), seeded from
    `apps.directory.license_catalog.GATE_MATRIX` and editable as data. Scope is
    strictly `cannabis` — non-cannabis crops have no requirements at all
    (docs/31 §10.1)."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_lrq_id, editable=False)
    operation = models.CharField(max_length=64, help_text="Capability operation key")
    license_type = models.ForeignKey(
        LicenseType, on_delete=models.CASCADE, related_name="requirements"
    )
    # Django creates the FK attname at runtime; declared for type checkers.
    license_type_id: str | None
    crop_scope = models.CharField(max_length=32, default="cannabis")
    gate_mode = models.CharField(
        max_length=16, default="any_of", help_text="any_of: one of the rows unlocks the operation"
    )

    class Meta:
        ordering = ["operation", "license_type__number"]
        constraints = [
            models.UniqueConstraint(
                fields=["operation", "license_type", "crop_scope"], name="uniq_gate_row"
            )
        ]

    def __str__(self) -> str:
        return f"{self.operation} <- {self.license_type_id} ({self.crop_scope})"


def _gen_sec_id() -> str:
    return prefixed_id("sec")


def _gen_per_id() -> str:
    return prefixed_id("per")


def _gen_rsc_id() -> str:
    return prefixed_id("rsc")


def _gen_stk_id() -> str:
    return prefixed_id("stk")


class Sector(models.Model):
    """SECTOR MASTER — zones/blocks inside a farm (Farm → Sector → Parcel).

    Geography hierarchy of the land registry. Sub-sectors allowed via parent.
    """

    id = models.CharField(primary_key=True, max_length=40, default=_gen_sec_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sectors")
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="sectors")
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=64, blank=True)
    description = models.TextField(blank=True)
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="subsectors"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["organization", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "code"],
                name="uniq_sector_code",
                condition=~models.Q(code=""),
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})" if self.code else self.name


class PersonRole(models.Model):
    """ROLE CATALOG (global reference data) — what a person does on a farm."""

    code = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Personnel(models.Model):
    """PERSONA MASTER — people working the farm (workers, agronomists…).

    A person may or may not have a console login (user FK optional); field
    crews are records even without accounts.
    """

    id = models.CharField(primary_key=True, max_length=40, default=_gen_per_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="personnel")
    # Django creates the FK attname at runtime; declared for type checkers.
    tenant_id: str | None
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="personnel"
    )
    user = models.ForeignKey(
        "identity.SomaUser",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="personnel_records",
    )
    full_name = models.CharField(max_length=200)
    employee_code = models.CharField(max_length=64, blank=True)
    role = models.ForeignKey(
        PersonRole, null=True, blank=True, on_delete=models.SET_NULL, related_name="personnel"
    )
    phone = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["full_name"]
        verbose_name_plural = "personnel"
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "employee_code"],
                name="uniq_personnel_emp_code",
                condition=~models.Q(employee_code=""),
            ),
        ]

    def __str__(self) -> str:
        return f"{self.full_name} — {self.role}" if self.role else self.full_name


class Resource(models.Model):
    """RESOURCE MASTER — machinery, irrigation, vehicles, storage, sensors…"""

    CATEGORY_MACHINERY = "machinery"
    CATEGORY_IRRIGATION = "irrigation"
    CATEGORY_VEHICLE = "vehicle"
    CATEGORY_STORAGE = "storage"
    CATEGORY_SENSOR = "sensor"
    CATEGORY_TOOL = "tool"
    CATEGORY_OTHER = "other"
    CATEGORY_CHOICES = [
        (CATEGORY_MACHINERY, "Machinery"),
        (CATEGORY_IRRIGATION, "Irrigation"),
        (CATEGORY_VEHICLE, "Vehicle"),
        (CATEGORY_STORAGE, "Storage"),
        (CATEGORY_SENSOR, "Sensor"),
        (CATEGORY_TOOL, "Tool"),
        (CATEGORY_OTHER, "Other"),
    ]
    STATUS_AVAILABLE = "available"
    STATUS_IN_USE = "in_use"
    STATUS_MAINTENANCE = "maintenance"
    STATUS_RETIRED = "retired"
    STATUS_CHOICES = [
        (STATUS_AVAILABLE, "Available"),
        (STATUS_IN_USE, "In use"),
        (STATUS_MAINTENANCE, "Maintenance"),
        (STATUS_RETIRED, "Retired"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_rsc_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="resources")
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="resources"
    )
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=64, blank=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default=CATEGORY_OTHER)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_AVAILABLE)
    facility = models.ForeignKey(
        Facility,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="resources",
        help_text="Where it is based / deployed",
    )
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["organization", "category", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "code"],
                name="uniq_resource_code",
                condition=~models.Q(code=""),
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})" if self.code else self.name


class InputStock(models.Model):
    """INPUT INVENTORY — stock of a catalog input material at a farm/site."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_stk_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="input_stocks")
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="input_stocks"
    )
    material = models.ForeignKey(
        "catalog.InputMaterial", on_delete=models.PROTECT, related_name="stocks"
    )
    facility = models.ForeignKey(
        Facility, null=True, blank=True, on_delete=models.SET_NULL, related_name="input_stocks"
    )
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    uom = models.CharField(max_length=16, help_text="Unit of measure, e.g. kg, L")
    # Soft-delete flag (FR-SFT-65/66): stock rows are deactivated with a
    # reason + audit, never hard-deleted.
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["organization", "material"]

    def __str__(self) -> str:
        return f"{self.material.code} × {self.quantity} {self.uom}"
