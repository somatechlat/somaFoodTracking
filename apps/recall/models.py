# SPDX-License-Identifier: Apache-2.0
"""Recall management (FR-SFT-17..21) — recalls, scope by lot genealogy, notifications."""
from __future__ import annotations

from django.db import models

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id


def _gen_rcn_id() -> str:
    return prefixed_id("rcn")


def _gen_rec_id() -> str:
    return prefixed_id("rec")


class Recall(models.Model):
    STATUS_DRAFT = "draft"
    STATUS_ACTIVE = "active"
    STATUS_RESOLVED = "resolved"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = [
        (STATUS_DRAFT, "Draft"),
        (STATUS_ACTIVE, "Active"),
        (STATUS_RESOLVED, "Resolved"),
        (STATUS_CLOSED, "Closed"),
    ]

    SEVERITY_CHOICES = [
        ("class_i", "Class I — health hazard"),
        ("class_ii", "Class II — temporary/medically reversible"),
        ("class_iii", "Class III — unlikely health hazard"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_rec_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="recalls")
    title = models.CharField(max_length=200)
    reason = models.TextField()
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default="class_ii")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    lots = models.ManyToManyField("traceability.Lot", related_name="recalls")
    initiated_by = models.ForeignKey(
        "identity.SomaUser",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="recalls",
    )
    initiated_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-initiated_at"]

    def __str__(self) -> str:
        return f"{self.id} {self.title}"


class RecallNotification(models.Model):
    """One notified trading partner for a recall (FR-SFT-19)."""

    STATUS_PENDING = "pending"
    STATUS_SENT = "sent"
    STATUS_ACKNOWLEDGED = "acknowledged"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_SENT, "Sent"),
        (STATUS_ACKNOWLEDGED, "Acknowledged"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_rcn_id, editable=False)
    recall = models.ForeignKey(Recall, on_delete=models.CASCADE, related_name="notifications")
    organization = models.ForeignKey("directory.Organization", on_delete=models.CASCADE)
    channel = models.CharField(max_length=20, default="email")
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default=STATUS_PENDING)
    sent_at = models.DateTimeField(null=True, blank=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["recall", "organization"], name="uniq_recall_org")
        ]
