# SPDX-License-Identifier: Apache-2.0
"""Form detour: create/edit referenced master data without losing your form.

Dead-end rule (user requirement): every form field that references master data
carries "Add new…" / "Edit selected…" actions. They POST the whole in-progress
form to ``/farm/farm/<org>/detour``, which stashes the typed input in the
session and sends the user to the REAL registry screen (Land & map registry,
People registry, Inputs, Sensors — never a reinvented screen). Creating or
editing the record there returns the user to the originating form with every
typed value preserved and the new record already selected.

Gate: each detour is gated by its matrix action (SFT-37 §6) — area detours are
tenant-admin-only (R-1), people/inputs/sensors detours need their manage key.
Denied detours are hidden from the form AND refused server-side.
"""
from __future__ import annotations

from urllib.parse import parse_qs, urlparse

import pytest
from django.test import Client

from apps.catalog.models import InputMaterial
from apps.core.models import AuditLog
from apps.directory.models import Facility, InputStock, Organization, Personnel, Sector
from apps.farm.models import FarmMembership
from apps.sensors.models import Sensor, SensorType

PASSWORD = "SomaFarm!2026"


def _login(client: Client, username: str) -> None:
    r = client.post("/farm/login", {"username": username, "password": PASSWORD})
    assert r.status_code == 302


@pytest.fixture()
def world(tenant, db):
    from django.contrib.auth.hashers import make_password

    from apps.identity.models import SomaUser

    owner = SomaUser.objects.create(
        username="qa_owner", tenant=tenant, password=make_password(PASSWORD)
    )
    viewer = SomaUser.objects.create(
        username="qa_viewer", tenant=tenant, password=make_password(PASSWORD)
    )
    admin = SomaUser.objects.create(
        username="qa_admin",
        tenant=tenant,
        role=SomaUser.ROLE_TENANT_ADMIN,
        password=make_password(PASSWORD),
    )
    org = Organization.objects.create(tenant=tenant, name="CADENA PEÑA", kind="farm")
    FarmMembership.objects.create(user=owner, organization=org, role="owner")
    FarmMembership.objects.create(user=viewer, organization=org, role="viewer")
    return {"tenant": tenant, "owner": owner, "viewer": viewer, "admin": admin, "org": org}


def _detour(client: Client, org, **fields) -> str:
    """Start a detour and return the redirect target (the registry screen)."""
    payload = {"detour_to": f"/farm/farm/{org.id}/crops/new", **fields}
    r = client.post(f"/farm/farm/{org.id}/detour", payload)
    assert r.status_code == 302
    return r["Location"]


def _queries(url: str) -> dict[str, str]:
    return {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}


TYPED = {
    "crop_type": "cacao",
    "variety": "Nacional",
    "lot_ref": "L-2026-01",
    "planting_date": "2026-12-01",
    "quantity_planted": "120",
    "unit": "kg",
}


@pytest.mark.django_db
class TestAreaDetour:
    def test_new_area_round_trip_preserves_input_and_selects(self, world):
        org = world["org"]
        sector = Sector.objects.create(tenant=world["tenant"], organization=org, name="North")
        client = Client()
        _login(client, "qa_admin")

        where = _detour(client, org, detour="new_area", facility="", responsible="", **TYPED)
        assert where == f"/farm/land?org={org.id}"

        # The operator now works in the REAL Land & map registry.
        r = client.post(
            "/farm/land",
            {
                "action": "parcel_create",
                "org": org.id,
                "name": "Block 1",
                "code": "B1",
                "area_type": "crop",
                "sector": sector.id,
            },
        )
        assert r.status_code == 302
        facility = Facility.objects.get(name="Block 1")
        back = r["Location"]
        assert back.startswith(f"/farm/farm/{org.id}/crops/new?")
        q = _queries(back)
        assert q["pick"] == "facility"
        assert q["picked"] == facility.id
        assert q["crop_type"] == "cacao"
        assert q["lot_ref"] == "L-2026-01"

        # Back on the crop form: typed input preserved, new record selected.
        page = client.get(back)
        assert page.status_code == 200
        html = page.content.decode()
        assert 'value="cacao"' in html
        assert 'value="L-2026-01"' in html
        assert f'value="{facility.id}" selected' in html

    def test_edit_area_round_trip(self, world):
        org = world["org"]
        sector = Sector.objects.create(tenant=world["tenant"], organization=org, name="North")
        facility = Facility.objects.create(
            tenant=world["tenant"], organization=org, name="Block 1", sector=sector
        )
        client = Client()
        _login(client, "qa_admin")

        where = _detour(
            client, org, detour="edit_area", facility=facility.id, responsible="", **TYPED
        )
        assert where == f"/farm/land?edit_parcel={facility.id}&org={org.id}"

        r = client.post(
            "/farm/land",
            {
                "action": "parcel_update",
                "org": org.id,
                "id": facility.id,
                "name": "Block 1 North",
                "area_type": "crop",
                "sector": sector.id,
            },
        )
        assert r.status_code == 302
        facility.refresh_from_db()
        assert facility.name == "Block 1 North"
        q = _queries(r["Location"])
        assert q["pick"] == "facility"
        assert q["picked"] == facility.id

    def test_edit_area_without_selection_falls_back_to_create(self, world):
        org = world["org"]
        client = Client()
        _login(client, "qa_admin")
        where = _detour(client, org, detour="edit_area", facility="", **TYPED)
        assert where == f"/farm/land?org={org.id}"

    def test_detour_back_preserves_input(self, world):
        org = world["org"]
        client = Client()
        _login(client, "qa_admin")
        _detour(client, org, detour="new_area", facility="", responsible="", **TYPED)
        r = client.get(f"/farm/farm/{org.id}/detour/back")
        assert r.status_code == 302
        q = _queries(r["Location"])
        assert r["Location"].startswith(f"/farm/farm/{org.id}/crops/new?")
        assert q["crop_type"] == "cacao"
        assert "picked" not in q


