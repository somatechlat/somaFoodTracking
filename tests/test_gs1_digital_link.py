# SPDX-License-Identifier: Apache-2.0
"""GS1 Digital Link URI parsing + resolver tests (REQ-8).

Syntax pinned to the GS1 Digital Link URI standard, key-value pair form:
`/id/01/{gtin}/10/{lot}` with GTIN first and qualifiers in the order 22, 10, 21.
Example values follow GS1-published examples where possible
(``/01/09521321123459/10/94519E`` is the CBV 2.0 Digital Link example's sibling
key-value pair).
"""
from __future__ import annotations

import pytest
from django.test import Client

from apps.gs1.digital_link import DigitalLinkSyntaxError, parse_digital_link
from apps.gs1.models import Gtin

VALID_GTIN14 = "79521141123453"  # EPC TDS §7.18 example (check digit verified)
OTHER_GTIN14 = "09506000134352"  # GS1 Digital Link example GTIN (check digit verified)


class TestParseDigitalLink:
    def test_gtin_with_lot(self):
        link = parse_digital_link(f"01/{VALID_GTIN14}/10/94519E")
        assert link.gtin == VALID_GTIN14
        assert link.lot == "94519E"
        assert link.serial is None and link.cpv is None

    def test_gtin_lot_and_serial(self):
        link = parse_digital_link(f"01/{VALID_GTIN14}/10/94519E/21/10X8GGUP08")
        assert (link.lot, link.serial) == ("94519E", "10X8GGUP08")

    def test_gtin_with_cpv_in_order(self):
        link = parse_digital_link(f"01/{VALID_GTIN14}/22/BLUE/10/94519E")
        assert link.cpv == "BLUE" and link.lot == "94519E"

    def test_qualifier_order_is_enforced(self):
        # /01/{gtin}/21/{serial}/10/{lot} is INVALID: qualifiers out of order.
        with pytest.raises(DigitalLinkSyntaxError, match="order"):
            parse_digital_link(f"01/{VALID_GTIN14}/21/S1/10/L1")

    def test_percent_encoded_lot_with_slash(self):
        # The lot "32a/b" percent-encoded (EPC TDS Table A-1 canonical example).
        link = parse_digital_link(f"01/{VALID_GTIN14}/10/32a%2Fb")
        assert link.lot == "32a/b"

    def test_decoded_lot_with_slash_rejoined_deterministically(self):
        # WSGI/ASGI PATH_INFO may hand us the decoded path "10/32a/b".
        link = parse_digital_link(f"01/{VALID_GTIN14}/10/32a/b")
        assert link.lot == "32a/b"

    def test_query_string_attributes_parsed(self):
        link = parse_digital_link(f"01/{VALID_GTIN14}/10/94519E", "3103=000500&custom=x")
        assert link.attributes == {"3103": ["000500"], "custom": ["x"]}

    def test_wrong_gtin_check_digit_rejected(self):
        with pytest.raises(DigitalLinkSyntaxError, match="check digit"):
            parse_digital_link(f"01/{VALID_GTIN14[:-1]}4/10/94519E")

    def test_gtin_must_be_14_digits(self):
        with pytest.raises(DigitalLinkSyntaxError, match="14-digit"):
            parse_digital_link("01/12345670/10/94519E")  # GTIN-8 form not allowed in AI 01

    def test_unsupported_primary_key_rejected(self):
        with pytest.raises(DigitalLinkSyntaxError, match="primary key"):
            parse_digital_link("00/312345678901234561")  # SSCC not a resolver key here

    def test_unsupported_qualifier_rejected(self):
        with pytest.raises(DigitalLinkSyntaxError, match="qualifier"):
            parse_digital_link(f"01/{VALID_GTIN14}/10/L1/254/EXT")

    def test_repeat_qualifier_rejected(self):
        with pytest.raises(DigitalLinkSyntaxError, match="twice"):
            parse_digital_link(f"01/{VALID_GTIN14}/10/L1/21/S1/21/S2")

    def test_empty_path_rejected(self):
        with pytest.raises(DigitalLinkSyntaxError):
            parse_digital_link("")

    def test_compressed_syntax_rejected_honestly(self):
        # Compressed Digital Link is deliberately not implemented (docs/21):
        # /id/1/abc... does not parse as AI/value pairs -> syntax error.
        with pytest.raises(DigitalLinkSyntaxError):
            parse_digital_link("1/QZ7tqryD")


