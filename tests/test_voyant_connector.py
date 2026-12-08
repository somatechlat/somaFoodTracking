# SPDX-License-Identifier: Apache-2.0
"""SomaFood → Voyant connector tests (VOYANT-INT-SOMAFOOD-1.0).

No mocks: a real threaded HTTP server records the exact requests SomaFood sends
to Voyant (URL, bearer key, JSON body), and the sync path reads real captured
SensorReading rows from the test DB.
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from apps.sensors.sync import sync_sensor_to_voyant
from apps.sensors.voyant import VoyantClient, VoyantNotConfigured


class _Recorder(BaseHTTPRequestHandler):
    received: list = []

    def log_message(self, format: str, *args: object) -> None:  # silence
        pass

    def _send(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode()
        self.received.append(
            {
                "method": "POST",
                "path": self.path,
                "authorization": self.headers.get("Authorization"),
                "body": json.loads(raw) if raw else None,
            }
        )
        if self.path.endswith("/readings:batch"):
            self._send(201, {"accepted": len(self.body_json.get("readings", []))})
        else:
            self._send(201, {"sensor": {"external_id": self.body_json.get("external_id")}})

    def do_GET(self):
        self.received.append(
            {"method": "GET", "path": self.path, "authorization": self.headers.get("Authorization")}
        )
        self._send(200, {"external_id": self.path.split("/")[-1], "sensor": {}})

    @property
    def body_json(self):
        return self.received[-1]["body"] or {}


@pytest.fixture
def voyant_server():
    _Recorder.received = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Recorder)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    thread.join(timeout=2)


@pytest.fixture
def captured(tenant, db):
    from apps.directory.models import Facility, Organization
    from apps.sensors import services as svc
    from apps.sensors.models import SensorType

    org = Organization.objects.create(tenant=tenant, name="Voyant Farm", kind="farm")
    section = Facility.objects.create(tenant=tenant, organization=org, name="Block A", code="A1")
    SensorType.objects.get(metric_key="soil_moisture")
    sensor, _ = svc.register_sensor(
        tenant=tenant,
        organization=org,
        external_id="eui-voyant-1",
        name="Voyant probe",
        sensor_type_code="soil_moisture",
        facility_id=section.id,
    )
    svc.store_reading(sensor=sensor, values={"soil_moisture": 40.0}, ts="2026-12-05T20:00:00Z")
    svc.store_reading(sensor=sensor, values={"soil_moisture": 41.0}, ts="2026-12-05T21:00:00Z")
    return {"org": org, "section": section, "sensor": sensor}


class TestVoyantClient:
    def test_unconfigured_is_fail_closed(self):
        with pytest.raises(VoyantNotConfigured):
            VoyantClient("", "")

    def test_register_binds_farm_and_section_refs(self, voyant_server, captured):
        client = VoyantClient(voyant_server, "svc-key")
        s = captured["sensor"]
        client.register_sensor(
            external_id=s.external_id,
            name=s.name,
            sensor_type="soil_moisture",
            farm_ref=s.organization_id,
            section_ref=s.facility_id,
        )
        call = _Recorder.received[0]
        assert call["path"] == "/v1/sensors"
        assert call["authorization"] == "Bearer svc-key"
        assert call["body"]["farm_ref"] == captured["org"].id
        assert call["body"]["section_ref"] == captured["section"].id

    def test_push_readings_batches_values(self, voyant_server, captured):
        client = VoyantClient(voyant_server, "svc-key")
        client.push_readings(
            [
                {
                    "external_id": "eui-voyant-1",
                    "ts": "2026-12-05T20:00:00Z",
                    "values": {"soil_moisture": 40.0},
                    "quality": "ok",
                }
            ]
        )
        call = _Recorder.received[-1]
        assert call["path"] == "/v1/sensors/readings:batch"
        assert call["body"]["readings"][0]["values"] == {"soil_moisture": 40.0}


class TestSync:
    def test_sync_pushes_grouped_readings_and_advances_watermark(self, voyant_server, captured):
        client = VoyantClient(voyant_server, "svc-key")
        sensor = captured["sensor"]
        assert sensor.voyant_synced_at is None
        sent = sync_sensor_to_voyant(sensor, client)
        assert sent == 2
        # two reading timestamps -> two batch items in one push
        batch_calls = [c for c in _Recorder.received if c["path"].endswith("/readings:batch")]
        assert batch_calls
        values = [it["values"] for c in batch_calls for it in c["body"]["readings"]]
        assert {"soil_moisture": 40.0} in values and {"soil_moisture": 41.0} in values
        sensor.refresh_from_db()
        assert sensor.voyant_synced_at is not None

    def test_resync_after_watermark_sends_nothing(self, voyant_server, captured):
        client = VoyantClient(voyant_server, "svc-key")
        sensor = captured["sensor"]
        sync_sensor_to_voyant(sensor, client)
        sent = sync_sensor_to_voyant(sensor, client)  # nothing new
        assert sent == 0

    def test_new_reading_after_sync_is_pushed(self, voyant_server, captured):
        from apps.sensors import services as svc

        client = VoyantClient(voyant_server, "svc-key")
        sensor = captured["sensor"]
        sync_sensor_to_voyant(sensor, client)
        svc.store_reading(sensor=sensor, values={"soil_moisture": 42.5}, ts="2026-12-05T22:00:00Z")
        sent = sync_sensor_to_voyant(sensor, client)
        assert sent == 1
