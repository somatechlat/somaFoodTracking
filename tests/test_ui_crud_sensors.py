# SPDX-License-Identifier: Apache-2.0
"""UI/UX record CRUD — Sensors (browser-level console behavior).

Split from `test_ui_crud.py` by test class (REQ-QUAL-04); the `ui_world`
fixture and browser-simulation helpers live in `_shared_ui_crud`. Reality rule:
no mocks — every assertion is against real rows and real responses.
"""
from __future__ import annotations

from _shared_ui_crud import assert_hidden, field_value, login, ui_world
from django.test import Client

from apps.core.models import AuditLog

__all__ = ["ui_world"]  # re-exported: pytest fixture, bound by test signatures

# --- Sensors ----------------------------------------------------------------


class TestSensorCrudUi:
    def test_edit_get_renders_populated_form(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/sensors?org={ui_world['org'].id}&edit={ui_world['sensor'].id}"
        ).content.decode()
        assert "Editar sensor" in html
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
        assert "Editar sensor" not in html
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
