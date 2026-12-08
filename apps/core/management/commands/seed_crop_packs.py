# SPDX-License-Identifier: Apache-2.0
"""Seed crop process packs — banana · coffee · cacao (FR-SFT-145, docs/29).

The packs themselves are immutable reference data in
``apps.agri.crop_packs`` (research-sourced, cited). This command:

1. verifies the catalogue against the documented acceptance reference
   (stage counts + stable keys),
2. instantiates the pack schedule on every active crop season whose
   ``crop_type`` matches a pack and that has none yet — NON-DESTRUCTIVE:
   existing schedules and records are never touched.

Usage::

    uv run python manage.py seed_crop_packs            # all tenants
    uv run python manage.py seed_crop_packs --tenant soma-farms
"""
from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.agri.crop_packs import CROP_PACKS
from apps.agri.models import CropStageSchedule
from apps.agri.services import instantiate_pack
from apps.core.models import Tenant
from apps.farm.models import Crop

EXPECTED_COUNTS = {"banana": 16, "coffee": 21, "cacao": 17}


class Command(BaseCommand):
    help = "Verify crop process packs and instantiate schedules on matching crop seasons."

    def add_arguments(self, parser):
        parser.add_argument("--tenant", default="", help="tenant slug (default: all)")

    def handle(self, *args, **options):
        # 1. Catalogue integrity = the ISO document's acceptance reference.
        for crop_key, expected in EXPECTED_COUNTS.items():
            pack = CROP_PACKS.get(crop_key)
            if pack is None or len(pack.stages) != expected:
                raise SystemExit(
                    f"pack '{crop_key}' broken: expected {expected} stages, "
                    f"got {len(pack.stages) if pack else 0}"
                )
            self.stdout.write(
                self.style.SUCCESS(f"pack {crop_key}@{pack.version}: {len(pack.stages)} stages")
            )

        # 2. Instantiate schedules on real crop seasons (additive only).
        tenants = (
            Tenant.objects.filter(slug=options["tenant"], is_active=True)
            if options["tenant"]
            else Tenant.objects.filter(is_active=True)
        )
        made = 0
        for tenant in tenants:
            for crop in Crop.objects.filter(tenant=tenant, is_active=True):
                if crop.crop_type not in CROP_PACKS:
                    continue
                if CropStageSchedule.objects.filter(crop=crop).exists():
                    continue
                user = getattr(crop, "created_by", None)
                if user is None:
                    from apps.farm.models import FarmMembership

                    membership = FarmMembership.objects.filter(
                        organization=crop.organization, role__in=("owner", "manager")
                    ).first()
                    user = membership.user if membership else None
                if user is None:
                    self.stdout.write(
                        self.style.WARNING(
                            f"  skipped: {crop.lot_ref} has no owner/manager to record stages"
                        )
                    )
                    continue
                instantiate_pack(crop=crop, user=user)
                made += 1
                self.stdout.write(
                    f"  schedule: {crop.crop_type}@1 -> {crop.lot_ref} ({crop.organization.name})"
                )
        self.stdout.write(self.style.SUCCESS(f"done — {made} new schedules, nothing modified"))
