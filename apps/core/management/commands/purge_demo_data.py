# SPDX-License-Identifier: Apache-2.0
"""Remove synthetic demo data — the live database holds REAL data only.

Reality rule (docs/28, FARM-4): the operator's farm is CADENA PEÑA (RUC
1713488185001), verified live against the SRI. Synthetic worlds (Green Valley
Growers, maria/carlos/ana/luis, DEMO-LOT journeys, demo sectors/parcels) exist
for TESTS ONLY and must never sit in a real demo database.

This command removes exactly the known synthetic markers and their dependent
records — nothing else. It is idempotent and non-destructive to real data:
any record not carrying a synthetic marker is left untouched.

Usage::

    uv run python manage.py purge_demo_data            # dry run (lists only)
    uv run python manage.py purge_demo_data --yes      # actually purge
"""
from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q

from apps.catalog.models import ProductProfile, Variety
from apps.core.models import Tenant
from apps.directory.models import Facility, Organization
from apps.farm.models import Crop, FarmMembership
from apps.identity.models import APICredential, SomaUser
from apps.sensors.models import Sensor
from apps.traceability.models import Event, EventLot, Lot, LotRelation

SYNTHETIC_ORGS = (
    "Soma Farms",
    "Green Valley Growers",
    "Soma Processing Plant",
    "Mercado Central",
)
SYNTHETIC_USERS = ("maria", "carlos", "ana", "luis", "demo-operator")
SYNTHETIC_LOTS = ("DEMO-LOT-001", "DEMO-LOT-002")
SYNTHETIC_VARIETIES = ("Roma VF",)
SYNTHETIC_PRODUCTS = ("Roma Tomatoes 1kg",)
SYNTHETIC_CREDENTIALS = ("demo-capture",)


class Command(BaseCommand):
    help = "Purge synthetic demo data (Green Valley Growers & co.) — real data only."

    def add_arguments(self, parser):
        parser.add_argument(
            "--yes",
            action="store_true",
            help="actually delete (default: dry run, lists what would go)",
        )
        parser.add_argument("--tenant", default="soma-farms", help="tenant slug")

    def handle(self, *args, **options):
        tenant = Tenant.objects.filter(slug=options["tenant"]).first()
        if tenant is None:
            self.stdout.write(f"tenant '{options['tenant']}' not found — nothing to do")
            return

        orgs = Organization.objects.filter(tenant=tenant, name__in=SYNTHETIC_ORGS)
        users = SomaUser.objects.filter(tenant=tenant, username__in=SYNTHETIC_USERS)
        lots = Lot.objects.filter(tenant=tenant, lot_ref__in=SYNTHETIC_LOTS)
        org_ids = list(orgs.values_list("id", flat=True))
        lot_ids = list(lots.values_list("id", flat=True))
        event_ids = list(
            EventLot.objects.filter(lot_id__in=lot_ids).values_list("event_id", flat=True)
        )
        events = Event.objects.filter(tenant=tenant).filter(
            Q(organization_id__in=org_ids) | Q(id__in=event_ids) | Q(source__system="seed_demo")
        )

        plan = [
            ("crop seasons", Crop.objects.filter(tenant=tenant, organization__in=orgs)),
            ("traceability events", events),
            (
                "lot relations",
                LotRelation.objects.filter(tenant=tenant).filter(
                    Q(parent_id__in=lot_ids) | Q(child_id__in=lot_ids)
                ),
            ),
            ("lots", lots),
            ("farm memberships", FarmMembership.objects.filter(organization__in=orgs)),
            ("sensors", Sensor.objects.filter(tenant=tenant, organization__in=orgs)),
            (
                "facilities + sectors",
                Facility.objects.filter(tenant=tenant, organization__in=orgs),
            ),
            ("organizations", orgs),
            ("console users", users),
            (
                "api credentials",
                APICredential.objects.filter(name__in=SYNTHETIC_CREDENTIALS),
            ),
            ("varieties", Variety.objects.filter(tenant=tenant, name__in=SYNTHETIC_VARIETIES)),
            (
                "product profiles",
                ProductProfile.objects.filter(tenant=tenant, name__in=SYNTHETIC_PRODUCTS),
            ),
        ]

        total = 0
        for label, qs in plan:
            count = qs.count()
            total += count
            self.stdout.write(f"{label}: {count}")

        if not options["yes"]:
            self.stdout.write(
                self.style.WARNING(
                    "DRY RUN — nothing deleted. Re-run with --yes to purge synthetic data."
                )
            )
            return

        with transaction.atomic():
            for _label, qs in plan:
                qs.delete()
        self.stdout.write(
            self.style.SUCCESS(
                f"Purged synthetic demo data ({total} records). "
                "Seed the real farm with: manage.py seed_cadena_pena"
            )
        )
