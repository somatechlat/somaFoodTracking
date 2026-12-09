# SPDX-License-Identifier: Apache-2.0
"""Accessibility labels: every visible form control in the web console must
have a visible, correctly-associated <label> (explicit for= match or a
wrapping label). Hidden/submit/button inputs are exempt per HTML practice.
"""
from __future__ import annotations

from datetime import date
from html.parser import HTMLParser

import pytest
from django.test import Client

from apps.directory.models import Facility, Organization, Personnel, PersonRole, Sector
from apps.farm.models import FarmMembership
from apps.farm.services import create_crop
from tests.test_farm import login  # real console login helper

EXEMPT_INPUT_TYPES = {"hidden", "submit", "button", "reset", "image"}


class LabelAuditParser(HTMLParser):
    """Collects interactive controls and label associations from rendered HTML.

    A control is labeled when it is nested inside a <label> element (implicit
    association) or some <label for="..."> points at its id.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.controls: list[dict] = []
        self.label_fors: set[str] = set()
        self._label_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "label":
            self._label_depth += 1
            for_id = attrs.get("for")
            if for_id:
                self.label_fors.add(for_id)
        elif tag in ("input", "select", "textarea"):
            if tag == "input" and (attrs.get("type") or "text").lower() in EXEMPT_INPUT_TYPES:
                return
            self.controls.append(
                {
                    "tag": tag,
                    "id": attrs.get("id"),
                    "type": (attrs.get("type") or tag).lower(),
                    "in_label": self._label_depth > 0,
                }
            )

    def handle_endtag(self, tag):
        if tag == "label" and self._label_depth > 0:
            self._label_depth -= 1


def audit(html: str) -> LabelAuditParser:
    parser = LabelAuditParser()
    parser.feed(html)
    parser.close()
    return parser


def unlabeled_controls(html: str) -> list[dict]:
    parser = audit(html)
    return [
        c
        for c in parser.controls
        if not c["in_label"] and not (c["id"] and c["id"] in parser.label_fors)
    ]


def assert_fully_labeled(html: str, expected_controls: int) -> None:
    """Every visible control is labeled and control ids are unique (a duplicate
    id makes a for= association ambiguous)."""
    parser = audit(html)
    found = [f"{c['tag']}#{c['id']}" for c in parser.controls]
    assert (
        len(parser.controls) == expected_controls
    ), f"expected {expected_controls} visible form controls, found {len(parser.controls)}: {found}"
    missing = [f"{c['tag']}#{c['id']}" for c in unlabeled_controls(html)]
    assert not missing, f"unlabeled form controls: {missing}"
    ids = [c["id"] for c in parser.controls if c["id"]]
    assert len(ids) == len(set(ids)), f"duplicate control ids break label association: {ids}"


@pytest.fixture()
def console_world(tenant, db):
    """One farm with registries, an owner user and a real crop."""
    from django.contrib.auth.hashers import make_password

    from apps.identity.models import SomaUser

    org = Organization.objects.create(tenant=tenant, name="Label Farm", kind="farm")
    sector = Sector.objects.create(tenant=tenant, organization=org, name="North", code="N1")
    field = Facility.objects.create(
        tenant=tenant, organization=org, name="Block 1", code="B1", sector=sector
    )
    role = PersonRole.objects.create(code="agronomist", name="Agronomist")
    person = Personnel.objects.create(
        tenant=tenant, organization=org, full_name="Rosa Chicaiza", employee_code="EMP-1", role=role
    )
    owner = SomaUser.objects.create(
        username="label-owner", tenant=tenant, password=make_password("SomaFarm!2026")
    )
    FarmMembership.objects.create(user=owner, organization=org, role="owner")
    admin = SomaUser.objects.create(
        username="label-admin",
        tenant=tenant,
        role=SomaUser.ROLE_TENANT_ADMIN,
        password=make_password("SomaFarm!2026"),
    )
    crop = create_crop(
        tenant=tenant,
        user=owner,
        organization=org,
        facility=field,
        crop_type="tomato",
        variety="Roma",
        lot_ref="LBL-1",
        planting_date=date(2026, 9, 1),
        responsible=person,
    )
    return {"org": org, "owner": owner, "admin": admin, "crop": crop}


class TestLabelAudit:
    """The checker itself must catch unlabeled controls (non-vacuous test)."""

    def test_detects_unlabeled_input(self):
        html = '<form><label for="a">A</label><input id="a"><input id="b"></form>'
        assert [c["id"] for c in unlabeled_controls(html)] == ["b"]

    def test_detects_unlabeled_select_and_textarea(self):
        html = '<select id="s"></select><label>note <textarea id="t"></textarea></label>'
        assert [c["id"] for c in unlabeled_controls(html)] == ["s"]

    def test_wrapping_label_counts_as_labeled(self):
        assert unlabeled_controls('<label>Name <input id="w"></label>') == []

    def test_exempts_hidden_submit_button_and_reset(self):
        html = (
            '<input type="hidden" name="x"><input type="submit" value="Go">'
            '<input type="button" value="B"><input type="reset" value="R">'
        )
        assert unlabeled_controls(html) == []
        assert audit(html).controls == []

    def test_ignores_markup_inside_script_blocks(self):
        html = '<script>var s = "<input id=\'fake\' type=\'text\'>";</script><input id="real" type="text">'
        assert [c["id"] for c in audit(html).controls] == ["real"]


class TestConsolePagesAreLabeled:
    # (page name, url pattern, number of visible form controls on the page)
    PAGES = [
        ("dashboard", "/farm/", 0),
        # R-1/R-2 (DEC-L31): farm creation and area writes are tenant-admin-only,
        # so this owner persona gets no write controls (hidden, never shown-
        # disabled). Admin-side labeling is asserted in
        # test_admin_write_forms_are_fully_labeled below.
        ("farms", "/farm/farms", 0),
        ("land", "/farm/land", 1),
        # The People screen gained the role catalog create form (code, name,
        # description) — deliberate count change.
        ("people", "/farm/people", 8),
        ("resources", "/farm/resources", 6),
        # The Sensors screen gained the metric catalog create form (code, name,
        # metric key, unit, description) — deliberate count change.
        ("sensors", "/farm/sensors", 9),
        ("crops", "/farm/crops", 0),
        # The Inputs screen gained the per-farm input-stock create form
        # (material, facility, quantity, uom) and the material catalog create
        # form (8 fields) — deliberate count change.
        ("inputs", "/farm/inputs", 12),
        ("farm detail", "/farm/farm/{org}", 0),
        ("crop create", "/farm/farm/{org}/crops/new", 10),
        ("crop detail", "/farm/crop/{crop}", 8),
        ("compliance plan", "/compliance/plan/{org}", 8),
    ]

    @pytest.mark.parametrize("name,path,expected_controls", PAGES, ids=[p[0] for p in PAGES])
    def test_every_control_has_a_label(self, console_world, name, path, expected_controls):
        client = Client()
        login(client, console_world["owner"].username)
        url = path.format(org=console_world["org"].id, crop=console_world["crop"].id)
        res = client.get(url)
        assert res.status_code == 200, f"{name} ({url}) returned {res.status_code}"
        assert_fully_labeled(res.content.decode(), expected_controls)

    @pytest.mark.parametrize(
        "name,path,expected_controls",
        [("farms", "/farm/farms", 3), ("land", "/farm/land", 13)],
        ids=["farms", "land"],
    )
    def test_admin_write_forms_are_fully_labeled(
        self, console_world, name, path, expected_controls
    ):
        """R-1/R-2: the write affordances a tenant admin really gets (New farm,
        New sector/parcel, map save tools) are all properly labeled."""
        client = Client()
        login(client, console_world["admin"].username)
        res = client.get(path)
        assert res.status_code == 200, f"{name} ({path}) returned {res.status_code}"
        assert_fully_labeled(res.content.decode(), expected_controls)

    def test_login_page_controls_are_labeled(self, db):
        res = Client().get("/farm/login")
        assert res.status_code == 200
        assert_fully_labeled(res.content.decode(), 2)  # username + password

    def test_place_search_is_explicitly_associated(self, console_world):
        """The map's place search is a hand-written control: needs label for=."""
        client = Client()
        login(client, console_world["owner"].username)
        html = client.get("/farm/land").content.decode()
        parser = audit(html)
        place = [c for c in parser.controls if c["id"] == "place-search"]
        assert len(place) == 1 and not place[0]["in_label"]
        assert "place-search" in parser.label_fors

    def test_activity_form_hidden_id_has_no_stray_label(self, console_world):
        """The double-submit hidden field must not render a visible label."""
        client = Client()
        login(client, console_world["owner"].username)
        html = client.get(f"/farm/crop/{console_world['crop'].id}").content.decode()
        assert 'name="submission_id"' in html
        assert "Submission id" not in html
