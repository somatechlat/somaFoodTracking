# SPDX-License-Identifier: Apache-2.0
"""Shared kernel models: Tenant, AuditLog, OutboxEntry (SFT-03 §5, SFT-09 §3)."""
from __future__ import annotations

from django.db import models
from django.utils import timezone

from apps.core.ulids import prefixed_id


def _gen_aud_id() -> str:
    return prefixed_id("aud")


def _gen_out_id() -> str:
    return prefixed_id("out")


def _gen_tenant_id() -> str:
    return prefixed_id("tenant")


class Tenant(models.Model):
    """One tenant = one Odoo database (SFT-04 §3). Crop overlay is data, never schema (FR-SFT-07)."""

    OVERLAY_NONE = ""
    OVERLAY_CANNABIS = "cannabis"
    OVERLAY_CHOICES = [
        (OVERLAY_NONE, "None (FoodTraze model)"),
        (OVERLAY_CANNABIS, "Cannabis (OpenTHC overlay)"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_tenant_id, editable=False)
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    overlay = models.CharField(
        max_length=32, choices=OVERLAY_CHOICES, default=OVERLAY_NONE, blank=True
    )
    odoo_database = models.CharField(
        max_length=100, blank=True, help_text="Odoo DB name (= tenant anchor)"
    )
    default_organization = models.ForeignKey(
        "directory.Organization",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Default console farm (FR-SFT-116) — used when no ?org= is given",
    )
    # Django creates the FK attname at runtime; declared for type checkers.
    default_organization_id: str | None
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["slug"]

    def __str__(self) -> str:
        return self.name


class AuditLog(models.Model):
    """Append-only audit trail for mutating actions (FR-SFT-42, SEC-SFT-10)."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_aud_id, editable=False)
    tenant = models.ForeignKey(
        Tenant, null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_logs"
    )
    # Django creates the FK attname at runtime; declared for type checkers.
    tenant_id: str | None
    actor = models.CharField(max_length=200, blank=True, help_text="user_ref or API credential ref")
    action = models.CharField(max_length=100)
    target = models.CharField(max_length=200, blank=True)
    payload = models.JSONField(default=dict, blank=True)
    correlation_id = models.CharField(max_length=64, blank=True, db_index=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.action} {self.target}"


class OutboxEntry(models.Model):
    """Transactional outbox (SFT-03 §3.2): domain events dispatched reliably to
    SomaLink webhooks and/or Fabric anchoring."""

    STATUS_PENDING = "pending"
    STATUS_RUNNING = "running"
    STATUS_DELIVERED = "delivered"
    STATUS_FAILED = "failed"
    STATUS_DEAD = "dead"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_RUNNING, "Running (claimed by a worker)"),
        (STATUS_DELIVERED, "Delivered"),
        (STATUS_FAILED, "Failed (will retry)"),
        (STATUS_DEAD, "Dead (retry budget exhausted)"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_out_id, editable=False)
    tenant = models.ForeignKey(
        Tenant, null=True, blank=True, on_delete=models.CASCADE, related_name="outbox_entries"
    )
    event_type = models.CharField(max_length=100, db_index=True)
    payload = models.JSONField(default=dict)
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True
    )
    attempts = models.PositiveIntegerField(default=0)
    next_attempt_at = models.DateTimeField(default=timezone.now, db_index=True)
    last_error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["next_attempt_at"]
        verbose_name_plural = "outbox entries"
        indexes = [
            # Dispatch drain path (architect F-18): status filter + due-time order.
            models.Index(fields=["status", "next_attempt_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.event_type} [{self.status}]"
