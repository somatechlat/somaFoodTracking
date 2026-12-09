# SPDX-License-Identifier: Apache-2.0
"""Typed, colour-coded farm areas (P1 — MAP-1..4, FR-SFT-112/113).

* MAP-1 — the AreaType catalog: exactly the ten confirmed area types, each with
  a distinct map colour and an icon.
* MAP-2 — ``Facility.area_type``: every parcel is typed; default ``crop``;
  unknown types are rejected.
* MAP-3 — one map: the land page colours every drawn shape by its area type and
  renders the legend/filter from the same catalog (single source of truth).
* MAP-4 — geometry save computes the area from the real drawn geometry.

Reality rule: no mocks — assertions are against the real catalog, real rows and
real rendered pages.
"""
from __future__ import annotations

import json
import re
from typing import cast

import pytest
from django.core.exceptions import ValidationError
from django.db import models
from django.test import Client

from apps.directory.area_types import AREA_TYPES, area_type_info
from apps.directory.models import Facility, Organization, Sector
from apps.farm.models import FarmMembership

PASSWORD = "SomaFarm!2026"

CONFIRMED_CODES = (
    "crop",
    "greenhouse",
    "barn",
    "livestock_pasture",
    "input_production",
    "processing_plant",
    "post_harvest",
    "storage",
    "water",
    "infrastructure",
)

HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")


# --- MAP-1: catalog --------------------------------------------------------


class TestAreaTypeCatalog:
    def test_catalog_has_the_ten_confirmed_types(self):
        assert tuple(t.code for t in AREA_TYPES) == CONFIRMED_CODES

    def test_map_colors_are_unique_valid_hex(self):
        colors = [t.color for t in AREA_TYPES]
        assert all(HEX_COLOR.match(c) for c in colors)
        assert len(set(colors)) == len(colors)

    def test_every_type_has_label_and_icon(self):
        for t in AREA_TYPES:
            assert t.label and t.icon

    def test_facility_choices_come_from_the_catalog(self):
        field = cast(models.CharField, Facility._meta.get_field("area_type"))
        choices = [c[0] for c in (field.choices or [])]
        assert choices == list(CONFIRMED_CODES)

    def test_area_type_info_lookup(self):
        assert area_type_info("greenhouse").color == "#00897B"
        with pytest.raises(KeyError):
            area_type_info("moon_base")


# --- MAP-2: Facility.area_type ---------------------------------------------


@pytest.mark.django_db
class TestFacilityAreaType:
    def test_defaults_to_crop(self, tenant):
        org = Organization.objects.create(tenant=tenant, name="Typed Farm", kind="farm")
        p = Facility.objects.create(tenant=tenant, organization=org, name="Block", code="B")
        assert p.area_type == "crop"

    def test_accepts_every_catalog_type(self, tenant):
        org = Organization.objects.create(tenant=tenant, name="Typed Farm", kind="farm")
        for code in CONFIRMED_CODES:
            p = Facility.objects.create(
                tenant=tenant, organization=org, name=f"P-{code}", area_type=code
            )
            p.full_clean()  # must not raise
            assert p.area_type == code

    def test_rejects_unknown_type(self, tenant):
        org = Organization.objects.create(tenant=tenant, name="Typed Farm", kind="farm")
        p = Facility.objects.create(tenant=tenant, organization=org, name="P", area_type="crop")
        p.area_type = "moon_base"
        with pytest.raises(ValidationError):
            p.full_clean()


# --- fixtures ---------------------------------------------------------------


@pytest.fixture()
def world(tenant, db):
    """One farm (owner) with one parcel per interesting type, one foreign org."""
    from django.contrib.auth.hashers import make_password

    from apps.identity.models import SomaUser

    org = Organization.objects.create(tenant=tenant, name="Typed Map Farm", kind="farm")
    owner = SomaUser.objects.create(
        username="typed_owner", tenant=tenant, password=make_password(PASSWORD)
    )
    FarmMembership.objects.create(user=owner, organization=org, role="owner")
    SomaUser.objects.create(
        username="typed_admin",
        tenant=tenant,
        role=SomaUser.ROLE_TENANT_ADMIN,
        password=make_password(PASSWORD),
    )
    sector = Sector.objects.create(tenant=tenant, organization=org, name="North", code="N1")
    for name, code, atype in (
        ("Field", "F1", "crop"),
        ("Glass", "G1", "greenhouse"),
        ("Barn", "B1", "barn"),
        ("Pond", "P1", "water"),
    ):
        Facility.objects.create(
            tenant=tenant,
            organization=org,
            name=name,
            code=code,
            sector=sector,
            area_type=atype,
            boundary={
                "type": "Polygon",
                "coordinates": [[[-78.5, -0.5], [-78.49, -0.5], [-78.49, -0.49], [-78.5, -0.5]]],
            },
        )
    Facility.objects.create(tenant=tenant, organization=org, name="Old Shed", area_type="crop")
    return {"org": org, "owner": owner, "sector": sector}


def _login(client: Client, username: str) -> None:
    r = client.post("/farm/login", {"username": username, "password": PASSWORD})
    assert r.status_code == 302


def _json_block(page: str, block_id: str):
    m = re.search(
        rf'<script id="{re.escape(block_id)}" type="application/json">(.*?)</script>',
        page,
        re.DOTALL,
    )
    assert m, f"json block #{block_id} not rendered"
    return json.loads(m.group(1))


