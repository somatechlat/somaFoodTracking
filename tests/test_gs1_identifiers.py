# SPDX-License-Identifier: Apache-2.0
"""GS1 identifier tests (REQ-6): check-digit validation and model integrity.

The positive vectors are GS1-published examples, not self-consistent inventions:
* GTIN-13 4006381333931 (classic GS1 check-digit example)
* GTIN-8  12345670 (classic GS1 check-digit example)
* GTIN-12 036000291452 (classic UPC-A / GS1 check-digit example)
* GTIN-14 79521141123453 (EPC TDS 2.3 §7.18 worked example, AI 01 value)
* GLN 4012345000009 (GS1 check-digit example)
* GLN 9521141123454 (EPC TDS 2.3 §6.3.4 example location 9521141.12345)
"""
from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError

from apps.gs1.identifiers import (
    CheckDigitError,
    gs1_check_digit,
    lgtin_uri,
    pgln_uri,
    sgln_uri,
    to_gtin14,
    user_object_uri,
    validate_gln,
    validate_gtin,
    validate_sscc,
)
from apps.gs1.models import Gln, Gtin, Sscc

VALID_GTIN13 = "4006381333931"
VALID_GTIN8 = "12345670"
VALID_GTIN12 = "036000291452"
VALID_GTIN14 = "79521141123453"  # TDS §7.18 example
VALID_GLN = "4012345000009"
VALID_GLN_TDS = "9521141123454"  # TDS §6.3.4 example
VALID_SSCC = "312345678901234561"


class TestCheckDigit:
    @pytest.mark.parametrize("gtin", [VALID_GTIN8, VALID_GTIN12, VALID_GTIN13, VALID_GTIN14])
    def test_valid_gtins_accepted(self, gtin):
        assert validate_gtin(gtin) == gtin

    @pytest.mark.parametrize("gtin", [VALID_GTIN8, VALID_GTIN12, VALID_GTIN13, VALID_GTIN14])
    def test_wrong_check_digit_rejected(self, gtin):
        bad = gtin[:-1] + str((int(gtin[-1]) + 1) % 10)
        with pytest.raises(CheckDigitError, match="check digit"):
            validate_gtin(bad)

    def test_gtin_wrong_length_rejected(self):
        with pytest.raises(CheckDigitError, match="8, 12, 13 or 14"):
            validate_gtin("40063813339")

    def test_gtin_non_numeric_rejected(self):
        with pytest.raises(CheckDigitError):
            validate_gtin("400638133393A")

    @pytest.mark.parametrize("gln", [VALID_GLN, VALID_GLN_TDS])
    def test_valid_gln_accepted(self, gln):
        assert validate_gln(gln) == gln

    def test_gln_wrong_check_digit_rejected(self):
        with pytest.raises(CheckDigitError, match="GLN"):
            validate_gln("4012345000008")

    def test_gln_wrong_length_rejected(self):
        with pytest.raises(CheckDigitError, match="13"):
            validate_gln("40123450000")

    def test_valid_sscc_accepted(self):
        assert validate_sscc(VALID_SSCC) == VALID_SSCC

    def test_sscc_wrong_check_digit_rejected(self):
        with pytest.raises(CheckDigitError, match="SSCC"):
            validate_sscc("312345678901234562")

    def test_sscc_wrong_length_rejected(self):
        with pytest.raises(CheckDigitError, match="18"):
            validate_sscc("31234567890123456")

    def test_check_digit_formula_matches_tds(self):
        # EPC TDS §7.18 formula applied to its own example: (01)79521141123453.
        assert gs1_check_digit("7952114112345") == "3"

    def test_to_gtin14_zero_fills_shorter_forms(self):
        assert to_gtin14(VALID_GTIN8) == "000000" + VALID_GTIN8
        assert to_gtin14(VALID_GTIN12) == "00" + VALID_GTIN12
        assert to_gtin14(VALID_GTIN13) == "0" + VALID_GTIN13
        assert to_gtin14(VALID_GTIN14) == VALID_GTIN14

    def test_to_gtin14_rejects_bad_check_digit(self):
        with pytest.raises(CheckDigitError):
            to_gtin14("12345679")


