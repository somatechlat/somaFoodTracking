# SPDX-License-Identifier: Apache-2.0
"""Seed the AM 003-2025 license catalog + capability gate matrix (docs/31 §10.2).

Reference data, seeded from the frozen source of truth
`apps.directory.license_catalog` (LICENSE_TYPES + GATE_MATRIX) — exactly seven
license types, NO transport license. The runtime capability gate reads the
seeded `LicenseType` / `LicenseRequirement` rows as DATA (editable as data,
fail-closed on data loss).
"""
from __future__ import annotations

from django.db import migrations

from apps.directory.license_catalog import GATE_MATRIX, LICENSE_TYPES


def _seed(apps, schema_editor):
    LicenseType = apps.get_model("directory", "LicenseType")
    LicenseRequirement = apps.get_model("directory", "LicenseRequirement")
    for spec in LICENSE_TYPES:
        row, _created = LicenseType.objects.update_or_create(
            code=spec.code,
            defaults={
                "number": spec.number,
                "name": spec.name,
                "unlocks": spec.unlocks,
                "blocked_without": spec.blocked_without,
                "conditions": spec.conditions,
                "legal_ref": "AM 003-2025",
            },
        )
        for operation, codes in GATE_MATRIX.items():
            if spec.code in codes:
                LicenseRequirement.objects.get_or_create(
                    operation=operation,
                    license_type=row,
                    crop_scope="cannabis",
                    defaults={"gate_mode": "any_of"},
                )


def _unseed(apps, schema_editor):
    LicenseType = apps.get_model("directory", "LicenseType")
    LicenseType.objects.filter(legal_ref="AM 003-2025").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("directory", "0008_licensetype_license_is_active_license_issuer_and_more"),
    ]

    operations = [
        migrations.RunPython(_seed, _unseed),
    ]
