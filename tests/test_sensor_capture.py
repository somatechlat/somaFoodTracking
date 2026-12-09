# SPDX-License-Identifier: Apache-2.0
"""Native sensor capture tests (SomaFood device ingestion + query).

Real API round-trips: register → issue device token → push readings → query →
latest → rotate. Fail-closed auth is covered (bad device token = 401, wrong
machine scope = 403, unknown sensor = 404).
"""
from __future__ import annotations

import json

import pytest
from django.test import Client


def _cred(tenant, scopes):
    from apps.identity.models import APICredential, SomaUser

    user = SomaUser.objects.create(
        username=f"svc-{'-'.join(scopes) or 'none'}-{tenant.id}",
        tenant=tenant,
        role=SomaUser.ROLE_FIELD,
    )
    _, token = APICredential.create_key(name="sensor-test", tenant=tenant, user=user, scopes=scopes)
    return token


@pytest.fixture
def world(tenant, db):
    from apps.directory.models import Organization

    org = Organization.objects.create(tenant=tenant, name="Sensor Farm", kind="farm")
    return {
        "org": org,
        "write": _cred(tenant, ["sensors:write"]),
        "read": _cred(tenant, ["sensors:read"]),
    }


def _register(world, **overrides):
    body = {
        "external_id": "eui-0004a30b001c0530",
        "name": "Field probe",
        "sensor_type": "soil_moisture",
        "organization_id": world["org"].id,
    }
    body.update(overrides)
    res = Client().post(
        "/api/v1/sensors",
        data=json.dumps(body),
        content_type="application/json",
        HTTP_AUTHORIZATION=f"Bearer {world['write']}",
    )
    return res


class TestSensorRegistration:
    def test_register_returns_device_token_once(self, world):
        res = _register(world)
        assert res.status_code == 201
        data = res.json()
        assert data["device_token"].startswith("sft_")
        assert data["sensor"]["external_id"] == "eui-0004a30b001c0530"
        assert data["sensor"]["sensor_type"] == "soil_moisture"
        # hash-only storage
        from apps.sensors.models import Sensor

        s = Sensor.objects.get(external_id="eui-0004a30b001c0530")
        assert data["device_token"] not in s.auth_token_hash

    def test_duplicate_external_id_rejected(self, world):
        assert _register(world).status_code == 201
        assert _register(world).status_code == 422

    def test_unknown_sensor_type_rejected(self, world):
        assert _register(world, sensor_type="imaginary").status_code == 422

    def test_missing_fields_rejected(self, world):
        res = _register(world, name="")
        assert res.status_code == 422
        assert res["Content-Type"] == "application/problem+json"


