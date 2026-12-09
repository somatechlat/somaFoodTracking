# SPDX-License-Identifier: Apache-2.0
"""UI/UX record CRUD — Resources (browser-level console behavior).

Split from `test_ui_crud.py` by test class (REQ-QUAL-04); the `ui_world`
fixture and browser-simulation helpers live in `_shared_ui_crud`. Reality rule:
no mocks — every assertion is against real rows and real responses.
"""
from __future__ import annotations

from _shared_ui_crud import assert_hidden, field_value, login, ui_world
from django.test import Client

from apps.core.models import AuditLog

__all__ = ["ui_world"]  # re-exported: pytest fixture, bound by test signatures

# --- Resources --------------------------------------------------------------


class TestResourceCrudUi:
    def test_edit_get_renders_populated_form(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/resources?org={ui_world['org'].id}&edit={ui_world['resource'].id}"
        ).content.decode()
        assert "Editar recurso" in html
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
        assert "Editar recurso" not in html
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
