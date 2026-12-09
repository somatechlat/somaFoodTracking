# SPDX-License-Identifier: Apache-2.0
"""UI/UX record CRUD — Crops (browser-level console behavior).

Split from `test_ui_crud.py` by test class (REQ-QUAL-04); the `ui_world`
fixture and browser-simulation helpers live in `_shared_ui_crud`. Reality rule:
no mocks — every assertion is against real rows and real responses.
"""
from __future__ import annotations

from datetime import date

from _shared_ui_crud import assert_hidden, field_value, login, ui_world
from django.test import Client

from apps.core.models import AuditLog

__all__ = ["ui_world"]  # re-exported: pytest fixture, bound by test signatures

# --- Crops ------------------------------------------------------------------


class TestCropCrudUi:
    def test_list_has_edit_and_delete_controls(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(f"/farm/crops?org={ui_world['org'].id}").content.decode()
        assert f"edit={ui_world['crop'].id}" in html
        assert f"delete={ui_world['crop'].id}" in html

    def test_edit_get_renders_populated_form(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/crops?org={ui_world['org'].id}&edit={ui_world['crop'].id}"
        ).content.decode()
        assert "Editar cultivo" in html
        assert field_value(html, "id_crop_type") == "tomato"
        assert field_value(html, "id_variety") == "Roma"
        assert field_value(html, "id_planting_date") == "2026-09-01"
        assert field_value(html, "id_facility") == ui_world["parcel"].id
        assert field_value(html, "id_responsible") == ui_world["person"].id
        # lot_ref is the traceability identity — shown read-only, never editable.
        assert field_value(html, "id_lot_ref") is None
        assert "UI-1" in html
        assert_hidden(html, "action", "crop_update")
        assert_hidden(html, "id", ui_world["crop"].id)

    def test_edit_post_updates_and_audits(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/crops?org={ui_world['org'].id}",
            {
                "action": "crop_update",
                "org": ui_world["org"].id,
                "id": ui_world["crop"].id,
                "facility": ui_world["parcel"].id,
                "crop_type": "tomato",
                "variety": "Roma II",
                "lot_ref": "UI-1",
                "planting_date": "2026-09-15",
                "expected_harvest_date": "",
                "quantity_planted": "120",
                "unit": "kg",
                "area_hectares": "1.2",
                "responsible": ui_world["person"].id,
            },
        )
        assert res.status_code == 302
        ui_world["crop"].refresh_from_db()
        assert ui_world["crop"].variety == "Roma II"
        assert ui_world["crop"].planting_date == date(2026, 9, 15)
        assert AuditLog.objects.filter(action="crop_update", target=ui_world["crop"].id).exists()

    def test_delete_post_soft_deletes_with_reason_and_audits(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/crops?org={ui_world['org'].id}",
            {
                "action": "crop_delete",
                "org": ui_world["org"].id,
                "id": ui_world["crop"].id,
                "reason": "season closed early",
            },
        )
        assert res.status_code == 302
        ui_world["crop"].refresh_from_db()
        assert ui_world["crop"].is_active is False
        audit = AuditLog.objects.filter(action="crop_delete", target=ui_world["crop"].id).first()
        assert audit is not None and audit.payload.get("reason") == "season closed early"
        html = client.get(f"/farm/crops?org={ui_world['org'].id}").content.decode()
        assert f"edit={ui_world['crop'].id}" not in html

    def test_foreign_ids_invisible_and_unusable(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/crops?org={ui_world['org'].id}&edit={ui_world['foreign_crop'].id}"
        ).content.decode()
        assert "Editar cultivo" not in html
        assert field_value(html, "id_variety") is None
        res = client.post(
            f"/farm/crops?org={ui_world['org'].id}",
            {
                "action": "crop_update",
                "org": ui_world["org"].id,
                "id": ui_world["foreign_crop"].id,
                "variety": "hijack",
            },
        )
        assert res.status_code == 404
        ui_world["foreign_crop"].refresh_from_db()
        assert ui_world["foreign_crop"].variety == "Foreign"

    def test_worker_cannot_mutate(self, ui_world):
        """Newer handlers answer 403 like the Farms screen (test_farm_management)."""
        client = Client()
        login(client, ui_world["worker"].username)
        for payload in (
            {
                "action": "crop_update",
                "org": ui_world["org"].id,
                "id": ui_world["crop"].id,
                "variety": "hack",
            },
            {
                "action": "crop_delete",
                "org": ui_world["org"].id,
                "id": ui_world["crop"].id,
                "reason": "hack",
            },
        ):
            res = client.post(f"/farm/crops?org={ui_world['org'].id}", payload)
            assert res.status_code == 403
        ui_world["crop"].refresh_from_db()
        assert ui_world["crop"].is_active is True
