# SPDX-License-Identifier: Apache-2.0
"""SomaFood → Voyant connector (integration VOYANT-INT-SOMAFOOD-1.0).

SomaFood captures readings natively (apps.sensors) and syncs them to Voyant,
the analysis engine, for analytics. This client speaks Voyant's sensor
contract: register a device (binding ``farm_ref``/``section_ref``), then push
its readings in bulk. Requests are idempotent on Voyant's side (upsert), so
re-sending is safe. Fail-closed: with no URL/key configured every call raises
rather than pretending to have synced.
"""
from __future__ import annotations

import json
import logging
from urllib import error
from urllib import request as urlrequest

log = logging.getLogger(__name__)


class VoyantNotConfigured(RuntimeError):
    """No Voyant URL/key in secrets.json — sync is disabled (fail closed)."""


class VoyantError(RuntimeError):
    """Voyant rejected a request or was unreachable."""


class VoyantClient:
    """Minimal HTTP client for Voyant's ``/v1/sensors`` surface."""

    def __init__(self, base_url: str, api_key: str, timeout_s: float = 30.0):
        if not base_url or not api_key:
            raise VoyantNotConfigured(
                "Voyant is not configured — set SOMA.VOYANT {BASE_URL, API_KEY} in "
                "somafoodtracking/secrets.json to enable sensor analytics sync."
            )
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout_s = timeout_s

    @classmethod
    def from_settings(cls) -> VoyantClient:
        from django.conf import settings

        conf = settings.SOMA
        return cls(conf.get("VOYANT_BASE_URL", ""), conf.get("VOYANT_API_KEY", ""))

    def _call(self, method: str, path: str, payload: dict | None = None) -> tuple[int, dict]:
        body = json.dumps(payload).encode() if payload is not None else None
        req = urlrequest.Request(self.base_url + path, data=body, method=method)
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", f"Bearer {self.api_key}")
        try:
            with urlrequest.urlopen(req, timeout=self.timeout_s) as resp:
                raw = resp.read().decode()
                return resp.status, json.loads(raw) if raw else {}
        except error.HTTPError as exc:
            raw = exc.read().decode()
            try:
                return exc.code, json.loads(raw) if raw else {}
            except ValueError:
                return exc.code, {"detail": raw}
        except error.URLError as exc:
            raise VoyantError(f"Voyant unreachable at {self.base_url}: {exc.reason}") from exc

    def register_sensor(
        self,
        *,
        external_id: str,
        name: str,
        sensor_type: str,
        unit: str = "",
        location_lat=None,
        location_lng=None,
        farm_ref: str = "",
        section_ref: str = "",
        metadata: dict | None = None,
    ) -> dict:
        """Register a device in Voyant (binds SomaFood farm/section refs)."""
        status, data = self._call(
            "POST",
            "/v1/sensors",
            {
                "external_id": external_id,
                "name": name,
                "sensor_type": sensor_type,
                "unit": unit,
                "location_lat": location_lat,
                "location_lng": location_lng,
                "farm_ref": farm_ref,
                "section_ref": section_ref,
                "metadata": metadata or {},
            },
        )
        if status == 201:
            return data
        if status == 409:  # already registered — idempotent, fetch it
            return self.get_sensor(external_id)
        raise VoyantError(f"register {external_id} failed: {status} {data}")

    def get_sensor(self, external_id: str) -> dict:
        status, data = self._call("GET", f"/v1/sensors/{external_id}")
        if status != 200:
            raise VoyantError(f"get {external_id} failed: {status} {data}")
        return data

    def push_readings(self, readings: list[dict]) -> dict:
        """Bulk push ``[{external_id, ts, values, quality}, …]`` (idempotent)."""
        if not readings:
            return {"accepted": 0, "stored": 0}
        status, data = self._call("POST", "/v1/sensors/readings:batch", {"readings": readings})
        if status not in (200, 201):
            raise VoyantError(f"batch push failed: {status} {data}")
        return data

    def latest(self, external_id: str) -> dict:
        status, data = self._call("GET", f"/v1/sensors/{external_id}/readings/latest")
        if status != 200:
            raise VoyantError(f"latest {external_id} failed: {status} {data}")
        return data
