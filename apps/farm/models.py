# SPDX-License-Identifier: Apache-2.0
"""Farm memberships and crop lifecycle records (multi-farm, multi-user)."""
from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id
from apps.directory.models import Facility, Organization


def _gen_mem_id() -> str:
    return prefixed_id("mem")


def _gen_crop_id() -> str:
    return prefixed_id("crop")


class FarmMembership(models.Model):
    """Links a user to a farm with a role — the multi-user/multi-farm access model.

    A user may belong to many farms; a farm has many users. Roles gate actions:
    viewer reads, worker logs activities, manager also manages crops/fields,
    owner additionally manages members."""

    ROLE_OWNER = "owner"
    ROLE_MANAGER = "manager"
    ROLE_WORKER = "worker"
    ROLE_VIEWER = "viewer"
    ROLE_CHOICES = [
        (ROLE_OWNER, "Owner"),
        (ROLE_MANAGER, "Manager"),
        (ROLE_WORKER, "Worker"),
        (ROLE_VIEWER, "Viewer"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_mem_id, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="farm_memberships"
    )
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="memberships"
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_WORKER)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["organization__name", "user__username"]
        constraints = [
            models.UniqueConstraint(fields=["user", "organization"], name="uniq_user_farm"),
        ]

    def __str__(self) -> str:
        return f"{self.user.username} @ {self.organization.name} ({self.role})"

    @property
    def can_log(self) -> bool:
        return self.role in (self.ROLE_OWNER, self.ROLE_MANAGER, self.ROLE_WORKER)

    @property
    def can_manage(self) -> bool:
        return self.role in (self.ROLE_OWNER, self.ROLE_MANAGER)


class Crop(models.Model):
    """One growing season on one field block — planting through harvest.

    Activities are not stored here: they are CTE events (input_application,
    irrigation, harvest…) linked through the lot, so the farm console and the
    consumer journey read the same source of truth."""

    STATUS_GROWING = "growing"
    STATUS_HARVESTED = "harvested"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = [
        (STATUS_GROWING, "Growing"),
        (STATUS_HARVESTED, "Harvested"),
        (STATUS_CLOSED, "Closed"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_crop_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="crops")
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="crops", help_text="The farm"
    )
    facility = models.ForeignKey(
        Facility, on_delete=models.PROTECT, related_name="crops", help_text="Field block"
    )
    crop_type = models.CharField(max_length=64, help_text="e.g. tomato")
    variety = models.CharField(max_length=100, blank=True)
    lot = models.ForeignKey(
        "traceability.Lot", null=True, blank=True, on_delete=models.SET_NULL, related_name="crops"
    )
    lot_ref = models.CharField(max_length=64, help_text="Traceability lot reference")
    planting_date = models.DateField()
    expected_harvest_date = models.DateField(null=True, blank=True)
    quantity_planted = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    unit = models.CharField(max_length=16, default="kg")
    area_hectares = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_GROWING)
    responsible = models.ForeignKey(
        "directory.Personnel",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="crops",
        help_text="Person responsible for this crop season",
    )
    # Django creates the FK attname at runtime; declared for type checkers.
    responsible_id: str | None
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="crops_created",
    )
    # Soft-delete flag (FR-SFT-65/66): deactivation keeps the record and its
    # audit trail — crops are never hard-deleted.
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-planting_date"]

    def __str__(self) -> str:
        return f"{self.crop_type} {self.variety} @ {self.facility.name} ({self.lot_ref})"
