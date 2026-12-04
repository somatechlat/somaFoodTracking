# SPDX-License-Identifier: Apache-2.0
"""Compliance packs & evidence (FR-SFT-22..26).

A pack is a versioned set of rule rows (stricter KDEs, required docs, checks)
applied on top of the baseline CTE catalog — data, not schema (FR-SFT-02).
"""
from __future__ import annotations

from django.db import models

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id


def _gen_cpk_id() -> str:
    return prefixed_id("cpk")

def _gen_evd_id() -> str:
    return prefixed_id("evd")


class CompliancePack(models.Model):
    id = models.CharField(primary_key=True, max_length=40, default=_gen_cpk_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="compliance_packs")
    code = models.CharField(max_length=50, help_text="e.g. GLOBALG.A.P., FDA FSMA 204, EU OCS")
    name = models.CharField(max_length=200)
    version = models.CharField(max_length=20, default="1.0")
    rules = models.JSONField(default=dict, blank=True,
                             help_text="Extra required KDEs per CTE type, thresholds, docs")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["code", "-version"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code", "version"], name="uniq_pack_version")
        ]

    def __str__(self) -> str:
        return f"{self.code} v{self.version}"


class EvidenceDocument(models.Model):
    """Certificate / audit evidence with content hash (FR-SFT-28)."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_evd_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="evidence_documents")
    pack = models.ForeignKey(CompliancePack, null=True, blank=True,
                             on_delete=models.SET_NULL, related_name="documents")
    organization = models.ForeignKey("directory.Organization", null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name="evidence_documents")
    doc_type = models.CharField(max_length=100)
    reference = models.CharField(max_length=128, blank=True)
    document_hash = models.CharField(max_length=64, help_text="SHA-256 of the stored file")
    issued_on = models.DateField(null=True, blank=True)
    expires_on = models.DateField(null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]