# --- MAP-3 + MAP-4: the one map --------------------------------------------


@pytest.mark.django_db
class TestLandMapTypedAreas:
    def test_parcel_payload_carries_type_label_and_catalog_color(self, world, db):
        client = Client()
        _login(client, "typed_owner")
        r = client.get(f"/farm/land?org={world['org'].id}")
        assert r.status_code == 200
        page = r.content.decode()
        parcels = _json_block(page, "geo-data")
        by_name = {p["name"]: p for p in parcels}
        assert by_name["Glass"]["area_type"] == "greenhouse"
        assert by_name["Glass"]["color"] == area_type_info("greenhouse").color
        assert by_name["Glass"]["type_label"] == area_type_info("greenhouse").label
        assert by_name["Barn"]["color"] == area_type_info("barn").color
        assert by_name["Pond"]["color"] == area_type_info("water").color

    def test_legend_lists_the_types_present(self, world, db):
        client = Client()
        _login(client, "typed_owner")
        page = client.get(f"/farm/land?org={world['org'].id}").content.decode()
        legend = _json_block(page, "area-legend-data")
        codes = [e["code"] for e in legend]
        assert set(codes) == {"crop", "greenhouse", "barn", "water"}
        for entry in legend:
            assert entry["color"] == area_type_info(entry["code"]).color

    def test_parcel_form_offers_the_type_picker(self, world, db):
        client = Client()
        _login(client, "typed_admin")
        page = client.get(f"/farm/land?org={world['org'].id}").content.decode()
        for code in CONFIRMED_CODES:
            assert f'value="{code}"' in page

    def test_parcel_create_accepts_area_type(self, world, db):
        client = Client()
        _login(client, "typed_admin")
        r = client.post(
            f"/farm/land?org={world['org'].id}",
            {
                "action": "parcel_create",
                "name": "Pack House",
                "code": "PH1",
                "sector": world["sector"].id,
                "area_type": "post_harvest",
                "soil_type": "",
                "water_source": "",
            },
        )
        assert r.status_code == 302
        p = Facility.objects.get(organization=world["org"], name="Pack House")
        assert p.area_type == "post_harvest"

    def test_area_write_tools_are_hidden_from_farm_owners(self, world, db):
        """R-1 UI honesty (DEC-L31): map write affordances are hidden — never
        shown-disabled — for principals without tenant.area.edit.

        Labels asserted in Spanish (SFT-38/DEC-L35 default language): the `not in`
        checks pin that the *rendered* labels are absent, not just the English.
        """
        client = Client()
        _login(client, "typed_owner")
        page = client.get(f"/farm/land?org={world['org'].id}").content.decode()
        assert 'id="draw-farm"' not in page
        assert 'id="save-geo"' not in page
        assert "Nuevo lote" not in page
        assert "Agregar sector" not in page

    def test_area_write_tools_render_for_tenant_admin(self, world, db):
        client = Client()
        _login(client, "typed_admin")
        page = client.get(f"/farm/land?org={world['org'].id}").content.decode()
        assert 'id="draw-farm"' in page
        assert 'id="save-geo"' in page
        assert "Nuevo lote" in page
        assert "Agregar sector" in page

    def test_parcel_update_changes_area_type(self, world, db):
        client = Client()
        _login(client, "typed_admin")
        parcel = Facility.objects.get(organization=world["org"], name="Field")
        r = client.post(
            f"/farm/land?org={world['org'].id}",
            {
                "action": "parcel_update",
                "id": parcel.id,
                "name": "Field",
                "code": "F1",
                "sector": world["sector"].id,
                "area_type": "greenhouse",
                "soil_type": "",
                "water_source": "",
            },
        )
        assert r.status_code == 302
        parcel.refresh_from_db()
        assert parcel.area_type == "greenhouse"

    def test_map_supports_draw_edit_and_translate(self, world, db):
        """MAP-4: the shape tools render for the area editor (tenant admin) —
        draw (Leaflet.draw), vertex edit and whole-shape translate (drag the
        body), all synced to the save payload."""
        client = Client()
        _login(client, "typed_admin")
        page = client.get(f"/farm/land?org={world['org'].id}").content.decode()
        for fn in ("L.Control.Draw", "enableVertexEdit", "enableShapeTranslate", "shiftRing"):
            assert fn in page

    def test_geo_save_computes_area_from_geometry(self, world, db):
        client = Client()
        _login(client, "typed_admin")
        parcel = Facility.objects.get(organization=world["org"], name="Field")
        square = {
            "type": "Polygon",
            "coordinates": [
                [[-78.5, -0.5], [-78.4, -0.5], [-78.4, -0.4], [-78.5, -0.4], [-78.5, -0.5]]
            ],
        }
        r = client.post(
            f"/farm/land?org={world['org'].id}",
            data=json.dumps({"action": "geo_save", "facility_id": parcel.id, "boundary": square}),
            content_type="application/json",
        )
        assert r.status_code == 200
        parcel.refresh_from_db()
        assert parcel.boundary["type"] == "Polygon"
        # ~12.3 km x ~12.3 km at the equator ≈ 150 km² ≈ 15,000 ha — the exact
        # geodesic figure, never a made-up number: assert the computation ran
        # on the real geometry (order of magnitude, spherical excess formula).
        assert parcel.area_hectares is not None
        assert 10_000 < float(parcel.area_hectares) < 20_000
