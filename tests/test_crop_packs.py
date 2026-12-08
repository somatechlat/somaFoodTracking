# SPDX-License-Identifier: Apache-2.0
"""Crop process packs: catalogue integrity + schedules + stage records (P6 pre-work).

FR-SFT-140…147, docs/29_CROP_PROCESS_PACKS.md. Reality rule: every stage record
writes a REAL CTE event through `traceability.record_event` — no simulated
progress, and measured values (harvest quantity, cooling temperature…) are
NEVER fabricated: they must arrive in `observations`. Synthetic data lives here
in fixtures only.
"""
from __future__ import annotations

from datetime import date

import pytest

from apps.agri.crop_packs import CROP_PACKS, CropPack, generic_pack, get_pack
from apps.agri.models import CropStageRecord, CropStageSchedule
from apps.agri.services import CTE_CODE_TYPES, instantiate_pack, record_stage
from apps.directory.models import Facility, Organization
from apps.farm.models import Crop
from apps.traceability.models import Event, EventLot

# Keys exactly as documented in docs/29_CROP_PROCESS_PACKS.md (acceptance ref).
BANANA_KEYS = [
    "ban_nursery_propagation",
    "ban_planting_establishment",
    "ban_desuckering",
    "ban_deleafing",
    "ban_flowering_bunch_development",
    "ban_bunch_bagging_tagging",
    "ban_propping",
    "ban_harvest_bunch_cutting",
    "ban_dehandling",
    "ban_washing_delatexing",
    "ban_crown_treatment",
    "ban_grading_cluster_packing",
    "ban_palletizing_cooling",
    "ban_export_transport",
    "ban_ripening",
    "ban_dispatch_distribution",
]
COFFEE_KEYS = [
    "cof_nursery_propagation",
    "cof_shade_establishment",
    "cof_field_planting",
    "cof_field_establishment",
    "cof_fertilization",
    "cof_pruning_desuckering",
    "cof_shade_management",
    "cof_flowering_fruit_development",
    "cof_pest_disease_management",
    "cof_harvest_picking",
    "cof_cherry_reception_sorting",
    "cof_pulping",
    "cof_fermentation",
    "cof_washing_grading",
    "cof_drying",
    "cof_resting_conditioning",
    "cof_hulling",
    "cof_cleaning_grading_sorting",
    "cof_quality_classification",
    "cof_storage",
    "cof_export_shipping",
]
CACAO_KEYS = [
    "cac_nursery_seedling",
    "cac_grafting_clone_production",
    "cac_hardening_off",
    "cac_field_planting",
    "cac_shade_management",
    "cac_weeding_slashing",
    "cac_formative_pruning",
    "cac_sanitary_pruning",
    "cac_phytosanitary_management",
    "cac_flowering_pollination",
    "cac_harvest_pod_picking",
    "cac_pod_breaking",
    "cac_fermentation",
    "cac_drying",
    "cac_grading_cut_test",
    "cac_bagging_storage",
    "cac_export_shipping",
]
CACAO_FERMENTATION = "cac_fermentation"


# --- catalogue integrity (the document is the acceptance reference) --------


class TestCatalogue:
    def test_all_three_packs_present_with_documented_counts(self):
        assert {k: len(p.stages) for k, p in CROP_PACKS.items()} == {
            "banana": 16,
            "coffee": 21,
            "cacao": 17,
        }

    def test_stage_keys_match_the_iso_document(self):
        assert [s.key for s in CROP_PACKS["banana"].stages] == BANANA_KEYS
        assert [s.key for s in CROP_PACKS["coffee"].stages] == COFFEE_KEYS
        assert [s.key for s in CROP_PACKS["cacao"].stages] == CACAO_KEYS

    def test_every_pack_starts_nursery_ends_dispatch_or_export(self):
        for pack in CROP_PACKS.values():
            first = pack.stages[0]
            last = pack.stages[-1]
            assert "nursery" in first.key or "seedling" in first.key
            assert "shipping" in last.key or "dispatch" in last.key

    def test_stage_keys_are_unique_across_packs(self):
        keys = [s.key for pack in CROP_PACKS.values() for s in pack.stages]
        assert len(keys) == len(set(keys))

    def test_cacao_fermentation_carries_real_control_parameters(self):
        stage = CROP_PACKS["cacao"].stage(CACAO_FERMENTATION)
        assert "turning" in stage.description.lower() or "turned" in stage.description.lower()
        assert stage.control_summary
        assert stage.cte_code  # transformation/processing binding exists

    def test_post_harvest_stages_bind_cte_codes(self):
        # harvest/processing/shipping stages must declare their CTE code
        for pack in CROP_PACKS.values():
            for stage in pack.stages:
                if any(w in stage.key for w in ("harvest", "shipping", "export", "dispatch")):
                    assert stage.cte_code, f"{stage.key} missing CTE code"

    def test_every_cte_code_maps_to_a_real_catalog_type(self):
        # REQ-13: codes must resolve to REAL catalog CTE types — no invented
        # types (docs/06 §6: transformation -> `processing`; cooling added).
        from apps.traceability.domain.catalog import CTE_TYPES

        for code, cte_type in CTE_CODE_TYPES.items():
            assert cte_type in CTE_TYPES, f"code {code} -> unknown CTE type {cte_type}"

    def test_cooling_cte_exists_with_cold_chain_kdes(self):
        # REQ-13 (MUST, docs/14): cooling CTE with temperature/time KDEs.
        from apps.traceability.domain.catalog import CTE_TYPES

        cooling = CTE_TYPES["cooling"]
        assert "temperature_c" in cooling.required_kdes
        assert "duration_hours" in cooling.required_kdes

    def test_get_pack_versioning(self):
        assert get_pack("banana") is CROP_PACKS["banana"]
        assert get_pack("banana", version=1) is CROP_PACKS["banana"]
        assert get_pack("banana", version=2) is None
        assert get_pack("quinoa") is None

    def test_cocoa_product_spelling_resolves_to_cacao_pack(self):
        # The crop's common industry name is **cacao** (tree, pods, raw beans);
        # "cocoa" names the processed products. The legacy spelling is tolerated
        # as a lookup alias only, so it can never fork the pack.
        assert get_pack("cacao") is CROP_PACKS["cacao"]
        assert get_pack("cocoa") is CROP_PACKS["cacao"]
        assert get_pack("cocoa", version=1) is CROP_PACKS["cacao"]
        assert get_pack("cocoa", version=2) is None

    def test_generic_pack_supports_any_crop(self):
        pack = generic_pack("quinoa", "Quinoa", ("Sowing", "Irrigation", "Harvest"))
        assert isinstance(pack, CropPack)
        assert [s.key for s in pack.stages] == [
            "quinoa_sowing",
            "quinoa_irrigation",
            "quinoa_harvest",
        ]
        with pytest.raises(ValueError):
            generic_pack("x", "X", ("Dup", "Dup"))


