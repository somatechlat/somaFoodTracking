# SPDX-License-Identifier: Apache-2.0
"""Compliance console forms — FSMA 204 Traceability Plan (21 CFR 1.1315)."""
from __future__ import annotations

from django import forms

from apps.compliance.models import TraceabilityPlan


class TraceabilityPlanForm(forms.ModelForm):
    class Meta:
        model = TraceabilityPlan
        fields = [
            "ftl_identification",
            "procedures",
            "tlc_assignment_method",
            "farm_map_description",
            "poc_name",
            "poc_email",
            "poc_phone",
            "effective_date",
        ]
        widgets = {
            "ftl_identification": forms.Textarea(attrs={"rows": 3}),
            "procedures": forms.Textarea(attrs={"rows": 3}),
            "tlc_assignment_method": forms.Textarea(attrs={"rows": 3}),
            "farm_map_description": forms.Textarea(attrs={"rows": 2}),
            "effective_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }
        labels = {
            "ftl_identification": "FTL identification",
            "procedures": "Procedures",
            "tlc_assignment_method": "TLC assignment method",
            "farm_map_description": "Farm map description",
            "poc_name": "Point of contact (name)",
            "poc_email": "Point of contact (email)",
            "poc_phone": "Point of contact (phone)",
            "effective_date": "Effective date",
        }
