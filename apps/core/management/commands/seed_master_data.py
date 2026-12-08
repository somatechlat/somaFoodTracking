# SPDX-License-Identifier: Apache-2.0
"""Seed master data: role catalog (global) + demo-tenant registry fixture.

The ROLE CATALOG is global reference data. The demo rows (sectors, parcels,
people, resources) are created ONLY for the demo tenant `soma-farms` — real
farms build their own registry through the console (search place → assign
coordinates → digitize boundary). Demo parcel coordinates are real positions
in the Cayambe agricultural area, Ecuador, labelled demo.
"""
from __future__ import annotations

from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.core.models import Tenant
from apps.directory.models import (
    Facility,
    Organization,
    Personnel,
    PersonRole,
    Resource,
    Sector,
)
from apps.identity.models import SomaUser

ROLES = [
    ("farm_worker", "Farm worker", "Field operations: planting, weeding, harvest"),
    ("field_supervisor", "Field supervisor", "Leads crews, signs off field work"),
    ("agronomist", "Agronomist", "Crop planning, input programs, soil analysis"),
    ("quality_inspector", "Quality inspector", "Quality checks and compliance sampling"),
    ("logistics_coordinator", "Logistics coordinator", "Transport, dispatch, cold chain"),
    ("packhouse_operator", "Packhouse operator", "Packing, grading, labeling"),
    ("farm_manager", "Farm manager", "Overall farm operations and staffing"),
]

# Demo fixture — real positions in the Cayambe agricultural area, Ecuador.
DEMO_SECTORS = [
    ("North Sector", "SEC-N", None),
    ("South Sector", "SEC-S", None),
    ("Greenhouse Sector", "SEC-GH", None),
]
DEMO_PARCELS = [
    # (name, code, sector_code, lat, lng, area_ha, soil, water)
    ("Parcel N-1", "P-N1", "SEC-N", "0.042500", "-78.142000", "2.40", "loam", "irrigation canal"),
    (
        "Parcel N-2",
        "P-N2",
        "SEC-N",
        "0.041200",
        "-78.146100",
        "3.10",
        "clay loam",
        "irrigation canal",
    ),
    ("Parcel S-1", "P-S1", "SEC-S", "0.039800", "-78.143500", "1.85", "sandy loam", "well"),
    ("Parcel S-2", "P-S2", "SEC-S", "0.040100", "-78.147000", "2.05", "loam", "rain-fed"),
    (
        "Greenhouse Block",
        "P-GH1",
        "SEC-GH",
        "0.040700",
        "-78.144900",
        "0.35",
        "substrate",
        "drip line",
    ),
]
DEMO_PEOPLE = [
    # (username-linked or standalone, full_name, role_code, employee_code)
    ("maria", "María Flores", "farm_manager", "EMP-001"),
    ("carlos", "Carlos Vera", "field_supervisor", "EMP-002"),
    ("ana", "Ana Torres", "quality_inspector", "EMP-003"),
    ("luis", "Luis Guamán", "farm_worker", "EMP-004"),
    (None, "Rosa Chicaiza", "farm_worker", "EMP-005"),
    (None, "Pedro Ochoa", "logistics_coordinator", "EMP-006"),
]
DEMO_RESOURCES = [
    # (name, code, category, status, facility_code)
    ("Tractor Kubota M7060", "TR-01", "machinery", "available", None),
    ("Drip irrigation set A", "IR-01", "irrigation", "in_use", "P-N1"),
    ("Drip irrigation set B", "IR-02", "irrigation", "available", "P-N2"),
    ("Pickup Toyota Hilux", "VH-01", "vehicle", "available", None),
    ("Cold room 5t", "ST-01", "storage", "available", "P-GH1"),
    ("Weather station", "SN-01", "sensor", "in_use", "P-N1"),
]


class Command(BaseCommand):
    help = "Seed role catalog + demo-tenant master data (idempotent)."

    @transaction.atomic
    def handle(self, *args, **options):
        for code, name, desc in ROLES:
            _, created = PersonRole.objects.update_or_create(
                code=code, defaults={"name": name, "description": desc}
            )
            self.stdout.write(f"{'+' if created else '='} role {code}")

        tenant = Tenant.objects.filter(slug="soma-farms").first()
        if tenant is None:
            self.stdout.write("demo tenant 'soma-farms' not found — roles seeded only")
            return

        org = Organization.objects.filter(tenant=tenant, kind="farm").first()
        if org is None:
            self.stdout.write("no demo farm organization — roles seeded only")
            return

        for name, code, parent in DEMO_SECTORS:
            _, created = Sector.objects.get_or_create(
                organization=org, code=code, defaults={"tenant": tenant, "name": name}
            )
            self.stdout.write(f"{'+' if created else '='} sector {code}")

        for name, code, sec_code, lat, lng, area, soil, water in DEMO_PARCELS:
            sector = Sector.objects.get(organization=org, code=sec_code)
            _, created = Facility.objects.get_or_create(
                organization=org,
                code=code,
                defaults={
                    "tenant": tenant,
                    "name": name,
                    "sector": sector,
                    "latitude": Decimal(lat),
                    "longitude": Decimal(lng),
                    "area_hectares": Decimal(area),
                    "soil_type": soil,
                    "water_source": water,
                },
            )
            self.stdout.write(f"{'+' if created else '='} parcel {code}")

        for username, full_name, role_code, emp_code in DEMO_PEOPLE:
            role = PersonRole.objects.get(code=role_code)
            user = (
                SomaUser.objects.filter(username=username, tenant=tenant).first()
                if username
                else None
            )
            _, created = Personnel.objects.get_or_create(
                organization=org,
                employee_code=emp_code,
                defaults={"tenant": tenant, "full_name": full_name, "role": role, "user": user},
            )
            self.stdout.write(f"{'+' if created else '='} person {emp_code}")

        for name, code, category, status, fac_code in DEMO_RESOURCES:
            facility = Facility.objects.get(organization=org, code=fac_code) if fac_code else None
            _obj, created = Resource.objects.get_or_create(
                organization=org,
                code=code,
                defaults={
                    "tenant": tenant,
                    "name": name,
                    "category": category,
                    "status": status,
                    "facility": facility,
                },
            )
            self.stdout.write(f"{'+' if created else '='} resource {code}")

        self.stdout.write(
            self.style.SUCCESS(
                f"OK: {Sector.objects.filter(organization=org).count()} sectors, "
                f"{Facility.objects.filter(organization=org).count()} parcels, "
                f"{Personnel.objects.filter(organization=org).count()} people, "
                f"{Resource.objects.filter(organization=org).count()} resources"
            )
        )
