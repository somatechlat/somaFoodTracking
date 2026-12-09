# SPDX-License-Identifier: Apache-2.0
"""UI/UX record CRUD — Land (sectors + parcels) (browser-level console behavior).

Split from `test_ui_crud.py` by test class (REQ-QUAL-04); the `ui_world`
fixture and browser-simulation helpers live in `_shared_ui_crud`. Reality rule:
no mocks — every assertion is against real rows and real responses.
"""
from __future__ import annotations

from _shared_ui_crud import assert_hidden, field_value, login, ui_world
from django.test import Client

from apps.core.models import AuditLog

__all__ = ["ui_world"]  # re-exported: pytest fixture, bound by test signatures

# --- Land (sectors + parcels) -----------------------------------------------


class TestLandCrudUi:
    def test_sector_edit_get_renders_populated_form(self, ui_world):
        client = Client()
        login(client, ui_world["admin"].username)
        html = client.get(
            f"/farm/land?org={ui_world['org'].id}&edit_sector={ui_world['sector'].id}"
        ).content.decode()
        assert "Editar sector" in html
        assert field_value(html, "id_sector_name") == "North"
        assert field_value(html, "id_sector_code") == "N1"
        assert_hidden(html, "action", "sector_update")
        assert_hidden(html, "id", ui_world["sector"].id)

    def test_parcel_edit_get_renders_populated_form(self, ui_world):
        client = Client()
        login(client, ui_world["admin"].username)
        html = client.get(
            f"/farm/land?org={ui_world['org'].id}&edit_parcel={ui_world['parcel'].id}"
        ).content.decode()
        assert "Editar parcela" in html
        assert field_value(html, "id_parcel_name") == "Block 1"
        assert field_value(html, "id_parcel_code") == "B1"
        assert_hidden(html, "action", "parcel_update")
        assert_hidden(html, "id", ui_world["parcel"].id)

    def test_sector_edit_and_delete(self, ui_world):
        client = Client()
        login(client, ui_world["admin"].username)
        res = client.post(
            f"/farm/land?org={ui_world['org'].id}",
            {
                "action": "sector_update",
                "org": ui_world["org"].id,
                "id": ui_world["sector"].id,
                "name": "North Ridge",
                "code": "N2",
                "description": "",
            },
        )
        assert res.status_code == 302
        ui_world["sector"].refresh_from_db()
        assert ui_world["sector"].name == "North Ridge"
        assert AuditLog.objects.filter(
            action="sector_update", target=ui_world["sector"].id
        ).exists()
        res = client.post(
            f"/farm/land?org={ui_world['org'].id}",
            {
                "action": "sector_delete",
                "org": ui_world["org"].id,
                "id": ui_world["sector"].id,
                "reason": "merged",
            },
        )
        assert res.status_code == 302
        ui_world["sector"].refresh_from_db()
        assert ui_world["sector"].is_active is False
        audit = AuditLog.objects.filter(
            action="sector_delete", target=ui_world["sector"].id
        ).first()
        assert audit is not None and audit.payload.get("reason") == "merged"

    def test_parcel_edit_and_delete(self, ui_world):
        client = Client()
        login(client, ui_world["admin"].username)
        res = client.post(
            f"/farm/land?org={ui_world['org'].id}",
            {
                "action": "parcel_update",
                "org": ui_world["org"].id,
                "id": ui_world["parcel"].id,
                "name": "Block 2",
                "code": "B2",
                "sector": ui_world["sector"].id,
                "area_hectares": "",
                "soil_type": "loam",
                "water_source": "drip",
            },
        )
        assert res.status_code == 302
        ui_world["parcel"].refresh_from_db()
        assert ui_world["parcel"].name == "Block 2"
        assert AuditLog.objects.filter(
            action="parcel_update", target=ui_world["parcel"].id
        ).exists()
        res = client.post(
            f"/farm/land?org={ui_world['org'].id}",
            {
                "action": "parcel_delete",
                "org": ui_world["org"].id,
                "id": ui_world["parcel"].id,
                "reason": "sold",
            },
        )
        assert res.status_code == 302
        ui_world["parcel"].refresh_from_db()
        assert ui_world["parcel"].is_active is False
        audit = AuditLog.objects.filter(
            action="parcel_delete", target=ui_world["parcel"].id
        ).first()
        assert audit is not None and audit.payload.get("reason") == "sold"

    def test_owner_cannot_mutate_areas(self, ui_world):
        """R-1 (DEC-L31): area writes are tenant-admin-only. The farm owner sees
        no write affordances (hidden, never shown-disabled) and the POST path is
        refused honestly — 404, existence never leaked."""
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/land?org={ui_world['org'].id}&edit_sector={ui_world['sector'].id}"
        ).content.decode()
        assert "Editar sector" not in html
        assert "Nuevo lote" not in html
        assert 'id="draw-farm"' not in html
        res = client.post(
            f"/farm/land?org={ui_world['org'].id}",
            {
                "action": "sector_update",
                "org": ui_world["org"].id,
                "id": ui_world["sector"].id,
                "name": "North Ridge",
                "code": "N2",
                "description": "",
            },
        )
        assert res.status_code == 404

    def test_foreign_sector_invisible_and_unusable(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/land?org={ui_world['org'].id}&edit_sector={ui_world['foreign_sector'].id}"
        ).content.decode()
        assert "Editar sector" not in html
        assert "Secret" not in html
        res = client.post(
            f"/farm/land?org={ui_world['org'].id}",
            {
                "action": "sector_update",
                "org": ui_world["org"].id,
                "id": ui_world["foreign_sector"].id,
                "name": "hijack",
            },
        )
        assert res.status_code == 404

    def test_worker_cannot_mutate(self, ui_world):
        client = Client()
        login(client, ui_world["worker"].username)
        res = client.post(
            f"/farm/land?org={ui_world['org'].id}",
            {
                "action": "sector_delete",
                "org": ui_world["org"].id,
                "id": ui_world["sector"].id,
                "reason": "hack",
            },
        )
        assert res.status_code == 404  # P0 contract (test_farm_crud.py)