@pytest.mark.django_db
class TestDigitalLinkResolver:
    @pytest.fixture()
    def lots(self, tenant):
        from decimal import Decimal

        from apps.catalog.models import ProductProfile
        from apps.traceability.models import Lot

        product = ProductProfile.objects.create(tenant=tenant, name="Golden Apples")
        Gtin.objects.create(
            tenant=tenant,
            gtin=VALID_GTIN14,
            company_prefix="9521141",
            product_name="Golden Apples",
            product=product,
        )
        lot = Lot.objects.create(
            tenant=tenant, lot_ref="LOT-1", product=product, quantity=Decimal(500), unit="kg"
        )
        other_product = ProductProfile.objects.create(tenant=tenant, name="Pears")
        other_lot = Lot.objects.create(tenant=tenant, lot_ref="LOT-PEARS", product=other_product)
        return {"lot": lot, "other_lot": other_lot}

    def test_valid_link_redirects_to_journey(self, tenant, lots):
        res = Client().get(f"/id/01/{VALID_GTIN14}/10/LOT-1")
        assert res.status_code == 302
        assert res["Location"] == "/t/LOT-1"

    def test_percent_encoded_lot_with_slash_resolves(self, tenant, lots):
        # Lot "32a/b" (EPC TDS Table A-1 canonical example) reached as
        # /id/01/{gtin}/10/32a%2Fb — works whether the server preserves %2F or
        # decodes it before routing (the parser handles both forms).
        from apps.traceability.models import Lot

        Lot.objects.create(tenant=tenant, lot_ref="32a/b")
        res = Client().get(f"/id/01/{VALID_GTIN14}/10/32a%2Fb")
        assert res.status_code == 302
        assert res["Location"].startswith("/t/")
        assert "32a" in res["Location"]

    def test_serial_accepted_but_does_not_change_resolution(self, tenant, lots):
        res = Client().get(f"/id/01/{VALID_GTIN14}/10/LOT-1/21/SN-42")
        assert res.status_code == 302
        assert res["Location"] == "/t/LOT-1"

    def test_unknown_lot_is_problem_json_404(self, tenant, lots):
        res = Client().get(f"/id/01/{VALID_GTIN14}/10/NOPE")
        assert res.status_code == 404
        assert res["Content-Type"] == "application/problem+json"
        assert res.json()["type"].endswith("lot-not-found")

    def test_gtin_of_other_product_is_problem_json_404(self, tenant, lots):
        # The link's GTIN is registered to Golden Apples but LOT-PEARS is pears:
        # the link contradicts the traceability data and must not resolve.
        res = Client().get(f"/id/01/{VALID_GTIN14}/10/LOT-PEARS")
        assert res.status_code == 404
        assert res["Content-Type"] == "application/problem+json"
        assert res.json()["type"].endswith("gtin-lot-mismatch")

    def test_unregistered_gtin_still_resolves_by_lot(self, tenant, lots):
        res = Client().get(f"/id/01/{OTHER_GTIN14}/10/LOT-1")
        assert res.status_code == 302
        assert res["Location"] == "/t/LOT-1"

    def test_link_without_lot_is_problem_json_404(self, tenant, lots):
        res = Client().get(f"/id/01/{VALID_GTIN14}")
        assert res.status_code == 404
        assert res.json()["type"].endswith("lot-not-in-link")

    def test_malformed_link_is_problem_json_400(self, tenant, lots):
        res = Client().get(f"/id/01/{VALID_GTIN14[:-1]}4/10/LOT-1")
        assert res.status_code == 400
        assert res["Content-Type"] == "application/problem+json"
        assert res.json()["type"].endswith("gtin-check-digit")

    def test_order_violation_is_problem_json_400(self, tenant, lots):
        res = Client().get(f"/id/01/{VALID_GTIN14}/21/SN/10/LOT-1")
        assert res.status_code == 400
        assert res.json()["type"].endswith("qualifier-order")
