# SPDX-License-Identifier: Apache-2.0
"""Master-data-first tests (docs/22): no process without masters.

A crop cannot be created unless the farm registry exists: sector on the
parcel, people on record, and a named responsible person. The registry pages
and the real geo-save path are covered too.
"""
from __future__ import annotations

import json
from datetime import date

import pytest
from django.test import Client

from apps.directory.models import Facility, Organization, Personnel, PersonRole, Sector
from apps.farm.models import FarmMembership
from apps.farm.services import FarmPermissionError, create_crop
from tests.test_farm import login  # real console login helper


@pytest.fixture
def registry_world(tenant, db):
    from django.contrib.auth.hashers import make_password

    from apps.identity.models import SomaUser

    org = Organization.objects.create(tenant=tenant, name="Registry Farm", kind="farm")
    sector = Sector.objects.create(tenant=tenant, organization=org, name="North", code="N1")
    field = Facility.objects.create(
        tenant=tenant, organization=org, name="Block 1", code="B1", sector=sector
    )
    role = PersonRole.objects.create(code="agronomist", name="Agronomist")
    person = Personnel.objects.create(
        tenant=tenant, organization=org, full_name="Rosa Chicaiza", employee_code="EMP-1", role=role
    )
    manager = SomaUser.objects.create(
        username="reg-manager", tenant=tenant, password=make_password("SomaFarm!2026")
    )
    FarmMembership.objects.create(user=manager, organization=org, role="manager")
    admin = SomaUser.objects.create(
        username="reg-admin",
        tenant=tenant,
        role=SomaUser.ROLE_TENANT_ADMIN,
        password=make_password("SomaFarm!2026"),
    )
    return {
        "org": org,
        "sector": sector,
        "field": field,
        "person": person,
        "manager": manager,
        "admin": admin,
        "role": role,
    }


class TestMasterDataGate:
    def test_crop_without_sector_is_refused(self, registry_world, tenant):
        field = Facility.objects.create(
            tenant=tenant, organization=registry_world["org"], name="Unzoned", code="U1"
        )  # no sector
        with pytest.raises(FarmPermissionError, match="SECTOR"):
            create_crop(
                tenant=tenant,
                user=registry_world["manager"],
                organization=registry_world["org"],
                facility=field,
                crop_type="tomato",
                variety="Roma",
                lot_ref="L-NOSEC",
                planting_date=date(2026, 9, 1),
                responsible=registry_world["person"],
            )

    def test_crop_without_people_is_refused(self, registry_world, tenant):
        org2 = Organization.objects.create(tenant=tenant, name="Peopleless", kind="farm")
        sector2 = Sector.objects.create(tenant=tenant, organization=org2, name="S", code="S1")
        field2 = Facility.objects.create(
            tenant=tenant, organization=org2, name="B", code="B", sector=sector2
        )
        FarmMembership.objects.create(
            user=registry_world["manager"], organization=org2, role="manager"
        )
        with pytest.raises(FarmPermissionError, match="PEOPLE"):
            create_crop(
                tenant=tenant,
                user=registry_world["manager"],
                organization=org2,
                facility=field2,
                crop_type="tomato",
                variety="Roma",
                lot_ref="L-NOPE",
                planting_date=date(2026, 9, 1),
                responsible=registry_world["person"],
            )

    def test_crop_without_responsible_is_refused(self, registry_world, tenant):
        with pytest.raises(FarmPermissionError, match="responsible"):
            create_crop(
                tenant=tenant,
                user=registry_world["manager"],
                organization=registry_world["org"],
                facility=registry_world["field"],
                crop_type="tomato",
                variety="Roma",
                lot_ref="L-NORESP",
                planting_date=date(2026, 9, 1),
            )

    def test_responsible_from_other_farm_is_refused(self, registry_world, tenant):
        org2 = Organization.objects.create(tenant=tenant, name="Other", kind="farm")
        outsider = Personnel.objects.create(
            tenant=tenant, organization=org2, full_name="Outsider", employee_code="EMP-X"
        )
        with pytest.raises(FarmPermissionError, match="this farm"):
            create_crop(
                tenant=tenant,
                user=registry_world["manager"],
                organization=registry_world["org"],
                facility=registry_world["field"],
                crop_type="tomato",
                variety="Roma",
                lot_ref="L-OUT",
                planting_date=date(2026, 9, 1),
                responsible=outsider,
            )

    def test_full_registry_allows_crop(self, registry_world, tenant):
        crop = create_crop(
            tenant=tenant,
            user=registry_world["manager"],
            organization=registry_world["org"],
            facility=registry_world["field"],
            crop_type="tomato",
            variety="Roma",
            lot_ref="L-OK",
            planting_date=date(2026, 9, 1),
            responsible=registry_world["person"],
        )
        assert crop.responsible_id == registry_world["person"].id