# --- fixtures --------------------------------------------------------------


@pytest.fixture()
def world(tenant, db):
    from django.contrib.auth.hashers import make_password

    from apps.farm.models import FarmMembership
    from apps.identity.models import SomaUser

    owner = SomaUser.objects.create(
        username="agri_owner", tenant=tenant, password=make_password("SomaFarm!2026")
    )
    org = Organization.objects.create(tenant=tenant, name="Agri Farm", kind="farm")
    FarmMembership.objects.create(user=owner, organization=org, role=FarmMembership.ROLE_OWNER)
    facility = Facility.objects.create(tenant=tenant, organization=org, name="Block A")
    crop = Crop.objects.create(
        tenant=tenant,
        organization=org,
        facility=facility,
        crop_type="banana",
        variety="Grand Naine",
        lot_ref="BAN-2027-01",
        planting_date=date(2026, 2, 1),
    )
    return {"tenant": tenant, "owner": owner, "org": org, "crop": crop}


# --- schedules (FR-SFT-141) ------------------------------------------------


@pytest.mark.django_db
class TestSchedules:
    def test_instantiate_creates_one_record_per_stage_in_order(self, world):
        schedule = instantiate_pack(crop=world["crop"], user=world["owner"])
        assert schedule.pack_key == "banana"
        assert schedule.pack_version == 1
        records = list(schedule.records.order_by("stage_order"))
        assert [r.stage_key for r in records] == BANANA_KEYS
        assert [r.stage_order for r in records] == list(range(1, 17))

    def test_instantiate_is_idempotent_per_crop_pack(self, world):
        a = instantiate_pack(crop=world["crop"], user=world["owner"])
        b = instantiate_pack(crop=world["crop"], user=world["owner"])
        assert a.id == b.id
        assert CropStageSchedule.objects.filter(crop=world["crop"]).count() == 1

    def test_unknown_crop_without_pack_is_honest(self, tenant, db, world):
        crop = Crop.objects.create(
            tenant=tenant,
            organization=world["org"],
            facility=Facility.objects.get(tenant=tenant, name="Block A"),
            crop_type="quinoa",
            lot_ref="Q-1",
            planting_date=date(2026, 3, 1),
        )
        with pytest.raises(LookupError):
            instantiate_pack(crop=crop, user=world["owner"])

    def test_cacao_crop_instantiates_cacao_pack(self, tenant, db, world):
        # Shared code `cacao` (A2A freeze) resolves to the docs/29 cacao pack.
        crop = Crop.objects.create(
            tenant=tenant,
            organization=world["org"],
            facility=Facility.objects.get(tenant=tenant, name="Block A"),
            crop_type="cacao",
            variety="Nacional",
            lot_ref="CAC-2027-01",
            planting_date=date(2026, 3, 1),
        )
        schedule = instantiate_pack(crop=crop, user=world["owner"])
        assert schedule.pack_key == "cacao"
        assert schedule.pack_version == 1


# --- stage records (FR-SFT-142/143/144) ------------------------------------


