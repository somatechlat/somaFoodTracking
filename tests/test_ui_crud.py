# SPDX-License-Identifier: Apache-2.0
"""UI/UX record CRUD regression tests (browser-level console behavior).

The user-reported bug: "I cannot edit the records on resources, people, crops,
inputs etc — all CRUD not working in the UI/UX". These tests pin what a real
browser sees and sends on every registry screen (People, Resources, Crops,
Inputs, Land, Sensors):

* the GET edit page renders the record's CURRENT values pre-populated in the
  form (the UI regression the user hit),
* edit POST updates the record and writes an AuditLog entry,
* delete POST soft-deletes with a reason and writes an AuditLog entry,
* workers are denied on every mutation — the P0 contract (test_farm_crud.py)
  pins 404 on the legacy registry screens, the newer crop/input-stock handlers
  answer 403 like the Farms screen (test_farm_management.py),
* foreign-tenant and foreign-org record ids are invisible (tenant isolation),
* the Crops and Inputs screens carry real edit/delete controls.

Reality rule: no mocks — every assertion is against real rows and real responses.
"""
from __future__ import annotations

import re
from datetime import date

import pytest
from django.test import Client

from apps.core.models import AuditLog, Tenant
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


# --- People -----------------------------------------------------------------


class TestPeopleCrudUi:
    def test_edit_get_renders_populated_form(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/people?org={ui_world['org'].id}&edit={ui_world['person'].id}"
        ).content.decode()
        assert "Edit person" in html
        assert field_value(html, "id_full_name") == "Rosa Chicaiza"
        assert field_value(html, "id_employee_code") == "E1"
        assert field_value(html, "id_phone") == "0991111111"
        assert field_value(html, "id_email") == "rosa@example.com"
        assert_hidden(html, "action", "person_update")
        assert_hidden(html, "id", ui_world["person"].id)

    def test_edit_post_updates_and_audits(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/people?org={ui_world['org'].id}",
            {
                "action": "person_update",
                "org": ui_world["org"].id,
                "id": ui_world["person"].id,
                "full_name": "Rosa C.",
                "employee_code": "E2",
                "role": ui_world["person"].role_id,
                "phone": "0992",
                "email": "rc@example.com",
            },
        )
        assert res.status_code == 302
        ui_world["person"].refresh_from_db()
        assert ui_world["person"].full_name == "Rosa C."
        assert ui_world["person"].email == "rc@example.com"
        assert AuditLog.objects.filter(
            action="person_update", target=ui_world["person"].id
        ).exists()

    def test_delete_post_soft_deletes_with_reason_and_audits(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/people?org={ui_world['org'].id}",
            {
                "action": "person_delete",
                "org": ui_world["org"].id,
                "id": ui_world["person"].id,
                "reason": "left the farm",
            },
        )
        assert res.status_code == 302
        ui_world["person"].refresh_from_db()
        assert ui_world["person"].is_active is False
        audit = AuditLog.objects.filter(
            action="person_delete", target=ui_world["person"].id
        ).first()
        assert audit is not None and audit.payload.get("reason") == "left the farm"

    def test_foreign_ids_invisible_and_unusable(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        for foreign_id, name in [
            (ui_world["foreign_person"].id, "Foreign Person"),
            (ui_world["other_person"].id, "Cross Tenant"),
        ]:
            html = client.get(
                f"/farm/people?org={ui_world['org'].id}&edit={foreign_id}"
            ).content.decode()
            assert "Edit person" not in html
            assert name not in html
            res = client.post(
                f"/farm/people?org={ui_world['org'].id}",
                {
                    "action": "person_update",
                    "org": ui_world["org"].id,
                    "id": foreign_id,
                    "full_name": "hijack",
                },
            )
            assert res.status_code == 404
        ui_world["other_person"].refresh_from_db()
        assert ui_world["other_person"].full_name == "Cross Tenant"

    def test_worker_cannot_mutate(self, ui_world):
        client = Client()
        login(client, ui_world["worker"].username)
        for payload in (
            {
                "action": "person_update",
                "org": ui_world["org"].id,
                "id": ui_world["person"].id,
                "full_name": "hack",
            },
            {
                "action": "person_delete",
                "org": ui_world["org"].id,
                "id": ui_world["person"].id,
                "reason": "hack",
            },
        ):
            res = client.post(f"/farm/people?org={ui_world['org'].id}", payload)
            assert res.status_code == 404  # P0 contract (test_farm_crud.py)


# --- Resources --------------------------------------------------------------


class TestResourceCrudUi:
    def test_edit_get_renders_populated_form(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/resources?org={ui_world['org'].id}&edit={ui_world['resource'].id}"
        ).content.decode()
        assert "Edit resource" in html
        assert field_value(html, "id_name") == "Tractor"
        assert field_value(html, "id_code") == "T1"
        assert_hidden(html, "action", "resource_update")
        assert_hidden(html, "id", ui_world["resource"].id)

    def test_edit_post_updates_and_audits(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/resources?org={ui_world['org'].id}",
            {
                "action": "resource_update",
                "org": ui_world["org"].id,
                "id": ui_world["resource"].id,
                "name": "Tractor JD",
                "code": "T2",
                "category": "machinery",
                "status": "maintenance",
                "facility": ui_world["parcel"].id,
                "notes": "serviced",
            },
        )
        assert res.status_code == 302
        ui_world["resource"].refresh_from_db()
        assert ui_world["resource"].name == "Tractor JD"
        assert ui_world["resource"].status == "maintenance"
        assert AuditLog.objects.filter(
            action="resource_update", target=ui_world["resource"].id
        ).exists()

    def test_delete_post_soft_deletes_with_reason_and_audits(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/resources?org={ui_world['org'].id}",
            {
                "action": "resource_delete",
                "org": ui_world["org"].id,
                "id": ui_world["resource"].id,
                "reason": "retired from service",
            },
        )
        assert res.status_code == 302
        ui_world["resource"].refresh_from_db()
        assert ui_world["resource"].is_active is False
        audit = AuditLog.objects.filter(
            action="resource_delete", target=ui_world["resource"].id
        ).first()
        assert audit is not None and audit.payload.get("reason") == "retired from service"

    def test_foreign_ids_invisible_and_unusable(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/resources?org={ui_world['org'].id}&edit={ui_world['foreign_resource'].id}"
        ).content.decode()
        assert "Edit resource" not in html
        assert "Foreign Tractor" not in html
        res = client.post(
            f"/farm/resources?org={ui_world['org'].id}",
            {
                "action": "resource_update",
                "org": ui_world["org"].id,
                "id": ui_world["foreign_resource"].id,
                "name": "hijack",
            },
        )
        assert res.status_code == 404
        ui_world["foreign_resource"].refresh_from_db()
        assert ui_world["foreign_resource"].name == "Foreign Tractor"

    def test_worker_cannot_mutate(self, ui_world):
        client = Client()
        login(client, ui_world["worker"].username)
        res = client.post(
            f"/farm/resources?org={ui_world['org'].id}",
            {
                "action": "resource_delete",
                "org": ui_world["org"].id,
                "id": ui_world["resource"].id,
                "reason": "hack",
            },
        )
        assert res.status_code == 404  # P0 contract (test_farm_crud.py)


# --- Crops ------------------------------------------------------------------


class TestCropCrudUi:
    def test_list_has_edit_and_delete_controls(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(f"/farm/crops?org={ui_world['org'].id}").content.decode()
        assert f"edit={ui_world['crop'].id}" in html
        assert f"delete={ui_world['crop'].id}" in html

    def test_edit_get_renders_populated_form(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/crops?org={ui_world['org'].id}&edit={ui_world['crop'].id}"
        ).content.decode()
        assert "Edit crop" in html
        assert field_value(html, "id_crop_type") == "tomato"
        assert field_value(html, "id_variety") == "Roma"
        assert field_value(html, "id_planting_date") == "2026-09-01"
        assert field_value(html, "id_facility") == ui_world["parcel"].id
        assert field_value(html, "id_responsible") == ui_world["person"].id
        # lot_ref is the traceability identity — shown read-only, never editable.
        assert field_value(html, "id_lot_ref") is None
        assert "UI-1" in html
        assert_hidden(html, "action", "crop_update")
        assert_hidden(html, "id", ui_world["crop"].id)

    def test_edit_post_updates_and_audits(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/crops?org={ui_world['org'].id}",
            {
                "action": "crop_update",
                "org": ui_world["org"].id,
                "id": ui_world["crop"].id,
                "facility": ui_world["parcel"].id,
                "crop_type": "tomato",
                "variety": "Roma II",
                "lot_ref": "UI-1",
                "planting_date": "2026-09-15",
                "expected_harvest_date": "",
                "quantity_planted": "120",
                "unit": "kg",
                "area_hectares": "1.2",
                "responsible": ui_world["person"].id,
            },
        )
        assert res.status_code == 302
        ui_world["crop"].refresh_from_db()
        assert ui_world["crop"].variety == "Roma II"
        assert ui_world["crop"].planting_date == date(2026, 9, 15)
        assert AuditLog.objects.filter(action="crop_update", target=ui_world["crop"].id).exists()

    def test_delete_post_soft_deletes_with_reason_and_audits(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/crops?org={ui_world['org'].id}",
            {
                "action": "crop_delete",
                "org": ui_world["org"].id,
                "id": ui_world["crop"].id,
                "reason": "season closed early",
            },
        )
        assert res.status_code == 302
        ui_world["crop"].refresh_from_db()
        assert ui_world["crop"].is_active is False
        audit = AuditLog.objects.filter(action="crop_delete", target=ui_world["crop"].id).first()
        assert audit is not None and audit.payload.get("reason") == "season closed early"
        html = client.get(f"/farm/crops?org={ui_world['org'].id}").content.decode()
        assert f"edit={ui_world['crop'].id}" not in html

    def test_foreign_ids_invisible_and_unusable(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/crops?org={ui_world['org'].id}&edit={ui_world['foreign_crop'].id}"
        ).content.decode()
        assert "Edit crop" not in html
        assert field_value(html, "id_variety") is None
        res = client.post(
            f"/farm/crops?org={ui_world['org'].id}",
            {
                "action": "crop_update",
                "org": ui_world["org"].id,
                "id": ui_world["foreign_crop"].id,
                "variety": "hijack",
            },
        )
        assert res.status_code == 404
        ui_world["foreign_crop"].refresh_from_db()
        assert ui_world["foreign_crop"].variety == "Foreign"

    def test_worker_cannot_mutate(self, ui_world):
        """Newer handlers answer 403 like the Farms screen (test_farm_management)."""
        client = Client()
        login(client, ui_world["worker"].username)
        for payload in (
            {
                "action": "crop_update",
                "org": ui_world["org"].id,
                "id": ui_world["crop"].id,
                "variety": "hack",
            },
            {
                "action": "crop_delete",
                "org": ui_world["org"].id,
                "id": ui_world["crop"].id,
                "reason": "hack",
            },
        ):
            res = client.post(f"/farm/crops?org={ui_world['org'].id}", payload)
            assert res.status_code == 403
        ui_world["crop"].refresh_from_db()
        assert ui_world["crop"].is_active is True


# --- Inputs (global catalog + per-org input stock) --------------------------


class TestInputStockCrudUi:
    def test_catalog_is_labeled_global_master_data(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(f"/farm/inputs?org={ui_world['org'].id}").content.decode()
        assert "global" in html.lower()
        assert "Jadam Microbial Solution" in html

    def test_stock_listed_with_edit_delete_controls(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(f"/farm/inputs?org={ui_world['org'].id}").content.decode()
        assert f"edit={ui_world['stock'].id}" in html
        assert f"delete={ui_world['stock'].id}" in html

    def test_edit_get_renders_populated_form(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/inputs?org={ui_world['org'].id}&edit={ui_world['stock'].id}"
        ).content.decode()
        assert "Edit input stock" in html
        assert field_value(html, "id_material") == str(ui_world["material"].id)
        assert (field_value(html, "id_quantity") or "").startswith("25")
        assert field_value(html, "id_uom") == "L"
        assert_hidden(html, "action", "input_stock_update")
        assert_hidden(html, "id", ui_world["stock"].id)

    def test_edit_post_updates_and_audits(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/inputs?org={ui_world['org'].id}",
            {
                "action": "input_stock_update",
                "org": ui_world["org"].id,
                "id": ui_world["stock"].id,
                "material": ui_world["material"].id,
                "facility": ui_world["parcel"].id,
                "quantity": "40.5",
                "uom": "L",
            },
        )
        assert res.status_code == 302
        ui_world["stock"].refresh_from_db()
        assert str(ui_world["stock"].quantity) == "40.500"
        assert AuditLog.objects.filter(
            action="input_stock_update", target=ui_world["stock"].id
        ).exists()

    def test_create_post_adds_stock(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/inputs?org={ui_world['org'].id}",
            {
                "action": "input_stock_create",
                "org": ui_world["org"].id,
                "material": ui_world["material"].id,
                "facility": "",
                "quantity": "10",
                "uom": "kg",
            },
        )
        assert res.status_code == 302
        assert InputStock.objects.filter(
            organization=ui_world["org"], quantity=10, uom="kg"
        ).exists()

    def test_delete_post_soft_deletes_with_reason_and_audits(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/inputs?org={ui_world['org'].id}",
            {
                "action": "input_stock_delete",
                "org": ui_world["org"].id,
                "id": ui_world["stock"].id,
                "reason": "used up",
            },
        )
        assert res.status_code == 302
        ui_world["stock"].refresh_from_db()
        assert ui_world["stock"].is_active is False
        audit = AuditLog.objects.filter(
            action="input_stock_delete", target=ui_world["stock"].id
        ).first()
        assert audit is not None and audit.payload.get("reason") == "used up"

    def test_foreign_ids_invisible_and_unusable(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/inputs?org={ui_world['org'].id}&edit={ui_world['foreign_stock'].id}"
        ).content.decode()
        assert "Edit input stock" not in html
        res = client.post(
            f"/farm/inputs?org={ui_world['org'].id}",
            {
                "action": "input_stock_update",
                "org": ui_world["org"].id,
                "id": ui_world["foreign_stock"].id,
                "quantity": "1",
                "uom": "L",
                "material": ui_world["material"].id,
            },
        )
        assert res.status_code == 404
        ui_world["foreign_stock"].refresh_from_db()
        assert str(ui_world["foreign_stock"].quantity) == "99.000"

    def test_worker_cannot_mutate(self, ui_world):
        """Newer handlers answer 403 like the Farms screen (test_farm_management)."""
        client = Client()
        login(client, ui_world["worker"].username)
        for payload in (
            {
                "action": "input_stock_create",
                "org": ui_world["org"].id,
                "material": ui_world["material"].id,
                "quantity": "1",
                "uom": "L",
            },
            {
                "action": "input_stock_delete",
                "org": ui_world["org"].id,
                "id": ui_world["stock"].id,
                "reason": "hack",
            },
        ):
            res = client.post(f"/farm/inputs?org={ui_world['org'].id}", payload)
            assert res.status_code == 403
        ui_world["stock"].refresh_from_db()
        assert ui_world["stock"].is_active is True


# --- Land (sectors + parcels) -----------------------------------------------


class TestLandCrudUi:
    def test_sector_edit_get_renders_populated_form(self, ui_world):
        client = Client()
        login(client, ui_world["admin"].username)
        html = client.get(
            f"/farm/land?org={ui_world['org'].id}&edit_sector={ui_world['sector'].id}"
        ).content.decode()
        assert "Edit sector" in html
        assert field_value(html, "id_sector_name") == "North"
        assert field_value(html, "id_sector_code") == "N1"
        assert_hidden(html, "action", "sector_update")
        assert_hidden(html, "id", ui_world["sector"].id)

    def test_parcel_edit_get_renders_populated_form(self, ui_world):
        client = Client()
        login(client, ui_world["admin"].username)
        html = client.get(
            f"/farm/land?org={ui_world['org'].id}&edit_parcel={ui_world['parcel'].id}"
        ).content.decode()
        assert "Edit parcel" in html
        assert field_value(html, "id_parcel_name") == "Block 1"
        assert field_value(html, "id_parcel_code") == "B1"
        assert_hidden(html, "action", "parcel_update")
        assert_hidden(html, "id", ui_world["parcel"].id)

    def test_sector_edit_and_delete(self, ui_world):
        client = Client()
        login(client, ui_world["admin"].username)
        res = client.post(
            f"/farm/land?org={ui_world['org'].id}",
            {
                "action": "sector_update",
                "org": ui_world["org"].id,
                "id": ui_world["sector"].id,
                "name": "North Ridge",
                "code": "N2",
                "description": "",
            },
        )
        assert res.status_code == 302
        ui_world["sector"].refresh_from_db()
        assert ui_world["sector"].name == "North Ridge"
        assert AuditLog.objects.filter(
            action="sector_update", target=ui_world["sector"].id
        ).exists()
        res = client.post(
            f"/farm/land?org={ui_world['org'].id}",
            {
                "action": "sector_delete",
                "org": ui_world["org"].id,
                "id": ui_world["sector"].id,
                "reason": "merged",
            },
        )
        assert res.status_code == 302
        ui_world["sector"].refresh_from_db()
        assert ui_world["sector"].is_active is False
        audit = AuditLog.objects.filter(
            action="sector_delete", target=ui_world["sector"].id
        ).first()
        assert audit is not None and audit.payload.get("reason") == "merged"

    def test_parcel_edit_and_delete(self, ui_world):
        client = Client()
        login(client, ui_world["admin"].username)
        res = client.post(
            f"/farm/land?org={ui_world['org'].id}",
            {
                "action": "parcel_update",
                "org": ui_world["org"].id,
                "id": ui_world["parcel"].id,
                "name": "Block 2",
                "code": "B2",
                "sector": ui_world["sector"].id,
                "area_hectares": "",
                "soil_type": "loam",
                "water_source": "drip",
            },
        )
        assert res.status_code == 302
        ui_world["parcel"].refresh_from_db()
        assert ui_world["parcel"].name == "Block 2"
        assert AuditLog.objects.filter(
            action="parcel_update", target=ui_world["parcel"].id
        ).exists()
        res = client.post(
            f"/farm/land?org={ui_world['org'].id}",
            {
                "action": "parcel_delete",
                "org": ui_world["org"].id,
                "id": ui_world["parcel"].id,
                "reason": "sold",
            },
        )
        assert res.status_code == 302
        ui_world["parcel"].refresh_from_db()
        assert ui_world["parcel"].is_active is False
        audit = AuditLog.objects.filter(
            action="parcel_delete", target=ui_world["parcel"].id
        ).first()
        assert audit is not None and audit.payload.get("reason") == "sold"

    def test_owner_cannot_mutate_areas(self, ui_world):
        """R-1 (DEC-L31): area writes are tenant-admin-only. The farm owner sees
        no write affordances (hidden, never shown-disabled) and the POST path is
        refused honestly — 404, existence never leaked."""
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/land?org={ui_world['org'].id}&edit_sector={ui_world['sector'].id}"
        ).content.decode()
        assert "Edit sector" not in html
        assert "New parcel" not in html
        assert 'id="draw-farm"' not in html
        res = client.post(
            f"/farm/land?org={ui_world['org'].id}",
            {
                "action": "sector_update",
                "org": ui_world["org"].id,
                "id": ui_world["sector"].id,
                "name": "North Ridge",
                "code": "N2",
                "description": "",
            },
        )
        assert res.status_code == 404

    def test_foreign_sector_invisible_and_unusable(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/land?org={ui_world['org'].id}&edit_sector={ui_world['foreign_sector'].id}"
        ).content.decode()
        assert "Edit sector" not in html
        assert "Secret" not in html
        res = client.post(
            f"/farm/land?org={ui_world['org'].id}",
            {
                "action": "sector_update",
                "org": ui_world["org"].id,
                "id": ui_world["foreign_sector"].id,
                "name": "hijack",
            },
        )
        assert res.status_code == 404

    def test_worker_cannot_mutate(self, ui_world):
        client = Client()
        login(client, ui_world["worker"].username)
        res = client.post(
            f"/farm/land?org={ui_world['org'].id}",
            {
                "action": "sector_delete",
                "org": ui_world["org"].id,
                "id": ui_world["sector"].id,
                "reason": "hack",
            },
        )
        assert res.status_code == 404  # P0 contract (test_farm_crud.py)


# --- Sensors ----------------------------------------------------------------


class TestSensorCrudUi:
    def test_edit_get_renders_populated_form(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/sensors?org={ui_world['org'].id}&edit={ui_world['sensor'].id}"
        ).content.decode()
        assert "Edit sensor" in html
        assert field_value(html, "id_name") == "SM-1"
        assert_hidden(html, "action", "sensor_update")
        assert_hidden(html, "id", ui_world["sensor"].id)

    def test_edit_post_updates_and_audits(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/sensors?org={ui_world['org'].id}",
            {
                "action": "sensor_update",
                "org": ui_world["org"].id,
                "id": ui_world["sensor"].id,
                "name": "SM-1 relocated",
                "facility": ui_world["parcel"].id,
                "status": "inactive",
            },
        )
        assert res.status_code == 302
        ui_world["sensor"].refresh_from_db()
        assert ui_world["sensor"].name == "SM-1 relocated"
        assert AuditLog.objects.filter(
            action="sensor_update", target=ui_world["sensor"].id
        ).exists()

    def test_delete_post_soft_deletes_with_reason_and_audits(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/sensors?org={ui_world['org'].id}",
            {
                "action": "sensor_delete",
                "org": ui_world["org"].id,
                "id": ui_world["sensor"].id,
                "reason": "device retired",
            },
        )
        assert res.status_code == 302
        ui_world["sensor"].refresh_from_db()
        assert ui_world["sensor"].is_active is False
        audit = AuditLog.objects.filter(
            action="sensor_delete", target=ui_world["sensor"].id
        ).first()
        assert audit is not None and audit.payload.get("reason") == "device retired"

    def test_foreign_ids_invisible_and_unusable(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/sensors?org={ui_world['org'].id}&edit={ui_world['foreign_sensor'].id}"
        ).content.decode()
        assert "Edit sensor" not in html
        assert "Foreign SM" not in html
        res = client.post(
            f"/farm/sensors?org={ui_world['org'].id}",
            {
                "action": "sensor_update",
                "org": ui_world["org"].id,
                "id": ui_world["foreign_sensor"].id,
                "name": "hijack",
            },
        )
        assert res.status_code == 404

    def test_worker_cannot_mutate(self, ui_world):
        client = Client()
        login(client, ui_world["worker"].username)
        res = client.post(
            f"/farm/sensors?org={ui_world['org'].id}",
            {
                "action": "sensor_delete",
                "org": ui_world["org"].id,
                "id": ui_world["sensor"].id,
                "reason": "hack",
            },
        )
        assert res.status_code == 404  # existing registry convention


# --- the full browser flow (CSRF-enforced, as a real browser submits) -------


class TestBrowserFlowCsrf:
    def test_login_edit_page_save_roundtrip(self, ui_world):
        client = Client(enforce_csrf_checks=True)
        client.get("/farm/login")
        token = client.cookies["csrftoken"].value
        res = client.post(
            "/farm/login",
            {
                "username": ui_world["owner"].username,
                "password": PASSWORD,
                "csrfmiddlewaretoken": token,
            },
        )
        assert res.status_code == 302
        html = client.get(
            f"/farm/people?org={ui_world['org'].id}&edit={ui_world['person'].id}"
        ).content.decode()
        token_match = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)
        assert token_match is not None
        form_token = token_match.group(1)
        res = client.post(
            f"/farm/people?org={ui_world['org'].id}",
            {
                "csrfmiddlewaretoken": form_token,
                "action": "person_update",
                "org": ui_world["org"].id,
                "id": ui_world["person"].id,
                "full_name": "Rosa Browser",
                "employee_code": "E1",
                "role": ui_world["person"].role_id,
                "phone": "",
                "email": "",
            },
        )
        assert res.status_code == 302
        ui_world["person"].refresh_from_db()
        assert ui_world["person"].full_name == "Rosa Browser"

    def test_post_without_csrf_token_is_rejected(self, ui_world):
        client = Client(enforce_csrf_checks=True)
        client.get("/farm/login")
        token = client.cookies["csrftoken"].value
        client.post(
            "/farm/login",
            {
                "username": ui_world["owner"].username,
                "password": PASSWORD,
                "csrfmiddlewaretoken": token,
            },
        )
        res = client.post(
            f"/farm/people?org={ui_world['org'].id}",
            {
                "action": "person_update",
                "org": ui_world["org"].id,
                "id": ui_world["person"].id,
                "full_name": "hijack",
            },
        )
        assert res.status_code == 403
