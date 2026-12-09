# SPDX-License-Identifier: Apache-2.0
"""SomaFarm tests — multi-farm, multi-user access + crop lifecycle to CTE events."""
from __future__ import annotations

from datetime import date

import pytest
from django.test import Client

from apps.directory.models import Facility, Organization, Personnel, PersonRole, Sector
from apps.farm.models import Crop, FarmMembership
from apps.farm.services import (
    FarmPermissionError,
    activity_counts,
    create_crop,
    log_activity,
)
from apps.traceability.models import Event, EventLot


@pytest.fixture
def farm_world(tenant, db):
    """Two farms, four users with distinct roles (all password 'SomaFarm!2026')."""
    from django.contrib.auth.hashers import make_password

    from apps.identity.models import SomaUser

    org_a = Organization.objects.create(tenant=tenant, name="Farm A", kind="farm")
    org_b = Organization.objects.create(tenant=tenant, name="Farm B", kind="farm")
    sector_a = Sector.objects.create(tenant=tenant, organization=org_a, name="North", code="N1")
    field_a = Facility.objects.create(
        tenant=tenant, organization=org_a, name="Block 1", code="B1", sector=sector_a
    )
    role = PersonRole.objects.create(code="worker", name="Worker")
    users = {}
    for username in ("owner_a", "manager_a", "worker_a", "viewer_a"):
        users[username] = SomaUser.objects.create(
            username=username, tenant=tenant, password=make_password("SomaFarm!2026")
        )
    FarmMembership.objects.create(user=users["owner_a"], organization=org_a, role="owner")
    FarmMembership.objects.create(user=users["manager_a"], organization=org_a, role="manager")
    FarmMembership.objects.create(user=users["worker_a"], organization=org_a, role="worker")
    FarmMembership.objects.create(user=users["viewer_a"], organization=org_a, role="viewer")
    FarmMembership.objects.create(user=users["owner_a"], organization=org_b, role="owner")
    responsible = Personnel.objects.create(
        tenant=tenant,
        organization=org_a,
        full_name="Responsible A",
        employee_code="EMP-A",
        role=role,
    )
    return {
        "org_a": org_a,
        "org_b": org_b,
        "field_a": field_a,
        "users": users,
        "responsible": responsible,
    }


def login(client: Client, username: str) -> None:
    """Authenticate through the real console login view."""
    res = client.post("/farm/login", {"username": username, "password": "SomaFarm!2026"})
    assert res.status_code == 302, "login should redirect to the dashboard"


class TestMultiUserAccess:
    def test_user_belongs_to_many_farms(self, farm_world):
        owner = farm_world["users"]["owner_a"]
        assert FarmMembership.objects.filter(user=owner).count() == 2

    def test_worker_cannot_create_crop(self, farm_world, tenant):
        with pytest.raises(FarmPermissionError):
            create_crop(
                tenant=tenant,
                user=farm_world["users"]["worker_a"],
                organization=farm_world["org_a"],
                facility=farm_world["field_a"],
                responsible=farm_world["responsible"],
                crop_type="tomato",
                variety="Roma",
                lot_ref="L1",
                planting_date=date(2026, 9, 1),
            )

    def test_viewer_cannot_log_activity(self, farm_world, tenant):
        crop = create_crop(
            tenant=tenant,
            user=farm_world["users"]["manager_a"],
            organization=farm_world["org_a"],
            facility=farm_world["field_a"],
            responsible=farm_world["responsible"],
            crop_type="tomato",
            variety="Roma",
            lot_ref="L2",
            planting_date=date(2026, 9, 1),
        )
        with pytest.raises(FarmPermissionError):
            log_activity(
                crop=crop,
                user=farm_world["users"]["viewer_a"],
                kind="fertilize",
                when=date(2026, 9, 20),
                product_name="NPK",
            )

    def test_non_member_sees_nothing(self, farm_world, tenant):
        from django.contrib.auth.hashers import make_password

        from apps.identity.models import SomaUser

        outsider = SomaUser.objects.create(
            username="outsider", tenant=tenant, password=make_password("SomaFarm!2026")
        )
        client = Client()
        login(client, outsider.username)
        res = client.get("/farm/")
        assert res.status_code == 200
        # es-LA is the default locale (DEC-L35): the empty state renders in Spanish
        assert "Aún no eres miembro de ninguna finca." in res.content.decode()
        assert b"not a member of any farm" not in res.content

    def test_cross_farm_isolation(self, farm_world, tenant):
        """A member of Farm B cannot see Farm A's crop pages."""
        crop = create_crop(
            tenant=tenant,
            user=farm_world["users"]["manager_a"],
            organization=farm_world["org_a"],
            facility=farm_world["field_a"],
            responsible=farm_world["responsible"],
            crop_type="tomato",
            variety="Roma",
            lot_ref="L3",
            planting_date=date(2026, 9, 1),
        )
        from django.contrib.auth.hashers import make_password

        from apps.identity.models import SomaUser

        worker_b = SomaUser.objects.create(
            username="worker_b", tenant=tenant, password=make_password("SomaFarm!2026")
        )
        FarmMembership.objects.create(
            user=worker_b, organization=farm_world["org_b"], role="worker"
        )
        client = Client()
        login(client, worker_b.username)
        assert client.get(f"/farm/crop/{crop.id}").status_code == 404


