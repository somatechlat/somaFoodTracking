# SPDX-License-Identifier: Apache-2.0
"""Crop process-pack schedules & stage records (FR-SFT-140…147, docs/29).

A **schedule** is one process pack instantiated on one crop season; its
**stage records** track the real execution. Every recorded stage writes a real
CTE event into the tenant hash chain (apps.agri.services.record_stage) — there
is no simulated progress anywhere in this module.
"""
from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id


def _gen_sch_id() -> str:
    return prefixed_id("sch")


def _gen_stg_id() -> str:
    return prefixed_id("stg")


class CropStageSchedule(models.Model):
    """A crop process pack instantiated on one crop season (FR-SFT-141)."""

    STATUS_ACTIVE = "active"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_CLOSED, "Closed"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_sch_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="crop_schedules")
    crop = models.ForeignKey("farm.Crop", on_delete=models.CASCADE, related_name="stage_schedules")
    # Reverse accessor exists at runtime; declared for type checkers.
    records: models.Manager[CropStageRecord]
    pack_key = models.CharField(max_length=32, help_text="e.g. banana / coffee / cacao")
    pack_version = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="crop_schedules_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["crop", "pack_key", "pack_version"],
                name="uniq_crop_pack_schedule",
            )
        ]

    def __str__(self) -> str:
        return f"{self.pack_key}@{self.pack_version} for {self.crop.lot_ref}"


class CropStageRecord(models.Model):
    """One stage's execution record within a schedule (FR-SFT-142/143)."""

    STATUS_PENDING = "pending"
    STATUS_DONE = "done"
    STATUS_SKIPPED = "skipped"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_DONE, "Done"),
        (STATUS_SKIPPED, "Skipped"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_stg_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="stage_records")
    schedule = models.ForeignKey(
        CropStageSchedule, on_delete=models.CASCADE, related_name="records"
    )
    stage_key = models.CharField(max_length=64, help_text="Stable pack stage key (never renamed)")
    stage_order = models.PositiveIntegerField()
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING)
    occurred_on = models.DateField(null=True, blank=True)
    observations = models.JSONField(
        default=dict, blank=True, help_text="Observed control-parameter values (real measurements)"
    )
    event = models.ForeignKey(
        "traceability.Event",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="stage_records",
        help_text="The real CTE event written when this stage was recorded",
    )
    # Django creates the FK attname at runtime; declared for type checkers.
    event_id: str | None
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="stage_records_recorded",
    )
    recorded_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["schedule", "stage_order"]
        constraints = [
            models.UniqueConstraint(
                fields=["schedule", "stage_key"], name="uniq_schedule_stage_key"
            )
        ]

    def __str__(self) -> str:
        return f"{self.stage_key} [{self.status}]"


def _gen_tcrop_id() -> str:
    return prefixed_id("tcrop")


def _gen_thc_id() -> str:
    return prefixed_id("thc")


class TenantCrop(models.Model):
    """One crop system selected for a tenant (multi-crop, docs/31 §10.1).

    Data-driven many-to-many between tenants and the crop-system registry
    (`apps.agri.crop_packs.CROP_SYSTEMS`): each selected row provisions its
    process pack keys. Removal is soft (is_active=False) + audited — crop
    systems are never hard-deleted, history is never retro-deleted."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_tcrop_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="tenant_crops")
    # Django creates the FK attname at runtime; declared for type checkers.
    tenant_id: str | None
    crop_key = models.CharField(
        max_length=64, help_text="Crop-system key (registry, never renamed)"
    )
    crop_name = models.CharField(max_length=200, blank=True)
    segment = models.CharField(
        max_length=32,
        blank=True,
        help_text="Cannabis segment (hemp / medicinal / adult_use) — empty for food crops",
    )
    pack_keys = models.JSONField(
        default=list, blank=True, help_text="Provisioned process-pack keys (frozen stage keys)"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["crop_key", "segment"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "crop_key", "segment"], name="uniq_tenant_crop_system"
            )
        ]

    def __str__(self) -> str:
        return f"{self.crop_key}" + (f" ({self.segment})" if self.segment else "")


class SegmentThcLimit(models.Model):
    """Configurable THC limit per cannabis segment for one tenant (CAN-F5).

    Defaults live in `apps.agri.thc.DEFAULT_THC_LIMITS`; a row here is an
    audited per-tenant override, validated against the Ecuador boundary."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_thc_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="thc_limits")
    # Django creates the FK attname at runtime; declared for type checkers.
    tenant_id: str | None
    segment = models.CharField(max_length=32, help_text="hemp / medicinal / adult_use")
    limit = models.DecimalField(
        max_digits=5, decimal_places=3, help_text="Conforms iff value < limit (strict)"
    )
    updated_by = models.CharField(max_length=200, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["segment"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "segment"], name="uniq_tenant_thc_segment")
        ]

    def __str__(self) -> str:
        return f"{self.segment} < {self.limit}"
