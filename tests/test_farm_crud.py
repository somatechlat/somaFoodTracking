# SPDX-License-Identifier: Apache-2.0
"""P0 farm CRUD + bug-fix tests.

Covers the two live bugs and the missing Update/Delete across the farm-record
registries (Sector, Facility/parcel, Personnel, Resource, Sensor):

* FIX-1 — map shape-save: the JS CSRF token must be readable from the DOM (the
  cookie is HttpOnly), and a JSON geo-save using that DOM token must succeed
  under ``enforce_csrf_checks`` while CSRF stays enforced.
* FIX-2 — ``membership_for()`` returning ``None`` must not crash (AttributeError).
* CRUD   — Update + soft-delete (with reason + audit) for every farm record,
  matrix-gated (SFT-37 §6) and org-scoped — area/sector writes are
tenant-admin-only (R-1).

Reality rule: no mocks — every assertion is against real rows and real responses.
"""
from __future__ import annotations

import json
import re

import pytest
from django.test import Client

from apps.core.models import AuditLog
from apps.directory.models import (
    Facility,
    Organization,
    Personnel,
    PersonRole,
    Resource,
    Sector,
)
from apps.farm.models import FarmMembership
from apps.farm.services import membership_for
from apps.sensors.models import Sensor, SensorType

PASSWORD = "SomaFarm!2026"


# --- fixtures ---------------------------------------------------------------


@pytest.fixture()
def world(tenant, db):
    """One farm (owner + worker) with one of every record, plus a foreign org."""
    from django.contrib.auth.hashers import make_password

    from apps.identity.models import SomaUser

    org = Organization.objects.create(tenant=tenant, name="CRUD Farm", kind="farm")
    foreign = Organization.objects.create(tenant=tenant, name="Foreign Farm", kind="farm")
    owner = SomaUser.objects.create(
        username="crud_owner", tenant=tenant, password=make_password(PASSWORD)
    )
    admin = SomaUser.objects.create(
        username="crud_admin",
        tenant=tenant,
        role=SomaUser.ROLE_TENANT_ADMIN,
        password=make_password(PASSWORD),
    )
    worker = SomaUser.objects.create(
        username="crud_worker", tenant=tenant, password=make_password(PASSWORD)
    )
    FarmMembership.objects.create(user=owner, organization=org, role="owner")
    FarmMembership.objects.create(user=worker, organization=org, role="worker")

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
        external_id="eui-crud-1",
        name="SM-1",
        sensor_type=sensor_type,
        facility=parcel,
        unit="%",
    )

    # A record in a DIFFERENT org for tenant-isolation checks.
    foreign_sector = Sector.objects.create(
        tenant=tenant, organization=foreign, name="Secret", code="S9"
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
        "foreign_sector": foreign_sector,
    }


def login(client: Client, username: str) -> None:
    res = client.post("/farm/login", {"username": username, "password": PASSWORD})
    assert res.status_code == 302


def csrf_login(client: Client, username: str) -> str:
    """Log a CSRF-enforcing client in; return the CSRF token from the login page."""
    client.get("/farm/login")
    token = client.cookies["csrftoken"].value
    res = client.post(
        "/farm/login", {"username": username, "password": PASSWORD, "csrfmiddlewaretoken": token}
    )
    assert res.status_code == 302
    return token


def dom_csrf_token(html: str) -> str:
    """The CSRF token as the (fixed) map JS reads it: meta tag, else hidden input."""
    m = re.search(r'<meta name="csrf-token" content="([^"]+)"', html)
    if m:
        return m.group(1)
    m = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)
    assert m, "no CSRF token exposed in the DOM for the map JS to read"
    return m.group(1)


# --- FIX-1: CSRF map shape-save ---------------------------------------------


class TestMapSaveCsrf:
    def test_dom_exposes_csrf_token(self, world):
        client = Client()
        login(client, world["admin"].username)
        html = client.get(f"/farm/land?org={world['org'].id}").content.decode()
        assert dom_csrf_token(html)

    def test_csrf_cookie_stays_httponly(self, world):
        """Security preserved — we fixed the JS, not the cookie setting."""
        from django.conf import settings

        assert settings.CSRF_COOKIE_HTTPONLY is True

    def test_geo_save_with_dom_token_succeeds(self, world):
        """The real bug fix: a JSON save using the DOM token must not 403."""
        client = Client(enforce_csrf_checks=True)
        csrf_login(client, world["admin"].username)
        html = client.get(f"/farm/land?org={world['org'].id}").content.decode()
        token = dom_csrf_token(html)
        res = client.post(
            f"/farm/land?org={world['org'].id}",
            data=json.dumps(
                {
                    "action": "geo_save",
                    "facility_id": world["parcel"].id,
                    "lat": -0.1805,
                    "lng": -78.4678,
                }
            ),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )
        assert res.status_code == 200, res.content
        world["parcel"].refresh_from_db()
        assert str(world["parcel"].latitude) == "-0.180500"

    def test_geo_save_without_token_is_rejected(self, world):
        client = Client(enforce_csrf_checks=True)
        csrf_login(client, world["admin"].username)
        res = client.post(
            f"/farm/land?org={world['org'].id}",
            data=json.dumps(
                {"action": "geo_save", "facility_id": world["parcel"].id, "lat": 1.0, "lng": 2.0}
            ),
            content_type="application/json",
        )
        assert res.status_code == 403


