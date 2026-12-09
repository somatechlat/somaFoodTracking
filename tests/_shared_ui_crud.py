# SPDX-License-Identifier: Apache-2.0
"""Shared fixture + helpers for the `test_ui_crud_*` modules (split from
`test_ui_crud.py`, REQ-QUAL-04 — one copy, no logic duplicated).

Language note (SFT-38, DEC-L35): Spanish (LatAm) is the DEFAULT UI language, so
Chrome-visible labels are asserted in Spanish ("Editar persona", …) — the exact
strings shipped in locale/es/LC_MESSAGES/django.po.

The `ui_world` fixture (one farm with one of every record, plus foreign-org and
foreign-tenant records for isolation checks) and the browser-simulation helpers
every CRUD module needs live here.
"""
from __future__ import annotations

import re
from datetime import date

import pytest
from django.test import Client

from apps.core.models import Tenant
from apps.directory.models import (
    Facility,
    InputStock,
    Organization,
    Personnel,
    PersonRole,
    Resource,
    Sector,
)
from apps.farm.models import FarmMembership
from apps.farm.services import create_crop
from apps.sensors.models import Sensor, SensorType

PASSWORD = "SomaFarm!2026"


# --- fixtures ---------------------------------------------------------------


@pytest.fixture()
def ui_world(tenant, db):
    """One farm (owner + worker) with one of every record, plus foreign-org and
    foreign-tenant records for isolation checks."""
    from django.contrib.auth.hashers import make_password

    from apps.catalog.models import InputMaterial
    from apps.identity.models import SomaUser

    org = Organization.objects.create(tenant=tenant, name="UI Farm", kind="farm")
    foreign = Organization.objects.create(tenant=tenant, name="Foreign Farm", kind="farm")
    owner = SomaUser.objects.create(
        username="ui_owner", tenant=tenant, password=make_password(PASSWORD)
    )
    worker = SomaUser.objects.create(
        username="ui_worker", tenant=tenant, password=make_password(PASSWORD)
    )
    admin = SomaUser.objects.create(
        username="ui_admin",
        tenant=tenant,
        role=SomaUser.ROLE_TENANT_ADMIN,
        password=make_password(PASSWORD),
    )
    FarmMembership.objects.create(user=owner, organization=org, role="owner")
    FarmMembership.objects.create(user=worker, organization=org, role="worker")
    FarmMembership.objects.create(user=owner, organization=foreign, role="owner")

    sector = Sector.objects.create(tenant=tenant, organization=org, name="North", code="N1")
    parcel = Facility.objects.create(
        tenant=tenant, organization=org, name="Block 1", code="B1", sector=sector
    )
    person_role = PersonRole.objects.create(code="agronomist", name="Agronomist")
    person = Personnel.objects.create(
        tenant=tenant,
        organization=org,
        full_name="Rosa Chicaiza",
        employee_code="E1",
        role=person_role,
        phone="0991111111",
        email="rosa@example.com",
    )
    resource = Resource.objects.create(
        tenant=tenant,
        organization=org,
        name="Tractor",
        code="T1",
        category="machinery",
        status="available",
        facility=parcel,
    )
    sensor_type = SensorType.objects.create(
        metric_key="soil_moisture", name="Soil moisture", unit="%"
    )
    sensor = Sensor.objects.create(
        tenant=tenant,
        organization=org,
        external_id="eui-ui-1",
        name="SM-1",
        sensor_type=sensor_type,
        facility=parcel,
        unit="%",
    )
    crop = create_crop(
        tenant=tenant,
        user=owner,
        organization=org,
        facility=parcel,
        crop_type="tomato",
        variety="Roma",
        lot_ref="UI-1",
        planting_date=date(2026, 9, 1),
        responsible=person,
    )
    material = InputMaterial.objects.create(
        code="JMS",
        name="Jadam Microbial Solution",
        system="jadam",
        role="microbial",
        materials="water, indigenous microorganisms, brown sugar",
        application="soil drench / foliar per local agronomic guidance",
        uom="L",
    )
    stock = InputStock.objects.create(
        tenant=tenant,
        organization=org,
        material=material,
        facility=parcel,
        quantity=25,
        uom="L",
    )

    # Records in the OTHER org of the same tenant (org isolation).
    foreign_sector = Sector.objects.create(
        tenant=tenant, organization=foreign, name="Secret", code="S9"
    )
    foreign_person = Personnel.objects.create(
        tenant=tenant, organization=foreign, full_name="Foreign Person", employee_code="F1"
    )
    foreign_resource = Resource.objects.create(
        tenant=tenant, organization=foreign, name="Foreign Tractor", code="FT1"
    )
    foreign_crop = create_crop(
        tenant=tenant,
        user=owner,
        organization=foreign,
        facility=Facility.objects.create(
            tenant=tenant,
            organization=foreign,
            name="Foreign Block",
            code="FB1",
            sector=foreign_sector,
        ),
        crop_type="tomato",
        variety="Foreign",
        lot_ref="UI-F1",
        planting_date=date(2026, 9, 1),
        responsible=foreign_person,
    )
    foreign_sensor = Sensor.objects.create(
        tenant=tenant,
        organization=foreign,
        external_id="eui-ui-f1",
        name="Foreign SM",
        sensor_type=sensor_type,
        unit="%",
    )
    foreign_stock = InputStock.objects.create(
        tenant=tenant, organization=foreign, material=material, quantity=99, uom="L"
    )

    # A record in a completely different TENANT (cross-tenant isolation).
    other_tenant = Tenant.objects.create(name="Other Co", slug="other-co")
    other_org = Organization.objects.create(tenant=other_tenant, name="Other Farm", kind="farm")
    other_person = Personnel.objects.create(
        tenant=other_tenant, organization=other_org, full_name="Cross Tenant", employee_code="X1"
    )

    return {
        "tenant": tenant,
        "org": org,
        "foreign": foreign,
        "owner": owner,
        "worker": worker,
        "admin": admin,
        "sector": sector,
        "parcel": parcel,
        "person": person,
        "resource": resource,
        "sensor": sensor,
        "sensor_type": sensor_type,
        "crop": crop,
        "material": material,
        "stock": stock,
        "foreign_sector": foreign_sector,
        "foreign_person": foreign_person,
        "foreign_resource": foreign_resource,
        "foreign_crop": foreign_crop,
        "foreign_sensor": foreign_sensor,
        "foreign_stock": foreign_stock,
        "other_org": other_org,
        "other_person": other_person,
    }


def login(client: Client, username: str) -> None:
    res = client.post("/farm/login", {"username": username, "password": PASSWORD})
    assert res.status_code == 302


def field_value(html: str, field_id: str) -> str | None:
    """The current value of a form control as a browser would show it."""
    m = re.search(rf'<(input|textarea)[^>]*\bid="{re.escape(field_id)}"[^>]*>', html)
    if m:
        if m.group(1) == "textarea":
            body = re.search(
                rf'<textarea[^>]*\bid="{re.escape(field_id)}"[^>]*>([^<]*)</textarea>', html
            )
            return body.group(1) if body else ""
        v = re.search(r'value="([^"]*)"', m.group(0))
        return v.group(1) if v else ""
    m = re.search(rf'<select[^>]*\bid="{re.escape(field_id)}"[^>]*>(.*?)</select>', html, re.DOTALL)
    if m:
        for opt in re.finditer(r"<option\b[^>]*>", m.group(1)):
            tag = opt.group(0)
            if re.search(r"\bselected\b", tag):
                v = re.search(r'value="([^"]*)"', tag)
                return v.group(1) if v else ""
        return None
    return None


def assert_hidden(html: str, name: str, value: str) -> None:
    assert f'<input type="hidden" name="{name}" value="{value}"' in html