class TestEpcUriConstruction:
    def test_lgtin_matches_tds_worked_example(self):
        # EPC TDS 2.3 §7.18: urn:epc:class:lgtin:9521141.712345.32a%2Fb
        # <-> GS1 element string (01)79521141123453 (10)32a/b
        uri = lgtin_uri(VALID_GTIN14, "9521141", "32a/b")
        assert uri == "urn:epc:class:lgtin:9521141.712345.32a%2Fb"

    def test_lgtin_rejects_wrong_company_prefix(self):
        with pytest.raises(ValueError, match="company prefix"):
            lgtin_uri(VALID_GTIN14, "9521142", "LOT-1")

    def test_sgln_default_extension_is_zero(self):
        assert sgln_uri(VALID_GLN, "4012345") == "urn:epc:id:sgln:4012345.00000.0"

    def test_sgln_with_extension(self):
        assert sgln_uri(VALID_GLN_TDS, "9521141", "400") == "urn:epc:id:sgln:9521141.12345.400"

    def test_pgln(self):
        assert pgln_uri(VALID_GLN, "4012345") == "urn:epc:id:pgln:4012345.00000"

    def test_user_object_uri_percent_encodes(self):
        uri = user_object_uri("LOT 1/2")
        assert uri == "https://somafoodtracking.somatech.dev/lots/LOT%201%2F2"


@pytest.mark.django_db
class TestGtinModel:
    def test_valid_gtin_stored(self, tenant):
        gtin = Gtin.objects.create(
            tenant=tenant, gtin=VALID_GTIN14, company_prefix="9521141", product_name="Golden Apples"
        )
        gtin.full_clean()
        assert str(gtin).startswith(VALID_GTIN14)

    def test_wrong_check_digit_rejected_by_model(self, tenant):
        gtin = Gtin(
            tenant=tenant,
            gtin="79521141123454",
            company_prefix="9521141",
            product_name="Golden Apples",
        )
        with pytest.raises(ValidationError, match="check digit"):
            gtin.full_clean()

    def test_company_prefix_must_match_gtin(self, tenant):
        gtin = Gtin(
            tenant=tenant, gtin=VALID_GTIN14, company_prefix="1234567", product_name="Golden Apples"
        )
        with pytest.raises(ValidationError, match="Company prefix"):
            gtin.full_clean()

    def test_unique_per_tenant(self, tenant):
        from django.db import IntegrityError

        Gtin.objects.create(
            tenant=tenant, gtin=VALID_GTIN14, company_prefix="9521141", product_name="A"
        )
        with pytest.raises(IntegrityError):
            Gtin.objects.create(
                tenant=tenant, gtin=VALID_GTIN14, company_prefix="9521141", product_name="B"
            )

    def test_links_to_catalog_product(self, tenant):
        from apps.catalog.models import ProductProfile

        product = ProductProfile.objects.create(tenant=tenant, name="Golden Apples")
        gtin = Gtin.objects.create(
            tenant=tenant,
            gtin=VALID_GTIN14,
            company_prefix="9521141",
            product_name="Golden Apples",
            product=product,
            count_ai37=None,
            measure_uom="KGM",
        )
        assert gtin.product == product


@pytest.mark.django_db
class TestGlnModel:
    def test_valid_gln_stored(self, tenant):
        gln = Gln.objects.create(
            tenant=tenant, gln=VALID_GLN, company_prefix="4012345", name="Plant 1"
        )
        gln.full_clean()

    def test_wrong_check_digit_rejected(self, tenant):
        gln = Gln(tenant=tenant, gln="4012345000008", company_prefix="4012345", name="Plant 1")
        with pytest.raises(ValidationError, match="check digit"):
            gln.full_clean()

    def test_extension_recorded(self, tenant):
        gln = Gln.objects.create(
            tenant=tenant,
            gln=VALID_GLN_TDS,
            company_prefix="9521141",
            name="Dock 3",
            extension="400",
        )
        gln.full_clean()
        assert gln.extension == "400"


@pytest.mark.django_db
class TestSsccModel:
    def test_valid_sscc_with_lots(self, tenant):
        from apps.traceability.models import Lot

        lot = Lot.objects.create(tenant=tenant, lot_ref="LOT-1")
        sscc = Sscc.objects.create(tenant=tenant, sscc=VALID_SSCC, status=Sscc.STATUS_CLOSED)
        sscc.lots.add(lot)
        assert list(sscc.lots.all()) == [lot]
        assert sscc.status == "closed"

    def test_wrong_check_digit_rejected(self, tenant):
        sscc = Sscc(tenant=tenant, sscc="312345678901234562")
        with pytest.raises(ValidationError, match="check digit"):
            sscc.full_clean()

    def test_status_choices(self, tenant):
        sscc = Sscc.objects.create(tenant=tenant, sscc=VALID_SSCC)
        assert sscc.status == Sscc.STATUS_OPEN
        for status, _label in Sscc.STATUS_CHOICES:
            sscc.status = status
            sscc.full_clean()