# --- FIX-2: membership None must not crash ----------------------------------


class TestMembershipGuard:
    def test_can_manage_false_for_non_member_without_crash(self, world):
        """membership_for() -> None must not raise AttributeError (FIX-2)."""
        from apps.farm.views import _can_manage

        assert membership_for(world["worker"], world["foreign"]) is None
        assert _can_manage(world["worker"], world["foreign"]) is False
        assert _can_manage(world["owner"], world["org"]) is True

    def test_mutation_by_non_member_returns_404_not_500(self, world):
        client = Client()
        login(client, world["worker"].username)
        res = client.post(
            f"/farm/land?org={world['org'].id}",
            {
                "action": "sector_create",
                "org": world["org"].id,
                "name": "X",
                "code": "X",
                "description": "",
            },
        )
        assert res.status_code == 404  # worker cannot manage


# --- CRUD: Sector -----------------------------------------------------------


class TestSectorCrud:
    def test_update(self, world):
        client = Client()
        login(client, world["admin"].username)
        res = client.post(
            f"/farm/land?org={world['org'].id}",
            {
                "action": "sector_update",
                "org": world["org"].id,
                "id": world["sector"].id,
                "name": "South Ridge",
                "code": "N2",
                "description": "renamed",
            },
        )
        assert res.status_code == 302
        world["sector"].refresh_from_db()
        assert world["sector"].name == "South Ridge"
        assert world["sector"].code == "N2"

    def test_soft_delete_records_reason_and_audit(self, world):
        client = Client()
        login(client, world["admin"].username)
        res = client.post(
            f"/farm/land?org={world['org'].id}",
            {
                "action": "sector_delete",
                "org": world["org"].id,
                "id": world["sector"].id,
                "reason": "merged into South",
            },
        )
        assert res.status_code == 302
        world["sector"].refresh_from_db()
        assert world["sector"].is_active is False
        audit = AuditLog.objects.filter(action="sector_delete", target=world["sector"].id).first()
        assert audit is not None and audit.payload.get("reason") == "merged into South"

    def test_deleted_sector_hidden_from_list(self, world):
        world["sector"].is_active = False
        world["sector"].save()
        client = Client()
        login(client, world["admin"].username)
        html = client.get(f"/farm/land?org={world['org'].id}").content.decode()
        assert "North" not in html


# --- CRUD: Facility/parcel --------------------------------------------------


class TestParcelCrud:
    def test_update(self, world):
        client = Client()
        login(client, world["admin"].username)
        res = client.post(
            f"/farm/land?org={world['org'].id}",
            {
                "action": "parcel_update",
                "org": world["org"].id,
                "id": world["parcel"].id,
                "name": "Block 2",
                "code": "B2",
                "sector": world["sector"].id,
                "area_hectares": "1.5",
                "soil_type": "loam",
                "water_source": "drip",
            },
        )
        assert res.status_code == 302
        world["parcel"].refresh_from_db()
        assert world["parcel"].name == "Block 2"
        assert world["parcel"].code == "B2"
        assert str(world["parcel"].area_hectares) == "1.5000"

    def test_soft_delete(self, world):
        client = Client()
        login(client, world["admin"].username)
        res = client.post(
            f"/farm/land?org={world['org'].id}",
            {
                "action": "parcel_delete",
                "org": world["org"].id,
                "id": world["parcel"].id,
                "reason": "sold the plot",
            },
        )
        assert res.status_code == 302
        world["parcel"].refresh_from_db()
        assert world["parcel"].is_active is False
        assert AuditLog.objects.filter(action="parcel_delete", target=world["parcel"].id).exists()


# --- CRUD: Personnel --------------------------------------------------------