@pytest.mark.django_db
class TestStageRecords:
    def test_record_stage_writes_real_activity_event(self, world):
        schedule = instantiate_pack(crop=world["crop"], user=world["owner"])
        record = record_stage(
            schedule=schedule,
            stage_key="ban_planting_establishment",
            user=world["owner"],
            occurred_on=date(2026, 2, 3),
            observations={"plant_population_per_ha": 2200},
        )
        assert record.status == CropStageRecord.STATUS_DONE
        assert record.event_id is not None
        event = Event.objects.get(id=record.event_id)
        # Pre-harvest pack stages are GLOBALG.A.P. agronomic activity records
        # (docs/29 §5.5 class `P`) — the `planting` CTE belongs to the crop
        # season creation in apps.farm.services.create_crop.
        assert event.cte_type == "agronomic_activity"
        assert event.kdes["field_id"] == "Block A"
        assert event.kdes["crop_variety"] == "Grand Naine"
        assert event.kdes["operation"] == "Planting & stand establishment"
        assert event.kdes["performed_by"] == "agri_owner"
        assert event.kdes["activity_date"] == "2026-02-03"

    def test_measured_values_are_required_never_fabricated(self, world):
        schedule = instantiate_pack(crop=world["crop"], user=world["owner"])
        # 'bunches' is not the required measured KDE — the harvest quantity is
        # missing and must NOT be invented.
        with pytest.raises(ValueError, match="harvest_quantity"):
            record_stage(
                schedule=schedule,
                stage_key="ban_harvest_bunch_cutting",
                user=world["owner"],
                occurred_on=date(2026, 12, 1),
                observations={"bunches": 240},
            )

    def test_harvest_stage_writes_harvest_cte(self, world):
        schedule = instantiate_pack(crop=world["crop"], user=world["owner"])
        record_stage(
            schedule=schedule,
            stage_key="ban_harvest_bunch_cutting",
            user=world["owner"],
            occurred_on=date(2026, 12, 1),
            observations={"harvest_quantity": 240, "unit": "bunches"},
        )
        record = schedule.records.get(stage_key="ban_harvest_bunch_cutting")
        assert record.status == CropStageRecord.STATUS_DONE
        event = Event.objects.get(id=record.event_id)
        assert event.cte_type == "harvest"
        assert event.kdes["harvest_date"] == "2026-12-01"
        assert event.kdes["harvest_quantity"] == 240
        assert event.kdes["batch_id"] == "BAN-2027-01"
        assert event.kdes["harvest_location"] == "Block A"
        # nursery stages still pending — the schedule is honest about gaps
        assert schedule.records.filter(status=CropStageRecord.STATUS_PENDING).count() == 15

    def test_cooling_stage_writes_cooling_cte_with_cold_chain_kdes(self, world):
        # REQ-13 acceptance: the cooling stage (docs/29 §5.5 class `C`) writes a
        # real `cooling` CTE carrying the measured cold-chain KDEs.
        schedule = instantiate_pack(crop=world["crop"], user=world["owner"])
        record_stage(
            schedule=schedule,
            stage_key="ban_palletizing_cooling",
            user=world["owner"],
            occurred_on=date(2026, 12, 1),
            observations={"temperature_c": 13.5, "duration_hours": 24},
        )
        record = schedule.records.get(stage_key="ban_palletizing_cooling")
        event = Event.objects.get(id=record.event_id)
        assert event.cte_type == "cooling"
        assert event.kdes["temperature_c"] == 13.5
        assert event.kdes["duration_hours"] == 24
        assert event.kdes["cooling_date"] == "2026-12-01"
        assert event.kdes["cooling_location"] == "Block A"

    def test_transformation_stage_links_input_and_output_lots(self, world):
        # docs/06 §6: transformation = input lots -> new lot (`processing`).
        schedule = instantiate_pack(crop=world["crop"], user=world["owner"])
        record_stage(
            schedule=schedule,
            stage_key="ban_ripening",
            user=world["owner"],
            occurred_on=date(2026, 12, 5),
            observations={"output_batch": "BAN-RIP-01", "ethylene_ppm": 100},
        )
        record = schedule.records.get(stage_key="ban_ripening")
        event = Event.objects.get(id=record.event_id)
        assert event.cte_type == "processing"
        assert event.kdes["input_batch"] == "BAN-2027-01"
        assert event.kdes["output_batch"] == "BAN-RIP-01"
        linked = set(EventLot.objects.filter(event=event).values_list("lot__lot_ref", flat=True))
        assert linked == {"BAN-2027-01", "BAN-RIP-01"}

    def test_unknown_stage_is_rejected(self, world):
        schedule = instantiate_pack(crop=world["crop"], user=world["owner"])
        with pytest.raises(ValueError):
            record_stage(
                schedule=schedule,
                stage_key="cac_fermentation",  # cacao stage, not in the banana pack
                user=world["owner"],
                occurred_on=date(2026, 2, 3),
            )

    def test_record_requires_membership(self, world):
        from django.contrib.auth.hashers import make_password

        from apps.identity.models import SomaUser

        stranger = SomaUser.objects.create(
            username="agri_stranger", tenant=world["tenant"], password=make_password("x")
        )
        schedule = instantiate_pack(crop=world["crop"], user=world["owner"])
        with pytest.raises(PermissionError):
            record_stage(
                schedule=schedule,
                stage_key="ban_planting_establishment",
                user=stranger,
                occurred_on=date(2026, 2, 3),
            )
