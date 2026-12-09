# SPDX-License-Identifier: Apache-2.0
"""Company-driven provisioning engine (WS-PROD wizard wave) — domain tests.

Covers the frozen owner decisions (docs/34 DEC-L5/L6/L22, docs/31 §1.6 + §10):

* multi-crop provisioning (cannabis + cacao on ONE tenant, data-driven);
* post-creation edits that add/remove a crop idempotently (no duplicates,
  soft-remove + audited — never retro-deleting history);
* cannabis requires a license-type selection (AM 003-2025, the EXACT seven
  types — there is NO transport license);
* capability gates (data-driven `capability_gate`) block planting/sowing
  without a cultivation-class license (Lic. 2/3/4), propagation without
  Lic. 2/6, export without Lic. 7 — with an audited refusal path;
* non-cannabis crops have ZERO license requirements;
* RUC-boundary invariant (one RUC = one tenant; every row carries the tenant
  scope).

Reality rule: no mocks — every assertion is against real rows. Synthetic data
lives here in fixtures only (DEC-L22 real tenant: CANNACHAIN S.A.S.).
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from apps.agri.crop_packs import get_pack, packs_for
from apps.agri.models import SegmentThcLimit, TenantCrop
from apps.agri.thc import thc_conforms, thc_limit_for
from apps.core.models import AuditLog, Tenant, TenantFeature
from apps.core.provisioning import (
    CannabisLicenseRequired,
    CompanyProvisionSpec,
    CropSpec,
    LicenseSpec,
    OwnerSpec,
    ProvisioningError,
    RucBoundaryError,
    ThcSpec,
    assert_ruc_boundary,
    provision_company,
)
from apps.directory.capability import (
    LicenseRequiredError,
    capability_gate,
    license_requirements,
)
from apps.directory.models import Facility, License, LicenseType, Organization, Personnel, Sector
from apps.farm.models import FarmMembership
from apps.traceability.models import Event

# DEC-L22: the first real cannabis tenant (docs/34 gap 9 — real-tenant fixture).
CANNACHAIN_RUC = "1793125212001"
CANNACHAIN_NAME = "CANNACHAIN S.A.S."


def _spec(**overrides) -> CompanyProvisionSpec:
    base = {
        "ruc": CANNACHAIN_RUC,
        "legal_name": CANNACHAIN_NAME,
        "industry": "agriculture",
        "crops": [CropSpec("cannabis", segment="hemp"), CropSpec("cacao")],
        "licenses": [LicenseSpec("lic_3", "MAG-AGRO-2026-0031", issuer="MAG")],
        "features": {"pos": True, "cannabis": True},
        "thc_thresholds": [ThcSpec("hemp", Decimal("0.3"))],
        "owner": OwnerSpec("cannachain_owner", email="ops@cannachain.ec"),
        "actor": "user:sysadmin",
    }
    base.update(overrides)
    return CompanyProvisionSpec(**base)


@pytest.mark.django_db
class TestMultiCropProvisioning:
    def test_provisions_cannabis_and_cacao_on_one_tenant(self):
        result = provision_company(_spec())

        assert result.created is True
        assert result.organization.ruc == CANNACHAIN_RUC
        assert result.organization.tenant_id == result.tenant.id

        crops = {
            (c.crop_key, c.segment): c for c in TenantCrop.objects.filter(tenant=result.tenant)
        }
        assert set(crops) == {("cannabis", "hemp"), ("cacao", "")}
        # Process packs provisioned for EVERY selected crop (data-driven).
        assert crops[("cannabis", "hemp")].pack_keys == ["hemp_fiber", "hemp_grain", "hemp_cbd"]
        assert crops[("cacao", "")].pack_keys == ["cacao"]
        for row in crops.values():
            for key in row.pack_keys:
                assert get_pack(key) is not None
        # Cacao provisions its pack; the cannabis pack family is present too.
        assert packs_for("cacao") and packs_for("cannabis", segment="hemp")

        # Cannabis license overlay + capability gates + features + first user.
        lic = License.objects.get(tenant=result.tenant, number="MAG-AGRO-2026-0031")
        assert lic.license_type == "lic_3"
        assert lic.issuer == "MAG"
        assert lic.tenant_id == result.tenant.id
        assert result.owner is not None
        membership = FarmMembership.objects.get(user=result.owner, organization=result.organization)
        assert membership.role == "owner"
        features = {
            f.feature: f.enabled for f in TenantFeature.objects.filter(tenant=result.tenant)
        }
        assert features == {
            "pos": True,
            "logistics": False,
            "labs": False,
            "cannabis": True,
            "market": False,
        }
        # Provisioning is audited (create path).
        assert AuditLog.objects.filter(
            tenant=result.tenant, action="provision_company.create"
        ).exists()

    def test_reprovision_same_ruc_is_idempotent(self):
        first = provision_company(_spec())
        second = provision_company(_spec())

        assert second.created is False
        assert second.tenant.id == first.tenant.id
        assert second.organization.id == first.organization.id
        assert second.owner is not None
        assert first.owner is not None and second.owner.id == first.owner.id
        assert TenantCrop.objects.filter(tenant=first.tenant).count() == 2
        assert License.objects.filter(tenant=first.tenant).count() == 1
        assert TenantFeature.objects.filter(tenant=first.tenant).count() == 5
        assert SegmentThcLimit.objects.filter(tenant=first.tenant).count() == 1
        from apps.identity.models import SomaUser

        assert SomaUser.objects.filter(username="cannachain_owner").count() == 1

    def test_edit_adds_and_removes_a_crop_idempotently(self):
        first = provision_company(_spec())
        tenant = first.tenant

        # Remove cacao → soft-removed (audited), never deleted.
        provision_company(_spec(crops=[CropSpec("cannabis", segment="hemp")]))
        cacao = TenantCrop.objects.get(tenant=tenant, crop_key="cacao")
        assert cacao.is_active is False
        edit = AuditLog.objects.filter(tenant=tenant, action="provision_company.update").first()
        assert edit is not None and "cacao" in str(edit.payload.get("changes", []))

        # Re-running the same edit is idempotent: same row, no duplicates.
        provision_company(_spec(crops=[CropSpec("cannabis", segment="hemp")]))
        assert TenantCrop.objects.filter(tenant=tenant, crop_key="cacao").count() == 1
        assert TenantCrop.objects.get(tenant=tenant, crop_key="cacao").is_active is False

        # Add cacao back → the SAME row is reactivated.
        provision_company(_spec())
        assert TenantCrop.objects.filter(tenant=tenant, crop_key="cacao").count() == 1
        assert TenantCrop.objects.get(tenant=tenant, crop_key="cacao").is_active is True


@pytest.mark.django_db
class TestCannabisLicenseRules:
    def test_license_catalog_is_the_exact_am003_2025_seven_types(self):
        codes = set(LicenseType.objects.values_list("code", flat=True))
        assert codes == {f"lic_{i}" for i in range(1, 8)}
        # AM 003-2025 has NO transport license — it must never be invented.
        for name in LicenseType.objects.values_list("name", flat=True):
            assert "transport" not in name.lower()

    def test_cannabis_without_license_selection_is_rejected(self):
        with pytest.raises(CannabisLicenseRequired):
            provision_company(_spec(licenses=[]))

    def test_non_cannabis_crops_require_zero_licenses(self):
        result = provision_company(
            _spec(crops=[CropSpec("cacao"), CropSpec("banana")], licenses=[], features={})
        )
        assert License.objects.filter(tenant=result.tenant).count() == 0
        assert license_requirements(crop_key="cacao") == []
        assert license_requirements(crop_key="banana") == []
        # ...while cannabis stays gated (data-driven, not hard-coded ifs).
        assert license_requirements(crop_key="cannabis")

    def test_per_license_fields_are_captured(self):
        result = provision_company(
            _spec(
                licenses=[
                    LicenseSpec(
                        "lic_5",
                        "FOR06-2026-009",
                        issuer="ARCSA",
                        issued_on=date(2026, 1, 1),
                        expires_on=date(2027, 1, 1),
                    )
                ]
            )
        )
        lic = License.objects.get(tenant=result.tenant, number="FOR06-2026-009")
        assert lic.issuer == "ARCSA"
        assert lic.issued_on == date(2026, 1, 1)
        assert lic.expires_on == date(2027, 1, 1)

    def test_unknown_license_type_is_never_invented(self):
        with pytest.raises(ProvisioningError):
            provision_company(_spec(licenses=[LicenseSpec("lic_transport", "X-1")]))


@pytest.mark.django_db
class TestCapabilityGate:
    """Gate matrix exactly as docs/31 §10 (AM 003-2025)."""

    def _world(self, licenses):
        result = provision_company(
            _spec(licenses=licenses, crops=[CropSpec("cannabis", segment="hemp")])
        )
        tenant, org = result.tenant, result.organization
        sector = Sector.objects.create(tenant=tenant, organization=org, name="North", code="N1")
        facility = Facility.objects.create(
            tenant=tenant, organization=org, name="Block 1", code="B1", sector=sector
        )
        person = Personnel.objects.create(
            tenant=tenant, organization=org, full_name="Rosa Chicaiza", employee_code="E1"
        )
        return result, facility, person

    def test_planting_blocked_without_cultivation_class_license(self):
        # Lic. 5 (processing) only: planting/sowing needs Lic. 2/3/4.
        result, facility, person = self._world([LicenseSpec("lic_5", "FOR06-2026-009")])
        from apps.farm.services import create_crop

        with pytest.raises(LicenseRequiredError) as excinfo:
            create_crop(
                tenant=result.tenant,
                user=result.owner,
                organization=result.organization,
                facility=facility,
                crop_type="cannabis",
                variety="Finola",
                lot_ref="CAN-2026-01",
                planting_date=date(2026, 12, 1),
                responsible=person,
            )
        assert "Lic" in str(excinfo.value)
        # The refusal path is audited (with RUC scope).
        refusal = AuditLog.objects.filter(
            tenant=result.tenant, action="capability_gate.refused"
        ).first()
        assert refusal is not None
        assert refusal.payload["operation"] == "planting_sowing"
        assert refusal.payload["ruc"] == CANNACHAIN_RUC
        # Nothing was written: no crop season, no planting event.
        from apps.farm.models import Crop

        assert not Crop.objects.filter(tenant=result.tenant).exists()
        assert not Event.objects.filter(tenant=result.tenant).exists()

    def test_planting_allowed_with_cultivation_license_carries_license_ref(self):
        result, facility, person = self._world([LicenseSpec("lic_3", "MAG-AGRO-2026-0031")])
        from apps.farm.services import create_crop

        crop = create_crop(
            tenant=result.tenant,
            user=result.owner,
            organization=result.organization,
            facility=facility,
            crop_type="cannabis",
            variety="Finola",
            lot_ref="CAN-2026-02",
            planting_date=date(2026, 12, 1),
            responsible=person,
        )
        assert crop.id
        event = Event.objects.get(tenant=result.tenant, cte_type="planting")
        # Every gated event carries the license reference that unlocked it.
        assert "lic_3" in str(event.kdes.get("license_ref", ""))

    def test_gate_matrix_propagation_processing_export(self):
        result, _facility, _person = self._world([LicenseSpec("lic_3", "MAG-AGRO-2026-0031")])
        tenant = result.tenant

        planting = capability_gate(tenant, "planting_sowing", crop_key="cannabis")
        assert planting.allowed is True
        assert planting.unlocked_by

        propagation = capability_gate(tenant, "propagation_genetics", crop_key="cannabis")
        assert propagation.allowed is False
        assert "Lic. 2" in propagation.reason and "Lic. 6" in propagation.reason

        processing = capability_gate(tenant, "processing_derivatives", crop_key="cannabis")
        assert processing.allowed is False
        assert "Lic. 5" in processing.reason

        export = capability_gate(tenant, "export", crop_key="cannabis")
        assert export.allowed is False
        assert "Lic. 7" in export.reason

        # Lic. 7 unlocks acquisition-for-resale / commercialization / export sales.
        License.objects.create(
            tenant=result.tenant,
            organization=result.organization,
            number="MAG-AGRO-2026-0077",
            license_type="lic_7",
        )
        assert capability_gate(tenant, "export", crop_key="cannabis").allowed is True
        assert capability_gate(tenant, "commercialization", crop_key="cannabis").allowed is True

    def test_propagation_allowed_with_lic6(self):
        result, _facility, _person = self._world([LicenseSpec("lic_6", "MAG-AGRO-2026-0066")])
        decision = capability_gate(result.tenant, "propagation_genetics", crop_key="cannabis")
        assert decision.allowed is True

    def test_record_stage_enforces_the_gate_at_the_command_layer(self):
        from apps.agri.services import instantiate_pack, record_stage

        result, facility, person = self._world([LicenseSpec("lic_3", "MAG-AGRO-2026-0031")])
        from apps.farm.services import create_crop

        crop = create_crop(
            tenant=result.tenant,
            user=result.owner,
            organization=result.organization,
            facility=facility,
            crop_type="cannabis",
            variety="Finola",
            lot_ref="CAN-2026-03",
            planting_date=date(2026, 12, 1),
            responsible=person,
        )
        schedule = instantiate_pack(crop=crop, user=result.owner)
        assert schedule.pack_key == "cannabis"

        # Lic. 3 covers cultivation but NOT propagation (needs Lic. 2/6).
        with pytest.raises(LicenseRequiredError):
            record_stage(
                schedule=schedule,
                stage_key="can_propagation_cloning",
                user=result.owner,
                occurred_on=date(2026, 12, 2),
                observations={"tag_range": "T-0001..T-0100", "rooting_pct": 92},
            )

    def test_non_cannabis_crops_have_empty_requirement_lists(self):
        tenant = Tenant.objects.create(name="Plain Farm", slug="plain-farm")
        decision = capability_gate(tenant, "planting_sowing", crop_key="cacao", audit=False)
        assert decision.allowed is True
        assert decision.required == ()
        assert license_requirements(crop_key="cacao") == []


@pytest.mark.django_db
class TestRucBoundary:
    def test_one_ruc_maps_to_exactly_one_tenant(self):
        first = provision_company(_spec())
        second = provision_company(_spec())
        assert Tenant.objects.count() == 1
        assert second.tenant.id == first.tenant.id

    def test_every_provisioned_row_carries_the_tenant_scope(self):
        result = provision_company(_spec())
        tenant = result.tenant
        assert result.organization.tenant_id == tenant.id
        assert all(c.tenant_id == tenant.id for c in TenantCrop.objects.all())
        assert all(x.tenant_id == tenant.id for x in License.objects.all())
        assert all(x.tenant_id == tenant.id for x in TenantFeature.objects.all())
        assert all(x.tenant_id == tenant.id for x in SegmentThcLimit.objects.all())
        assert all(x.tenant_id == tenant.id for x in AuditLog.objects.all())
        assert all(x.tenant_id == tenant.id for x in Personnel.objects.all())
        assert result.owner is not None
        assert result.owner.tenant is not None and result.owner.tenant.id == tenant.id

    def test_assert_ruc_boundary_rejects_mismatches(self):
        result = provision_company(_spec())
        assert_ruc_boundary(result.tenant, CANNACHAIN_RUC)  # exact anchor: fine
        with pytest.raises(RucBoundaryError):
            assert_ruc_boundary(result.tenant, "1713488185001")
        other = Tenant.objects.create(name="Other", slug="other-co")
        with pytest.raises(RucBoundaryError):
            assert_ruc_boundary(other, CANNACHAIN_RUC)

    def test_two_tenants_cannot_anchor_the_same_ruc(self):
        other = Tenant.objects.create(name="Other", slug="other-co")
        Organization.objects.create(tenant=other, name="Squatter", kind="farm", ruc=CANNACHAIN_RUC)
        with pytest.raises(RucBoundaryError):
            provision_company(_spec())


@pytest.mark.django_db
class TestThcThresholds:
    def test_defaults_per_segment(self):
        result = provision_company(_spec(thc_thresholds=[]))
        assert thc_limit_for(result.tenant, "hemp") == Decimal("0.3")
        assert thc_limit_for(result.tenant, "adult_use") == Decimal("1.0")

    def test_configurable_per_segment_and_capped_by_ecuador_rule(self):
        result = provision_company(_spec(thc_thresholds=[ThcSpec("adult_use", Decimal("0.8"))]))
        assert thc_limit_for(result.tenant, "adult_use") == Decimal("0.8")
        from apps.agri.thc import configure_thc_limit

        with pytest.raises(ValueError):
            configure_thc_limit(result.tenant, "adult_use", Decimal("1.5"))

    def test_strict_comparison_value_below_limit(self):
        # Frozen LAB contract: conforms iff value < limit (strict).
        assert thc_conforms(Decimal("0.29"), Decimal("0.3")) is True
        assert thc_conforms(Decimal("0.3"), Decimal("0.3")) is False
        assert thc_conforms(Decimal("1.0"), Decimal("1.0")) is False