class TestRegistryPages:
    def test_land_page_renders_with_real_parcels(self, registry_world):
        client = Client()
        login(client, "reg-manager")
        res = client.get(f"/farm/land?org={registry_world['org'].id}")
        assert res.status_code == 200
        assert b"Leaflet" in res.content or b"leaflet" in res.content
        assert b"Block 1" in res.content  # real registry row

    def test_people_page_renders(self, registry_world):
        client = Client()
        login(client, "reg-manager")
        res = client.get(f"/farm/people?org={registry_world['org'].id}")
        assert res.status_code == 200
        assert b"Rosa Chicaiza" in res.content

    def test_resources_page_renders(self, registry_world):
        client = Client()
        login(client, "reg-manager")
        res = client.get(f"/farm/resources?org={registry_world['org'].id}")
        assert res.status_code == 200

    def test_area_registration_is_tenant_admin_only(self, registry_world):
        """R-1 (DEC-L31): a farm manager gets an honest 404/403 on area writes."""
        client = Client()
        login(client, "reg-manager")
        res = client.post(
            "/farm/land",
            {
                "action": "sector_create",
                "org": registry_world["org"].id,
                "name": "Blocked",
                "code": "X1",
                "description": "",
            },
        )
        assert res.status_code in (403, 404)
        assert not Sector.objects.filter(code="X1").exists()

    def test_sector_and_parcel_create_posts(self, registry_world):
        client = Client()
        login(client, "reg-admin")
        org_id = registry_world["org"].id
        res = client.post(
            "/farm/land",
            {
                "action": "sector_create",
                "org": org_id,
                "name": "South",
                "code": "S1",
                "description": "",
            },
        )
        assert res.status_code == 302
        assert Sector.objects.filter(organization_id=org_id, code="S1").exists()

    def test_geo_save_stores_real_coordinates(self, registry_world):
        client = Client()
        login(client, "reg-admin")
        res = client.post(
            f"/farm/land?org={registry_world['org'].id}",
            data=json.dumps(
                {
                    "action": "geo_save",
                    "facility_id": registry_world["field"].id,
                    "lat": 0.0425,
                    "lng": -78.142,
                    "boundary": {
                        "type": "Polygon",
                        "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]],
                    },
                }
            ),
            content_type="application/json",
        )
        assert res.status_code == 200
        registry_world["field"].refresh_from_db()
        assert float(registry_world["field"].latitude) == pytest.approx(0.0425)
        assert registry_world["field"].boundary["type"] == "Polygon"

    def test_geo_save_rejects_invalid_geometry(self, registry_world):
        client = Client()
        login(client, "reg-admin")
        res = client.post(
            f"/farm/land?org={registry_world['org'].id}",
            data=json.dumps(
                {
                    "action": "geo_save",
                    "facility_id": registry_world["field"].id,
                    "boundary": {"type": "Circle"},
                }
            ),
            content_type="application/json",
        )
        assert res.status_code == 400
