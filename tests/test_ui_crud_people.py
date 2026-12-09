# SPDX-License-Identifier: Apache-2.0
"""UI/UX record CRUD — People (browser-level console behavior).

Split from `test_ui_crud.py` by test class (REQ-QUAL-04); the `ui_world`
fixture and browser-simulation helpers live in `_shared_ui_crud`. Reality rule:
no mocks — every assertion is against real rows and real responses.
"""
from __future__ import annotations

from _shared_ui_crud import assert_hidden, field_value, login, ui_world
from django.test import Client

from apps.core.models import AuditLog

__all__ = ["ui_world"]  # re-exported: pytest fixture, bound by test signatures

# --- People -----------------------------------------------------------------


class TestPeopleCrudUi:
    def test_edit_get_renders_populated_form(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/people?org={ui_world['org'].id}&edit={ui_world['person'].id}"
        ).content.decode()
        assert "Editar persona" in html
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
            assert "Editar persona" not in html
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