class TestPersonCrud:
    def test_update(self, world):
        client = Client()
        login(client, world["owner"].username)
        res = client.post(
            f"/farm/people?org={world['org'].id}",
            {
                "action": "person_update",
                "org": world["org"].id,
                "id": world["person"].id,
                "full_name": "Rosa C.",
                "employee_code": "E2",
                "role": world["person"].role_id,
                "phone": "0991",
                "email": "rosa@example.com",
            },
        )
        assert res.status_code == 302
        world["person"].refresh_from_db()
        assert world["person"].full_name == "Rosa C."
        assert world["person"].employee_code == "E2"

    def test_soft_delete(self, world):
        client = Client()
        login(client, world["owner"].username)
        res = client.post(
            f"/farm/people?org={world['org'].id}",
            {
                "action": "person_delete",
                "org": world["org"].id,
                "id": world["person"].id,
                "reason": "left the farm",
            },
        )
        assert res.status_code == 302
        world["person"].refresh_from_db()
        assert world["person"].is_active is False
        assert AuditLog.objects.filter(action="person_delete", target=world["person"].id).exists()


# --- CRUD: Resource ---------------------------------------------------------


class TestResourceCrud:
    def test_update(self, world):
        client = Client()
        login(client, world["owner"].username)
        res = client.post(
            f"/farm/resources?org={world['org'].id}",
            {
                "action": "resource_update",
                "org": world["org"].id,
                "id": world["resource"].id,
                "name": "Tractor JD",
                "code": "T2",
                "category": "machinery",
                "status": "maintenance",
                "facility": world["parcel"].id,
                "notes": "serviced",
            },
        )
        assert res.status_code == 302
        world["resource"].refresh_from_db()
        assert world["resource"].name == "Tractor JD"
        assert world["resource"].status == "maintenance"

    def test_soft_delete(self, world):
        client = Client()
        login(client, world["owner"].username)
        res = client.post(
            f"/farm/resources?org={world['org'].id}",
            {
                "action": "resource_delete",
                "org": world["org"].id,
                "id": world["resource"].id,
                "reason": "retired",
            },
        )
        assert res.status_code == 302
        world["resource"].refresh_from_db()
        assert world["resource"].is_active is False
        assert AuditLog.objects.filter(
            action="resource_delete", target=world["resource"].id
        ).exists()


# --- CRUD: Sensor -----------------------------------------------------------


class TestSensorCrud:
    def test_update(self, world):
        client = Client()
        login(client, world["owner"].username)
        res = client.post(
            f"/farm/sensors?org={world['org'].id}",
            {
                "action": "sensor_update",
                "org": world["org"].id,
                "id": world["sensor"].id,
                "name": "SM-1 relocated",
                "facility": world["parcel"].id,
                "status": "inactive",
            },
        )
        assert res.status_code == 302
        world["sensor"].refresh_from_db()
        assert world["sensor"].name == "SM-1 relocated"
        assert world["sensor"].status == "inactive"

    def test_soft_delete(self, world):
        client = Client()
        login(client, world["owner"].username)
        res = client.post(
            f"/farm/sensors?org={world['org'].id}",
            {
                "action": "sensor_delete",
                "org": world["org"].id,
                "id": world["sensor"].id,
                "reason": "device retired",
            },
        )
        assert res.status_code == 302
        world["sensor"].refresh_from_db()
        assert world["sensor"].is_active is False
        assert AuditLog.objects.filter(action="sensor_delete", target=world["sensor"].id).exists()


# --- security: role + tenant isolation --------------------------------------


class TestCrudSecurity:
    def test_worker_cannot_update(self, world):
        client = Client()
        login(client, world["worker"].username)
        for path, action, rid in [
            ("/farm/land", "sector_update", world["sector"].id),
            ("/farm/people", "person_update", world["person"].id),
            ("/farm/resources", "resource_update", world["resource"].id),
        ]:
            res = client.post(
                f"{path}?org={world['org'].id}",
                {"action": action, "org": world["org"].id, "id": rid, "name": "hack"},
            )
            assert res.status_code == 404, (path, action, res.status_code)

    def test_cannot_update_foreign_org_record(self, world):
        """An owner of one farm cannot mutate another farm's record (tenant isolation)."""
        client = Client()
        login(client, world["admin"].username)
        res = client.post(
            f"/farm/land?org={world['org'].id}",
            {
                "action": "sector_update",
                "org": world["org"].id,
                "id": world["foreign_sector"].id,
                "name": "hijack",
            },
        )
        assert res.status_code == 404
        world["foreign_sector"].refresh_from_db()
        assert world["foreign_sector"].name == "Secret"