class TestReadingIngest:
    def _token(self, world):
        return _register(world).json()["device_token"]

    def test_push_reading_with_device_token(self, world):
        token = self._token(world)
        res = Client().post(
            "/api/v1/sensors/eui-0004a30b001c0530/readings",
            data=json.dumps(
                {
                    "ts": "2026-12-05T21:00:00Z",
                    "values": {"soil_moisture": 42.1, "air_temperature": 21.5},
                }
            ),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == 201
        assert res.json()["count"] == 2
        from apps.sensors.models import Sensor, SensorReading

        s = Sensor.objects.get(external_id="eui-0004a30b001c0530")
        assert SensorReading.objects.filter(sensor=s).count() == 2
        assert s.last_seen_at is not None  # capture advances last_seen_at

    def test_bad_device_token_is_401(self, world):
        self._token(world)
        res = Client().post(
            "/api/v1/sensors/eui-0004a30b001c0530/readings",
            data=json.dumps({"values": {"soil_moisture": 1}}),
            content_type="application/json",
            HTTP_AUTHORIZATION="Bearer sft_wrong",
        )
        assert res.status_code == 401

    def test_unknown_sensor_is_404(self, world):
        res = Client().post(
            "/api/v1/sensors/nope/readings",
            data=json.dumps({"values": {"soil_moisture": 1}}),
            content_type="application/json",
            HTTP_AUTHORIZATION="Bearer sft_x",
        )
        assert res.status_code == 404

    def test_empty_values_rejected(self, world):
        token = self._token(world)
        res = Client().post(
            "/api/v1/sensors/eui-0004a30b001c0530/readings",
            data=json.dumps({"values": {}}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert res.status_code == 422


class TestReadingQuery:
    def _seeded(self, world):
        token = _register(world).json()["device_token"]
        for i, val in enumerate([40.0, 41.5, 43.0]):
            Client().post(
                "/api/v1/sensors/eui-0004a30b001c0530/readings",
                data=json.dumps(
                    {"ts": f"2026-12-05T21:0{i}:00Z", "values": {"soil_moisture": val}}
                ),
                content_type="application/json",
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )
        return token

    def test_query_window_newest_first(self, world):
        self._seeded(world)
        res = Client().get(
            "/api/v1/sensors/eui-0004a30b001c0530/readings?metric=soil_moisture",
            HTTP_AUTHORIZATION=f"Bearer {world['read']}",
        )
        assert res.status_code == 200
        readings = res.json()["readings"]
        assert [r["value"] for r in readings] == [43.0, 41.5, 40.0]  # newest first

    def test_latest_per_metric(self, world):
        self._seeded(world)
        res = Client().get(
            "/api/v1/sensors/eui-0004a30b001c0530/readings/latest",
            HTTP_AUTHORIZATION=f"Bearer {world['read']}",
        )
        assert res.status_code == 200
        latest = {r["metric"]: r["value"] for r in res.json()["latest"]}
        assert latest["soil_moisture"] == 43.0

    def test_read_key_cannot_register(self, world):
        res = Client().post(
            "/api/v1/sensors",
            data=json.dumps(
                {
                    "external_id": "x",
                    "name": "n",
                    "sensor_type": "soil_moisture",
                    "organization_id": world["org"].id,
                }
            ),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {world['read']}",
        )
        assert res.status_code == 403  # fail closed

    def test_rotate_token_invalidates_old(self, world):
        token = _register(world).json()["device_token"]
        res = Client().post(
            "/api/v1/sensors/eui-0004a30b001c0530/rotate-token",
            HTTP_AUTHORIZATION=f"Bearer {world['write']}",
        )
        assert res.status_code == 200
        new_token = res.json()["device_token"]
        assert new_token != token
        old_push = Client().post(
            "/api/v1/sensors/eui-0004a30b001c0530/readings",
            data=json.dumps({"values": {"soil_moisture": 1}}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert old_push.status_code == 401
        new_push = Client().post(
            "/api/v1/sensors/eui-0004a30b001c0530/readings",
            data=json.dumps({"values": {"soil_moisture": 1}}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {new_token}",
        )
        assert new_push.status_code == 201


class TestSensorConsole:
    """Sensor registry page + read modal (session console)."""

    @pytest.fixture
    def console(self, tenant, db):
        from django.contrib.auth.hashers import make_password

        from apps.directory.models import Organization
        from apps.farm.models import FarmMembership
        from apps.identity.models import SomaUser
        from tests.test_farm import login

        org = Organization.objects.create(tenant=tenant, name="Console Farm", kind="farm")
        user = SomaUser.objects.create(
            username="sensor-boss", tenant=tenant, password=make_password("SomaFarm!2026")
        )
        FarmMembership.objects.create(user=user, organization=org, role="manager")
        client = Client()
        login(client, "sensor-boss")
        return {"org": org, "client": client, "user": user}

    def test_registry_page_renders_with_labels(self, console):
        res = console["client"].get(f"/farm/sensors?org={console['org'].id}")
        assert res.status_code == 200
        content = res.content.decode()
        assert "Registro de sensores" in content
        assert "Device ID (hardware EUI)" in content  # explicit label rendered
        assert "Metric it measures" in content

    def test_register_shows_token_once(self, console):

        sensor_type = __import__(
            "apps.sensors.models", fromlist=["SensorType"]
        ).SensorType.objects.first()
        res = console["client"].post(
            f"/farm/sensors?org={console['org'].id}",
            {
                "org": console["org"].id,
                "external_id": "eui-console-1",
                "name": "Console probe",
                "sensor_type": sensor_type.metric_key,
            },
        )
        assert res.status_code == 302
        follow = console["client"].get(f"/farm/sensors?org={console['org'].id}")
        assert "shown once" in follow.content.decode().lower() or "sft_" in follow.content.decode()

    def test_read_modal_json(self, console):
        from apps.sensors import services as svc
        from apps.sensors.models import SensorType

        stype = SensorType.objects.first()
        assert stype is not None
        sensor, _token = svc.register_sensor(
            tenant=console["org"].tenant,
            organization=console["org"],
            external_id="eui-modal-1",
            name="Modal probe",
            sensor_type_code=stype.metric_key,
        )
        svc.store_reading(sensor=sensor, values={"soil_moisture": 42.0}, ts="2026-12-05T21:00:00Z")
        res = console["client"].get(f"/farm/sensors/{sensor.id}/readings")
        assert res.status_code == 200
        data = res.json()
        assert data["sensor"] == "eui-modal-1"
        assert data["readings"][0]["value"] == 42.0

    def test_land_map_shows_sensors_toggle(self, console):
        from apps.sensors import services as svc

        stype = __import__(
            "apps.sensors.models", fromlist=["SensorType"]
        ).SensorType.objects.first()
        sensor, _ = svc.register_sensor(
            tenant=console["org"].tenant,
            organization=console["org"],
            external_id="eui-map-1",
            name="Map probe",
            sensor_type_code=stype.metric_key,
            location_lat=-2.172249,
            location_lng=-79.922656,
        )
        svc.store_reading(sensor=sensor, values={"soil_moisture": 44.0}, ts="2026-12-05T21:00:00Z")
        res = console["client"].get(f"/farm/land?org={console['org'].id}")
        assert res.status_code == 200
        content = res.content.decode()
        assert "Mostrar sensores" in content
        assert "sensor-geo-data" in content
        assert "Map probe" in content  # real sensor rendered into the map layer
