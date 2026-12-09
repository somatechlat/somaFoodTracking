# SPDX-License-Identifier: Apache-2.0
"""UI/UX record CRUD — Inputs (global catalog + per-org input stock)
(browser-level console behavior).

Split from `test_ui_crud.py` by test class (REQ-QUAL-04); the `ui_world`
fixture and browser-simulation helpers live in `_shared_ui_crud`. Reality rule:
no mocks — every assertion is against real rows and real responses.
"""
from __future__ import annotations

from _shared_ui_crud import assert_hidden, field_value, login, ui_world
from django.test import Client

from apps.core.models import AuditLog
from apps.directory.models import InputStock

__all__ = ["ui_world"]  # re-exported: pytest fixture, bound by test signatures

# --- Inputs (global catalog + per-org input stock) --------------------------


class TestInputStockCrudUi:
    def test_catalog_is_labeled_global_master_data(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(f"/farm/inputs?org={ui_world['org'].id}").content.decode()
        assert "global" in html.lower()
        assert "Jadam Microbial Solution" in html

    def test_stock_listed_with_edit_delete_controls(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(f"/farm/inputs?org={ui_world['org'].id}").content.decode()
        assert f"edit={ui_world['stock'].id}" in html
        assert f"delete={ui_world['stock'].id}" in html

    def test_edit_get_renders_populated_form(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/inputs?org={ui_world['org'].id}&edit={ui_world['stock'].id}"
        ).content.decode()
        assert "Editar inventario de insumos" in html
        assert field_value(html, "id_material") == str(ui_world["material"].id)
        assert (field_value(html, "id_quantity") or "").startswith("25")
        assert field_value(html, "id_uom") == "L"
        assert_hidden(html, "action", "input_stock_update")
        assert_hidden(html, "id", ui_world["stock"].id)

    def test_edit_post_updates_and_audits(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/inputs?org={ui_world['org'].id}",
            {
                "action": "input_stock_update",
                "org": ui_world["org"].id,
                "id": ui_world["stock"].id,
                "material": ui_world["material"].id,
                "facility": ui_world["parcel"].id,
                "quantity": "40.5",
                "uom": "L",
            },
        )
        assert res.status_code == 302
        ui_world["stock"].refresh_from_db()
        assert str(ui_world["stock"].quantity) == "40.500"
        assert AuditLog.objects.filter(
            action="input_stock_update", target=ui_world["stock"].id
        ).exists()

    def test_create_post_adds_stock(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/inputs?org={ui_world['org'].id}",
            {
                "action": "input_stock_create",
                "org": ui_world["org"].id,
                "material": ui_world["material"].id,
                "facility": "",
                "quantity": "10",
                "uom": "kg",
            },
        )
        assert res.status_code == 302
        assert InputStock.objects.filter(
            organization=ui_world["org"], quantity=10, uom="kg"
        ).exists()

    def test_delete_post_soft_deletes_with_reason_and_audits(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        res = client.post(
            f"/farm/inputs?org={ui_world['org'].id}",
            {
                "action": "input_stock_delete",
                "org": ui_world["org"].id,
                "id": ui_world["stock"].id,
                "reason": "used up",
            },
        )
        assert res.status_code == 302
        ui_world["stock"].refresh_from_db()
        assert ui_world["stock"].is_active is False
        audit = AuditLog.objects.filter(
            action="input_stock_delete", target=ui_world["stock"].id
        ).first()
        assert audit is not None and audit.payload.get("reason") == "used up"

    def test_foreign_ids_invisible_and_unusable(self, ui_world):
        client = Client()
        login(client, ui_world["owner"].username)
        html = client.get(
            f"/farm/inputs?org={ui_world['org'].id}&edit={ui_world['foreign_stock'].id}"
        ).content.decode()
        assert "Editar inventario de insumos" not in html
        res = client.post(
            f"/farm/inputs?org={ui_world['org'].id}",
            {
                "action": "input_stock_update",
                "org": ui_world["org"].id,
                "id": ui_world["foreign_stock"].id,
                "quantity": "1",
                "uom": "L",
                "material": ui_world["material"].id,
            },
        )
        assert res.status_code == 404
        ui_world["foreign_stock"].refresh_from_db()
        assert str(ui_world["foreign_stock"].quantity) == "99.000"

    def test_worker_cannot_mutate(self, ui_world):
        """Newer handlers answer 403 like the Farms screen (test_farm_management)."""
        client = Client()
        login(client, ui_world["worker"].username)
        for payload in (
            {
                "action": "input_stock_create",
                "org": ui_world["org"].id,
                "material": ui_world["material"].id,
                "quantity": "1",
                "uom": "L",
            },
            {
                "action": "input_stock_delete",
                "org": ui_world["org"].id,
                "id": ui_world["stock"].id,
                "reason": "hack",
            },
        ):
            res = client.post(f"/farm/inputs?org={ui_world['org'].id}", payload)
            assert res.status_code == 403
        ui_world["stock"].refresh_from_db()
        assert ui_world["stock"].is_active is True