class TestCropLifecycle:
    def test_create_crop_records_planting_cte(self, farm_world, tenant):
        crop = create_crop(
            tenant=tenant,
            user=farm_world["users"]["owner_a"],
            organization=farm_world["org_a"],
            facility=farm_world["field_a"],
            responsible=farm_world["responsible"],
            crop_type="tomato",
            variety="Roma VF",
            lot_ref="TOM-9",
            planting_date=date(2026, 9, 1),
        )
        assert crop.lot is not None
        event = Event.objects.filter(tenant=tenant, cte_type="planting").first()
        assert event is not None
        assert event.kdes["crop_type"] == "tomato"
        assert event.kdes["field_id"] == "B1"

    def test_fertilize_and_irrigate_count(self, farm_world, tenant):
        crop = create_crop(
            tenant=tenant,
            user=farm_world["users"]["owner_a"],
            organization=farm_world["org_a"],
            facility=farm_world["field_a"],
            responsible=farm_world["responsible"],
            crop_type="tomato",
            variety="Roma",
            lot_ref="TOM-10",
            planting_date=date(2026, 9, 1),
        )
        worker = farm_world["users"]["worker_a"]
        log_activity(
            crop=crop,
            user=worker,
            kind="fertilize",
            when=date(2026, 9, 10),
            product_name="NPK",
            quantity="50",
        )
        log_activity(
            crop=crop,
            user=worker,
            kind="fertilize",
            when=date(2026, 10, 10),
            product_name="Urea",
            quantity="30",
        )
        log_activity(
            crop=crop,
            user=worker,
            kind="irrigate",
            when=date(2026, 9, 20),
            method="drip",
            water_source="well-1",
            water_quantity="1000",
        )
        counts = activity_counts(crop)
        assert counts == {"fertilized": 2, "sprayed": 0, "irrigated": 1, "harvested": 0}

    def test_harvest_sets_status(self, farm_world, tenant):
        crop = create_crop(
            tenant=tenant,
            user=farm_world["users"]["owner_a"],
            organization=farm_world["org_a"],
            facility=farm_world["field_a"],
            responsible=farm_world["responsible"],
            crop_type="tomato",
            variety="Roma",
            lot_ref="TOM-11",
            planting_date=date(2026, 9, 1),
        )
        log_activity(
            crop=crop,
            user=farm_world["users"]["worker_a"],
            kind="harvest",
            when=date(2026, 12, 1),
            quantity="2400",
        )
        crop.refresh_from_db()
        assert crop.status == Crop.STATUS_HARVESTED
        assert activity_counts(crop)["harvested"] == 1

    def test_activities_are_real_cte_events_in_the_chain(self, farm_world, tenant):
        crop = create_crop(
            tenant=tenant,
            user=farm_world["users"]["owner_a"],
            organization=farm_world["org_a"],
            facility=farm_world["field_a"],
            responsible=farm_world["responsible"],
            crop_type="tomato",
            variety="Roma",
            lot_ref="TOM-12",
            planting_date=date(2026, 9, 1),
        )
        log_activity(
            crop=crop,
            user=farm_world["users"]["worker_a"],
            kind="spray",
            when=date(2026, 10, 1),
            product_name="Bt",
            quantity="5",
        )
        links = EventLot.objects.filter(lot=crop.lot)
        assert links.count() >= 2  # planting + spray
        spray = Event.objects.filter(cte_type="input_application").first()
        assert spray is not None
        assert spray.kdes["input_type"] == "pesticide"
        assert spray.event_hash  # hash-chained like every other event
