# SPDX-License-Identifier: Apache-2.0
"""Vendor trust network & Digital Product Passport (FR-SFT-33..38).

Trust scores are computed, auditable aggregates over compliance evidence,
recalls and partner attestations — never a black-box number (NFR-SFT-12).
"""
from __future__ import annotations

from django.db import models

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id


def _gen_att_id() -> str:
    return prefixed_id("att")

def _gen_dpp_id() -> str:
    return prefixed_id("dpp")

def _gen_trp_id() -> str:
    return prefixed_id("trp")


class TrustProfile(models.Model):
    """Trust record for one organization (FR-SFT-34)."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_trp_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="trust_profiles")
    organization = models.OneToOneField("directory.Organization", on_delete=models.CASCADE,
                                        related_name="trust_profile")
    score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    score_breakdown = models.JSONField(default=dict, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Trust {self.organization.name}: {self.score}"


class Attestation(models.Model):
    """Partner attestation feeding the trust score (FR-SFT-35)."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_att_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="attestations")
    organization = models.ForeignKey("directory.Organization", on_delete=models.CASCADE,
                                     related_name="attestations")
    attestation_type = models.CharField(max_length=100)
    statement = models.TextField(blank=True)
    evidence_hash = models.CharField(max_length=64, blank=True)
    attested_by = models.CharField(max_length=120, blank=True)
    attested_at = models.DateTimeField(auto_now_add=True)
    expires_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-attested_at"]


class DigitalProductPassport(models.Model):
    """DPP snapshot for one lot/product — the shareable passport document (FR-SFT-37)."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_dpp_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="dpps")
    lot = models.ForeignKey("traceability.Lot", on_delete=models.CASCADE, related_name="dpps")
    document = models.JSONField(default=dict, help_text="Assembled passport payload (identity, journey, footprint, compliance)")
    document_hash = models.CharField(max_length=64)
    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-generated_at"]