@pytest.mark.django_db
class TestPersonDetour:
    def test_new_person_round_trip(self, world):
        org = world["org"]
        client = Client()
        _login(client, "qa_owner")
        where = _detour(client, org, detour="new_person", facility="", responsible="", **TYPED)
        assert where == f"/farm/people?org={org.id}"

        r = client.post(
            "/farm/people",
            {"org": org.id, "full_name": "Maria Zambrano", "phone": "0991234567"},
        )
        assert r.status_code == 302
        person = Personnel.objects.get(full_name="Maria Zambrano")
        q = _queries(r["Location"])
        assert q["pick"] == "responsible"
        assert q["picked"] == person.id
        assert AuditLog.objects.filter(action="person_create", target=str(person.id)).exists()

        page = client.get(r["Location"])
        html = page.content.decode()
        assert f'value="{person.id}" selected' in html
        assert 'value="cacao"' in html

    def test_role_round_trip_same_screen(self, world):
        """The role combo on the People screen round-trips through its own registry."""
        org = world["org"]
        client = Client()
        _login(client, "qa_owner")
        where = _detour(client, org, detour="new_role", detour_to="/farm/people", full_name="Maria")
        assert where == f"/farm/people?org={org.id}"

        r = client.post(
            "/farm/people",
            {"action": "role_create", "org": org.id, "code": "agronomist", "name": "Agronomist"},
        )
        assert r.status_code == 302
        q = _queries(r["Location"])
        assert q["pick"] == "role"
        assert q["full_name"] == "Maria"
        page = client.get(r["Location"])
        assert 'value="Maria"' in page.content.decode()


@pytest.mark.django_db
class TestDetourGates:
    def test_viewer_cannot_detour(self, world):
        org = world["org"]
        client = Client()
        _login(client, "qa_viewer")
        r = client.post(f"/farm/farm/{org.id}/detour", {"detour": "new_area", "detour_to": "/x"})
        assert r.status_code == 404

    def test_farm_owner_cannot_area_detour(self, world):
        """R-1 server-side: hiding the button is convenience, this is the gate."""
        org = world["org"]
        client = Client()
        _login(client, "qa_owner")
        r = client.post(f"/farm/farm/{org.id}/detour", {"detour": "new_area", "detour_to": "/x"})
        assert r.status_code == 404

    def test_unknown_kind_is_404(self, world):
        org = world["org"]
        client = Client()
        _login(client, "qa_owner")
        r = client.post(
            f"/farm/farm/{org.id}/detour", {"detour": "new_universe", "detour_to": "/x"}
        )
        assert r.status_code == 404

    def test_external_target_is_404(self, world):
        org = world["org"]
        client = Client()
        _login(client, "qa_owner")
        r = client.post(
            f"/farm/farm/{org.id}/detour",
            {"detour": "new_area", "detour_to": "https://evil.example/steal"},
        )
        assert r.status_code == 404

    def test_get_is_404(self, world):
        org = world["org"]
        client = Client()
        _login(client, "qa_owner")
        assert client.get(f"/farm/farm/{org.id}/detour").status_code == 404


