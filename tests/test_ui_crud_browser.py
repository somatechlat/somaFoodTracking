# SPDX-License-Identifier: Apache-2.0
"""UI/UX record CRUD — the full browser flow (CSRF-enforced, as a real browser
submits) (browser-level console behavior).

Split from `test_ui_crud.py` by test class (REQ-QUAL-04); the `ui_world`
fixture and browser-simulation helpers live in `_shared_ui_crud`. Reality rule:
no mocks — every assertion is against real rows and real responses.
"""
from __future__ import annotations

import re

from _shared_ui_crud import PASSWORD, ui_world
from django.test import Client

__all__ = ["ui_world"]  # re-exported: pytest fixture, bound by test signatures

# --- the full browser flow (CSRF-enforced, as a real browser submits) -------


class TestBrowserFlowCsrf:
    def test_login_edit_page_save_roundtrip(self, ui_world):
        client = Client(enforce_csrf_checks=True)
        client.get("/farm/login")
        token = client.cookies["csrftoken"].value
        res = client.post(
            "/farm/login",
            {
                "username": ui_world["owner"].username,
                "password": PASSWORD,
                "csrfmiddlewaretoken": token,
            },
        )
        assert res.status_code == 302
        html = client.get(
            f"/farm/people?org={ui_world['org'].id}&edit={ui_world['person'].id}"
        ).content.decode()
        token_match = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)
        assert token_match is not None
        form_token = token_match.group(1)
        res = client.post(
            f"/farm/people?org={ui_world['org'].id}",
            {
                "csrfmiddlewaretoken": form_token,
                "action": "person_update",
                "org": ui_world["org"].id,
                "id": ui_world["person"].id,
                "full_name": "Rosa Browser",
                "employee_code": "E1",
                "role": ui_world["person"].role_id,
                "phone": "",
                "email": "",
            },
        )
        assert res.status_code == 302
        ui_world["person"].refresh_from_db()
        assert ui_world["person"].full_name == "Rosa Browser"

    def test_post_without_csrf_token_is_rejected(self, ui_world):
        client = Client(enforce_csrf_checks=True)
        client.get("/farm/login")
        token = client.cookies["csrftoken"].value
        client.post(
            "/farm/login",
            {
                "username": ui_world["owner"].username,
                "password": PASSWORD,
                "csrfmiddlewaretoken": token,
            },
        )
        res = client.post(
            f"/farm/people?org={ui_world['org'].id}",
            {
                "action": "person_update",
                "org": ui_world["org"].id,
                "id": ui_world["person"].id,
                "full_name": "hijack",
            },
        )
        assert res.status_code == 403
