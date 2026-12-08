# SPDX-License-Identifier: Apache-2.0
"""Seed a demo tenant with a full farm-to-fork journey (idempotent).

Usage: `uv run python manage.py seed_demo` — then open:
  /                       landing page
  /t/DEMO-LOT-001         TrustQR journey (planting → … → delivery)
  /t/DEMO-LOT-002         second product story
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import ProductProfile, Variety
from apps.core.models import Tenant
from apps.directory.models import Facility, Organization
from apps.portal.models import BrandingConfig
from apps.traceability.application.record_event import record_event
from apps.traceability.domain.events import EventEnvelope
from apps.traceability.models import Lot


class Command(BaseCommand):
    help = "Seed demo tenant, branding, and two product journeys (idempotent)"

    @transaction.atomic
    def handle(self, *args, **options):
        tenant, _ = Tenant.objects.get_or_create(
            slug="soma-farms", defaults={"name": "Soma Farms", "odoo_database": "soma_demo"}
        )

        branding, _ = BrandingConfig.objects.get_or_create(tenant=tenant)
        branding.app_name = "SomaFoodTracking"
        branding.tagline = "Farm to fork, verified"
        # Soma brand system (somatech.dev / yachaq.ai): #FF4D00, Inter/Geist, dark-first
        branding.primary_color = "#FF4D00"
        branding.secondary_color = "#1F1F1F"
        branding.accent_color = "#FF4D00"
        branding.background_color = "#FAFAFA"
        branding.surface_color = "#FFFFFF"
        branding.text_color = "#121212"
        branding.font_family = "Inter"
        branding.heading_font_family = "Geist"
        branding.dark_background_color = "#0A0A0A"
        branding.dark_surface_color = "#121212"
        branding.dark_text_color = "#F5F5F5"
        branding.save()

        org_farm, _ = Organization.objects.get_or_create(
            tenant=tenant, name="Soma Farms", defaults={"kind": Organization.KIND_FARM}
        )
        org_pack, _ = Organization.objects.get_or_create(
            tenant=tenant,
            name="Soma Processing Plant",
            defaults={"kind": Organization.KIND_PROCESSOR},
        )
        org_retail, _ = Organization.objects.get_or_create(
            tenant=tenant, name="Mercado Central", defaults={"kind": Organization.KIND_RETAILER}
        )
        block7, _ = Facility.objects.get_or_create(
            tenant=tenant, organization=org_farm, name="Block 7", defaults={"code": "B7"}
        )
        plant, _ = Facility.objects.get_or_create(
            tenant=tenant, organization=org_pack, name="Packing Hall", defaults={"code": "PH1"}
        )

        variety, _ = Variety.objects.get_or_create(
            tenant=tenant, name="Roma VF", crop_type="tomato"
        )
        product, _ = ProductProfile.objects.get_or_create(
            tenant=tenant,
            name="Roma Tomatoes 1kg",
            defaults={"category": "fresh produce", "variety": variety},
        )

        now = datetime.now(UTC)
        journeys = {
            "DEMO-LOT-001": [
                (
                    "planting",
                    {
                        "farm_location": "Soma Farms, Valley North",
                        "crop_type": "tomato",
                        "crop_variety": "Roma VF",
                        "field_id": "B7",
                        "planting_date": "2026-08-12",
                    },
                    now - timedelta(days=110),
                    org_farm,
                    block7,
                ),
                (
                    "irrigation",
                    {
                        "irrigation_method": "drip",
                        "water_source": "well-3",
                        "irrigation_date": "2026-09-20",
                        "water_quantity": "4500",
                    },
                    now - timedelta(days=70),
                    org_farm,
                    block7,
                ),
                (
                    "input_application",
                    {
                        "input_type": "fertilizer",
                        "product_name": "NPK 15-15-15",
                        "application_date": "2026-09-25",
                        "quantity_applied": "120",
                    },
                    now - timedelta(days=65),
                    org_farm,
                    block7,
                ),
                (
                    "harvest",
                    {
                        "harvest_date": "2026-12-01",
                        "harvest_quantity": "2400",
                        "batch_id": "DEMO-LOT-001",
                        "harvest_location": "Block 7",
                    },
                    now - timedelta(days=3),
                    org_farm,
                    block7,
                ),
                (
                    "product_receiving",
                    {
                        "source_batch": "DEMO-LOT-001",
                        "supplier_name": "Soma Farms",
                        "receiving_date": "2026-12-02",
                        "quantity_received": "2380",
                    },
                    now - timedelta(days=2, hours=6),
                    org_pack,
                    plant,
                ),
                (
                    "quality_inspection",
                    {
                        "inspection_date": "2026-12-02",
                        "quality_status": "pass",
                        "test_results": "Grade A · residue screen negative",
                        "inspector_name": "QA Team",
                    },
                    now - timedelta(days=2, hours=4),
                    org_pack,
                    plant,
                ),
                (
                    "packaging",
                    {
                        "packaging_date": "2026-12-02",
                        "packaging_type": "recyclable crate",
                        "product_lot_number": "DEMO-LOT-001",
                        "quantity_packed": "2400",
                    },
                    now - timedelta(days=2, hours=2),
                    org_pack,
                    plant,
                ),
                (
                    "shipment_dispatch",
                    {
                        "shipment_id": "SHP-2026-1203",
                        "dispatch_datetime": "2026-12-03",
                        "dispatch_location": "Packing Hall",
                        "batch": "DEMO-LOT-001",
                        "quantity": "2400",
                        "unit": "kg",
                        "carrier": "AndesLog",
                        "destination": "Mercado Central",
                    },
                    now - timedelta(days=1, hours=8),
                    org_pack,
                    plant,
                ),
                (
                    "delivery_confirmation",
                    {
                        "shipment_id": "SHP-2026-1203",
                        "delivery_datetime": "2026-12-03",
                        "delivery_location": "Mercado Central",
                        "receiver_org": "Mercado Central",
                        "batch": "DEMO-LOT-001",
                        "quantity_delivered": "2390",
                        "proof_of_delivery_reference": "POD-7781",
                        "status": "accepted",
                    },
                    now - timedelta(days=1, hours=2),
                    org_retail,
                    None,
                ),
            ],
            "DEMO-LOT-002": [
                (
                    "harvest",
                    {
                        "harvest_date": "2026-12-02",
                        "harvest_quantity": "1800",
                        "batch_id": "DEMO-LOT-002",
                        "harvest_location": "Block 3",
                    },
                    now - timedelta(days=2),
                    org_farm,
                    None,
                ),
                (
                    "packaging",
                    {
                        "packaging_date": "2026-12-03",
                        "packaging_type": "flow wrap",
                        "product_lot_number": "DEMO-LOT-002",
                        "quantity_packed": "1750",
                    },
                    now - timedelta(days=1, hours=20),
                    org_pack,
                    plant,
                ),
                (
                    "shipment_dispatch",
                    {
                        "shipment_id": "SHP-2026-1204",
                        "dispatch_datetime": "2026-12-04",
                        "dispatch_location": "Packing Hall",
                        "batch": "DEMO-LOT-002",
                        "quantity": "1750",
                        "unit": "kg",
                        "carrier": "AndesLog",
                        "destination": "Mercado Central",
                    },
                    now - timedelta(hours=6),
                    org_pack,
                    plant,
                ),
            ],
        }

        created = 0
        for lot_ref, steps in journeys.items():
            _lot, _ = Lot.objects.get_or_create(
                tenant=tenant,
                lot_ref=lot_ref,
                defaults={
                    "product": product,
                    "variety": variety,
                    "organization": org_farm,
                    "quantity": 2400,
                    "unit": "kg",
                },
            )
            for cte_type, kdes, when, org, fac in steps:
                envelope = EventEnvelope(
                    tenant_slug=tenant.slug,
                    cte_type=cte_type,
                    occurred_at=when.isoformat(),
                    kdes=kdes,
                    outputs=(
                        ({"lot_ref": lot_ref, "qty": 1, "uom": "unit"},)
                        if cte_type in ("harvest", "packaging", "lot_creation")
                        else ()
                    ),
                    inputs=(
                        ({"lot_ref": lot_ref, "qty": 1, "uom": "unit"},)
                        if cte_type
                        not in (
                            "harvest",
                            "packaging",
                            "lot_creation",
                            "planting",
                            "irrigation",
                            "input_application",
                        )
                        else ()
                    ),
                    source={"system": "seed_demo"},
                )
                record_event(envelope, idempotency_key=f"demo:{lot_ref}:{cte_type}")
                created += 1
            # attach org/facility to the lot's latest events for nicer display
            from apps.traceability.models import Event

            if steps:
                org = steps[-1][3]
                Event.objects.filter(tenant=tenant, kdes__batch_id=lot_ref).update(organization=org)
            Event.objects.filter(
                tenant=tenant, kdes__product_lot_number=lot_ref, facility__isnull=True
            ).update(organization=org_pack, facility=plant)

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo seeded: tenant=soma-farms, journeys={list(journeys)}, event_steps={created}"
            )
        )

        self._ensure_credentials()
        self._seed_farm_console()
        self._seed_traceability_plans()
        self.stdout.write("Open: http://localhost:8000/ · /t/DEMO-LOT-001 · /t/DEMO-LOT-002")
        self.stdout.write("Farm console: http://localhost:8000/farm/ (users below)")

    def _seed_traceability_plans(self) -> None:
        """FSMA 204 traceability plans (REQ-3) for the demo farms."""
        from datetime import date

        from apps.compliance.models import TraceabilityPlan

        for name in ("Soma Farms", "Green Valley Growers"):
            org = Organization.objects.filter(name=name).first()
            if org is None:
                continue
            _plan, created = TraceabilityPlan.objects.get_or_create(
                tenant=org.tenant,
                organization=org,
                defaults={
                    "ftl_identification": "Foods on the Food Traceability List are identified at intake by "
                    "commodity (leafy greens, tomatoes, melons, sprouts, cheeses, "
                    "shellfish) and flagged on the lot record.",
                    "procedures": "All CTEs are recorded in SomaFoodTracking as hash-chained events "
                    "with KDEs linked to the traceability lot (Lot.lot_ref). Records are "
                    "retained 2 years and exported via the FDA sortable spreadsheet.",
                    "tlc_assignment_method": "Traceability lot codes are assigned at initial packing (Lot.lot_ref) "
                    "and at transformation (input_batch -> output_batch). Codes are unique "
                    "per tenant and immutable once recorded.",
                    "farm_map_description": "Field blocks with geographic coordinates are maintained in the farm "
                    "map below (directory.Facility).",
                    "poc_name": "Maria Alvarez",
                    "poc_email": "compliance@somatech.dev",
                    "poc_phone": "+1-555-0100",
                    "effective_date": date(2026, 1, 1),
                },
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"Traceability plan seeded: {name}"))

    def _seed_farm_console(self) -> None:
        """Multi-farm, multi-user demo: two farms, four users with roles, crops + activities."""
        from datetime import date

        from apps.directory.models import Facility
        from apps.farm.models import Crop, FarmMembership
        from apps.farm.services import create_crop, log_activity
        from apps.identity.models import SomaUser

        tenant = Tenant.objects.get(slug="soma-farms")

        farms = {}
        for name, kind in [
            ("Soma Farms", Organization.KIND_FARM),
            ("Green Valley Growers", Organization.KIND_FARM),
        ]:
            org, _ = Organization.objects.get_or_create(
                tenant=tenant, name=name, defaults={"kind": kind}
            )
            farms[name] = org
        fields = {}
        for org_name, field_name, code in [
            ("Soma Farms", "Block 7", "B7"),
            ("Soma Farms", "Block 3", "B3"),
            ("Green Valley Growers", "North Field", "NF1"),
        ]:
            fac, _ = Facility.objects.get_or_create(
                tenant=tenant,
                organization=farms[org_name],
                name=field_name,
                defaults={"code": code},
            )
            fields[field_name] = fac

        users = {}
        for username, role, farm_name in [
            ("maria", FarmMembership.ROLE_OWNER, "Soma Farms"),
            ("carlos", FarmMembership.ROLE_MANAGER, "Soma Farms"),
            ("ana", FarmMembership.ROLE_WORKER, "Green Valley Growers"),
            ("luis", FarmMembership.ROLE_WORKER, "Soma Farms"),
        ]:
            user, _created = SomaUser.objects.get_or_create(
                username=username,
                tenant=tenant,
                defaults={"display_name": username.title(), "role": "field_operator"},
            )
            # Demo seed contract (documented below): these users always use the
            # printed password, so set it on every run — not only on creation.
            # Otherwise re-seeded/adopted databases break the advertised login.
            user.set_password_checked("SomaFarm!2026")  # G-SEC-07 policy path
            user.save()
            users[username] = user
            FarmMembership.objects.get_or_create(
                user=user, organization=farms[farm_name], defaults={"role": role}
            )
        # multi-farm user: maria also owns Green Valley
        FarmMembership.objects.get_or_create(
            user=users["maria"],
            organization=farms["Green Valley Growers"],
            defaults={"role": FarmMembership.ROLE_OWNER},
        )

        # Two crop seasons with real activity histories (real CTE events).
        seasons = [
            {
                "org": farms["Soma Farms"],
                "facility": fields["Block 7"],
                "crop_type": "tomato",
                "variety": "Roma VF",
                "lot_ref": "FARM-TOM-001",
                "planting_date": date(2026, 8, 12),
                "user": users["carlos"],
                "activities": [
                    ("fertilize", date(2026, 9, 1), "NPK 15-15-15", "120"),
                    ("irrigate", date(2026, 9, 20), "", "", "drip", "well-3", "4500"),
                    ("fertilize", date(2026, 10, 5), "Calcium Nitrate", "80"),
                    ("spray", date(2026, 10, 18), "Bacillus thuringiensis", "25"),
                    ("harvest", date(2026, 12, 1), "", "2400"),
                ],
            },
            {
                "org": farms["Green Valley Growers"],
                "facility": fields["North Field"],
                "crop_type": "lettuce",
                "variety": "Iceberg",
                "lot_ref": "FARM-LET-001",
                "planting_date": date(2026, 10, 1),
                "user": users["maria"],
                "activity_user": users["ana"],
                "activities": [
                    ("fertilize", date(2026, 10, 15), "Urea", "60"),
                    ("irrigate", date(2026, 11, 1), "", "", "sprinkler", "river-1", "2200"),
                ],
            },
        ]
        created_crops = 0
        for season in seasons:
            if Crop.objects.filter(tenant=tenant, lot_ref=season["lot_ref"]).exists():
                continue
            crop = create_crop(
                tenant=tenant,
                user=season["user"],
                organization=season["org"],
                facility=season["facility"],
                crop_type=season["crop_type"],
                variety=season["variety"],
                lot_ref=season["lot_ref"],
                planting_date=season["planting_date"],
                quantity_planted=1000,
                unit="kg",
                area_hectares=2.5,
            )
            created_crops += 1
            activity_user = season.get("activity_user", season["user"])
            for activity in season["activities"]:
                kind, when, product, qty = activity[0], activity[1], activity[2], activity[3]
                method = activity[4] if len(activity) > 4 else ""
                water_source = activity[5] if len(activity) > 5 else ""
                water_qty = activity[6] if len(activity) > 6 else ""
                log_activity(
                    crop=crop,
                    user=activity_user,
                    kind=kind,
                    when=when,
                    product_name=product,
                    quantity=qty,
                    method=method,
                    water_source=water_source,
                    water_quantity=water_qty,
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Farm console seeded: farms={list(farms)}, users(maria/carlos/ana/luis, password SomaFarm!2026), crops={created_crops}"
            )
        )

    def _ensure_credentials(self) -> None:
        """Demo admin + machine API key (printed once — the secret is hashed at rest)."""
        from apps.identity.models import APICredential, SomaUser

        admin_password = "SomaAdmin!2026"
        admin, _created = SomaUser.objects.get_or_create(
            username="somaadmin",
            defaults={"is_staff": True, "is_superuser": True, "display_name": "Soma Admin"},
        )
        # Demo seed contract: the printed admin password must always work.
        admin.set_password_checked(admin_password)  # G-SEC-07 policy path
        admin.is_staff = True
        admin.is_superuser = True
        admin.save()
        self.stdout.write(
            self.style.SUCCESS(
                f"Django admin: http://localhost:8000/admin/  user=somaadmin  password={admin_password}"
            )
        )

        tenant = Tenant.objects.get(slug="soma-farms")
        operator, _ = SomaUser.objects.get_or_create(
            username="demo-operator", defaults={"tenant": tenant, "display_name": "Demo Operator"}
        )
        cred = APICredential.objects.filter(name="demo-capture").first()
        if cred is None:
            cred, token = APICredential.create_key(
                name="demo-capture",
                tenant=tenant,
                user=operator,
                scopes=["events:write", "lots:read", "ai:use"],
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f"API key (shown once): {token}\n"
                    "Use as:  Authorization: Bearer <key>  ·  X-Tenant: soma-farms"
                )
            )
        else:
            self.stdout.write(
                "API key 'demo-capture' already issued (secret shown at first creation)"
            )
