# SPDX-License-Identifier: Apache-2.0
"""Seed a demo tenant with a full farm-to-fork journey (idempotent).

Usage: `uv run python manage.py seed_demo` — then open:
  /                       landing page
  /t/DEMO-LOT-001         TrustQR journey (planting → … → delivery)
  /t/DEMO-LOT-002         second product story
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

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
            slug="soma-farms", defaults={"name": "Soma Farms", "odoo_database": "soma_demo"})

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
            tenant=tenant, name="Soma Farms", defaults={"kind": Organization.KIND_FARM})
        org_pack, _ = Organization.objects.get_or_create(
            tenant=tenant, name="Soma Processing Plant",
            defaults={"kind": Organization.KIND_PROCESSOR})
        org_retail, _ = Organization.objects.get_or_create(
            tenant=tenant, name="Mercado Central",
            defaults={"kind": Organization.KIND_RETAILER})
        block7, _ = Facility.objects.get_or_create(
            tenant=tenant, organization=org_farm, name="Block 7", defaults={"code": "B7"})
        plant, _ = Facility.objects.get_or_create(
            tenant=tenant, organization=org_pack, name="Packing Hall", defaults={"code": "PH1"})

        variety, _ = Variety.objects.get_or_create(
            tenant=tenant, name="Roma VF", crop_type="tomato")
        product, _ = ProductProfile.objects.get_or_create(
            tenant=tenant, name="Roma Tomatoes 1kg",
            defaults={"category": "fresh produce", "variety": variety})

        now = datetime.now(timezone.utc)
        journeys = {
            "DEMO-LOT-001": [
                ("planting", {"farm_location": "Soma Farms, Valley North", "crop_type": "tomato",
                              "crop_variety": "Roma VF", "field_id": "B7",
                              "planting_date": "2026-08-12"}, now - timedelta(days=110), org_farm, block7),
                ("irrigation", {"irrigation_method": "drip", "water_source": "well-3",
                                "irrigation_date": "2026-09-20", "water_quantity": "4500"},
                 now - timedelta(days=70), org_farm, block7),
                ("input_application", {"input_type": "fertilizer", "product_name": "NPK 15-15-15",
                                       "application_date": "2026-09-25", "quantity_applied": "120"},
                 now - timedelta(days=65), org_farm, block7),
                ("harvest", {"harvest_date": "2026-12-01", "harvest_quantity": "2400",
                             "batch_id": "DEMO-LOT-001", "harvest_location": "Block 7"},
                 now - timedelta(days=3), org_farm, block7),
                ("product_receiving", {"source_batch": "DEMO-LOT-001", "supplier_name": "Soma Farms",
                                       "receiving_date": "2026-12-02", "quantity_received": "2380"},
                 now - timedelta(days=2, hours=6), org_pack, plant),
                ("quality_inspection", {"inspection_date": "2026-12-02", "quality_status": "pass",
                                        "test_results": "Grade A · residue screen negative",
                                        "inspector_name": "QA Team"},
                 now - timedelta(days=2, hours=4), org_pack, plant),
                ("packaging", {"packaging_date": "2026-12-02", "packaging_type": "recyclable crate",
                               "product_lot_number": "DEMO-LOT-001", "quantity_packed": "2400"},
                 now - timedelta(days=2, hours=2), org_pack, plant),
                ("shipment_dispatch", {"shipment_id": "SHP-2026-1203", "dispatch_datetime": "2026-12-03",
                                       "dispatch_location": "Packing Hall", "batch": "DEMO-LOT-001",
                                       "quantity": "2400", "unit": "kg", "carrier": "AndesLog",
                                       "destination": "Mercado Central"},
                 now - timedelta(days=1, hours=8), org_pack, plant),
                ("delivery_confirmation", {"shipment_id": "SHP-2026-1203",
                                           "delivery_datetime": "2026-12-03",
                                           "delivery_location": "Mercado Central",
                                           "receiver_org": "Mercado Central", "batch": "DEMO-LOT-001",
                                           "quantity_delivered": "2390",
                                           "proof_of_delivery_reference": "POD-7781",
                                           "status": "accepted"},
                 now - timedelta(days=1, hours=2), org_retail, None),
            ],
            "DEMO-LOT-002": [
                ("harvest", {"harvest_date": "2026-12-02", "harvest_quantity": "1800",
                             "batch_id": "DEMO-LOT-002", "harvest_location": "Block 3"},
                 now - timedelta(days=2), org_farm, None),
                ("packaging", {"packaging_date": "2026-12-03", "packaging_type": "flow wrap",
                               "product_lot_number": "DEMO-LOT-002", "quantity_packed": "1750"},
                 now - timedelta(days=1, hours=20), org_pack, plant),
                ("shipment_dispatch", {"shipment_id": "SHP-2026-1204", "dispatch_datetime": "2026-12-04",
                                       "dispatch_location": "Packing Hall", "batch": "DEMO-LOT-002",
                                       "quantity": "1750", "unit": "kg", "carrier": "AndesLog",
                                       "destination": "Mercado Central"},
                 now - timedelta(hours=6), org_pack, plant),
            ],
        }

        created = 0
        for lot_ref, steps in journeys.items():
            lot, _ = Lot.objects.get_or_create(
                tenant=tenant, lot_ref=lot_ref,
                defaults={"product": product, "variety": variety,
                          "organization": org_farm, "quantity": 2400, "unit": "kg"})
            for cte_type, kdes, when, org, fac in steps:
                envelope = EventEnvelope(
                    tenant_slug=tenant.slug,
                    cte_type=cte_type,
                    occurred_at=when.isoformat(),
                    kdes=kdes,
                    outputs=({"lot_ref": lot_ref, "qty": 1, "uom": "unit"},)
                            if cte_type in ("harvest", "packaging", "lot_creation") else (),
                    inputs=({"lot_ref": lot_ref, "qty": 1, "uom": "unit"},)
                           if cte_type not in ("harvest", "packaging", "lot_creation",
                                               "planting", "irrigation", "input_application") else (),
                    source={"system": "seed_demo"},
                )
                record_event(envelope, idempotency_key=f"demo:{lot_ref}:{cte_type}")
                created += 1
            # attach org/facility to the lot's latest events for nicer display
            from apps.traceability.models import Event
            Event.objects.filter(tenant=tenant, kdes__batch_id=lot_ref).update(organization=org)
            Event.objects.filter(tenant=tenant, kdes__product_lot_number=lot_ref,
                                 facility__isnull=True).update(organization=org_pack, facility=plant)

        self.stdout.write(self.style.SUCCESS(
            f"Demo seeded: tenant=soma-farms, journeys={list(journeys)}, event_steps={created}"))

        self._ensure_credentials()
        self.stdout.write("Open: http://localhost:8000/ · /t/DEMO-LOT-001 · /t/DEMO-LOT-002")

    def _ensure_credentials(self) -> None:
        """Demo admin + machine API key (printed once — the secret is hashed at rest)."""
        from django.contrib.auth import get_user_model
        from django.contrib.auth.hashers import make_password

        from apps.identity.models import APICredential

        User = get_user_model()
        admin_password = "SomaAdmin!2026"
        admin, created = User.objects.get_or_create(
            username="somaadmin",
            defaults={"is_staff": True, "is_superuser": True, "display_name": "Soma Admin"})
        if created:
            admin.password = make_password(admin_password)
            admin.save()
        self.stdout.write(self.style.SUCCESS(
            f"Django admin: http://localhost:8000/admin/  user=somaadmin  password={admin_password}"))

        tenant = Tenant.objects.get(slug="soma-farms")
        operator, _ = User.objects.get_or_create(
            username="demo-operator", defaults={"tenant": tenant, "display_name": "Demo Operator"})
        cred = APICredential.objects.filter(name="demo-capture").first()
        if cred is None:
            cred, token = APICredential.create_key(
                name="demo-capture", tenant=tenant, user=operator,
                scopes=["events:write", "lots:read", "ai:use"])
            self.stdout.write(self.style.SUCCESS(
                f"API key (shown once): {token}\n"
                "Use as:  Authorization: Bearer <key>  ·  X-Tenant: soma-farms"))
        else:
            self.stdout.write("API key 'demo-capture' already issued (secret shown at first creation)")