@pytest.mark.django_db
class TestCatalogCrud:
    def test_role_create_update_delete(self, world):
        org = world["org"]
        client = Client()
        _login(client, "qa_owner")
        r = client.post(
            "/farm/people",
            {"action": "role_create", "org": org.id, "code": "agronomist", "name": "Agronomist"},
        )
        assert r.status_code == 302
        from apps.directory.models import PersonRole

        role = PersonRole.objects.get(code="agronomist")
        assert AuditLog.objects.filter(action="role_create", target=str(role.pk)).exists()

        r = client.post(
            "/farm/people",
            {
                "action": "role_update",
                "org": org.id,
                "id": role.pk,
                "code": "agronomist",
                "name": "Chief agronomist",
            },
        )
        assert r.status_code == 302
        role.refresh_from_db()
        assert role.name == "Chief agronomist"

        r = client.post("/farm/people", {"action": "role_delete", "org": org.id, "id": role.pk})
        assert r.status_code == 302
        assert not PersonRole.objects.filter(pk=role.pk).exists()

    def test_material_create_update_and_protected_delete(self, world):
        org = world["org"]
        client = Client()
        _login(client, "qa_owner")
        payload = {
            "action": "material_create",
            "org": org.id,
            "code": "JMS",
            "name": "Jadam Microbial Solution",
            "system": "jadam",
            "role": "microbial",
            "materials": "rice, water",
            "application": "soil drench",
        }
        r = client.post("/farm/inputs", payload)
        assert r.status_code == 302
        material = InputMaterial.objects.get(code="JMS")
        assert AuditLog.objects.filter(action="material_create", target=str(material.pk)).exists()

        # Referenced by stock: the catalog entry is protected, not silently lost.
        InputStock.objects.create(
            tenant=world["tenant"], organization=org, material=material, quantity=10, uom="L"
        )
        r = client.post(
            "/farm/inputs", {"action": "material_delete", "org": org.id, "id": material.pk}
        )
        assert r.status_code == 200
        assert "cannot be removed" in r.content.decode()
        assert InputMaterial.objects.filter(pk=material.pk).exists()

        InputStock.objects.all().delete()
        r = client.post(
            "/farm/inputs", {"action": "material_delete", "org": org.id, "id": material.pk}
        )
        assert r.status_code == 302
        assert not InputMaterial.objects.filter(pk=material.pk).exists()

    def test_metric_create_update_protected_delete(self, world):
        org = world["org"]
        client = Client()
        _login(client, "qa_owner")
        r = client.post(
            "/farm/sensors",
            {
                "action": "metric_create",
                "org": org.id,
                "code": "qa-canopy-temp",
                "name": "Canopy temperature",
                "metric_key": "qa_canopy_temperature",
                "unit": "degC",
            },
        )
        assert r.status_code == 302
        metric = SensorType.objects.get(metric_key="qa_canopy_temperature")
        assert AuditLog.objects.filter(action="metric_create", target=str(metric.pk)).exists()

        Sensor.objects.create(
            tenant=world["tenant"],
            organization=org,
            external_id="eui-001",
            name="Probe 1",
            sensor_type=metric,
        )
        r = client.post(
            "/farm/sensors", {"action": "metric_delete", "org": org.id, "id": metric.pk}
        )
        assert r.status_code == 200
        assert "cannot be removed" in r.content.decode()
        assert SensorType.objects.filter(pk=metric.pk).exists()

    def test_metric_edit_detour_uses_metric_key(self, world):
        """The metric combo posts metric_key values — edit round-trips by key.

        Edits a REAL seeded catalog metric (migration 0002), not a synthetic one.
        """
        org = world["org"]
        metric = SensorType.objects.get(metric_key="soil_moisture")
        client = Client()
        _login(client, "qa_owner")
        where = _detour(client, org, detour="edit_metric", sensor_type="soil_moisture")
        assert where == f"/farm/sensors?edit_metric=soil_moisture&org={org.id}"

        r = client.post(
            "/farm/sensors",
            {
                "action": "metric_update",
                "org": org.id,
                "id": metric.pk,
                "code": metric.code,
                "name": "Soil moisture (calibrated)",
                "metric_key": "soil_moisture",
                "unit": "%",
            },
        )
        assert r.status_code == 302
        metric.refresh_from_db()
        assert metric.name == "Soil moisture (calibrated)"
        q = _queries(r["Location"])
        assert q["pick"] == "sensor_type"
        assert q["picked"] == "soil_moisture"


@pytest.mark.django_db
class TestCropFormHasNoDeadEnds:
    def test_combos_carry_add_and_edit_actions(self, world):
        org = world["org"]
        client = Client()
        _login(client, "qa_admin")
        html = client.get(f"/farm/farm/{org.id}/crops/new").content.decode()
        for action in ("new_area", "edit_area", "new_person", "edit_person"):
            assert f'value="{action}"' in html
        # The rejected inline panels are gone for good.
        assert "__add__" not in html
        assert "area-add-panel" not in html

    def test_area_detours_hidden_for_farm_owner(self, world):
        """R-1: area registration is tenant-admin-only — hidden, never shown-disabled."""
        org = world["org"]
        client = Client()
        _login(client, "qa_owner")
        html = client.get(f"/farm/farm/{org.id}/crops/new").content.decode()
        for action in ("new_area", "edit_area"):
            assert f'value="{action}"' not in html
        for action in ("new_person", "edit_person"):
            assert f'value="{action}"' in html
