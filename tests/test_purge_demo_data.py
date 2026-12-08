# SPDX-License-Identifier: Apache-2.0
"""purge_demo_data — the live database holds REAL data only (FARM-4 reality rule).

Walkthrough/console-test residue must vanish completely: marked lots and their
hash-chained events, soft-deleted "Walkthrough *" masters, walkthrough crop
seasons and the audit rows of the purged records. Real records survive
untouched, and a purge that would break the hash chain (a surviving event
chaining onto a deleted one) is refused outright.
"""
from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from django.core.management import call_command

from apps.catalog.models import InputMaterial
from apps.core.models import AuditLog
from apps.directory.models import Facility, InputStock, Organization, Personnel, Resource, Sector
from apps.farm.models import Crop
from apps.sensors.models import Sensor, SensorType
from apps.traceability.domain.hashing import GENESIS_HASH, verify_chain
from apps.traceability.models import Event, EventLot, Lot

WALK_LOTS = ("WT-LOT-80226", "QR345", "FARM-LET-001", "FARM-TOM-001")


def _event(tenant, chain_index: int, lot, cte_type: str = "planting"):
    event = Event.objects.create(
        tenant=tenant,
        cte_type=cte_type,
        occurred_at=datetime(2026, 12, 8, tzinfo=UTC),
        kdes={},
        prev_hash=GENESIS_HASH,
        event_hash=hashlib.sha256(uuid.uuid4().bytes).hexdigest(),
        chain_index=chain_index,
    )
    EventLot.objects.create(event=event, lot=lot, side="output", quantity=Decimal(1), unit="kg")
    return event


@pytest.fixture()
def world(tenant, db):
    """One real farm with real masters, plus a full walkthrough residue set."""
    org = Organization.objects.create(tenant=tenant, name="CADENA PEÑA", kind="farm")

    # --- real records that MUST survive ------------------------------------
    real_lot = Lot.objects.create(
        tenant=tenant, lot_ref="REAL-LOT-1", quantity=Decimal(5), unit="kg"
    )
    real_sector = Sector.objects.create(tenant=tenant, organization=org, name="Real Ridge")
    real_block = Facility.objects.create(
        tenant=tenant, organization=org, sector=real_sector, name="Real Block 1"
    )
    real_person = Personnel.objects.create(tenant=tenant, organization=org, full_name="Real Worker")
    real_audit = AuditLog.objects.create(
        tenant=tenant,
        actor="user:test",
        action="facility_update",
        target=str(real_block.id),
        payload={"note": "real edit"},
    )

    # --- walkthrough residue ----------------------------------------------
    walk_lots = [
        Lot.objects.create(tenant=tenant, lot_ref=ref, quantity=Decimal(1), unit="kg")
        for ref in WALK_LOTS
    ]
    walk_events = [_event(tenant, index, lot) for index, lot in enumerate(walk_lots, start=13)]
    walk_sector = Sector.objects.create(
        tenant=tenant, organization=org, name="Walkthrough Ridge 80226 EDITED", is_active=False
    )
    walk_block = Facility.objects.create(
        tenant=tenant,
        organization=org,
        sector=walk_sector,
        name="Walkthrough Block 80226 EDITED",
        is_active=False,
    )
    walk_person = Personnel.objects.create(
        tenant=tenant,
        organization=org,
        full_name="Walkthrough Person 36875 EDITED",
        is_active=False,
    )
    walk_sensor_type = SensorType.objects.create(
        code="walk-sm", name="Walkthrough SM", metric_key="soil_moisture", unit="%"
    )
    walk_sensor = Sensor.objects.create(
        tenant=tenant,
        organization=org,
        external_id="eui-walk-1",
        name="Walkthrough Sensor 36875",
        sensor_type=walk_sensor_type,
        facility=walk_block,
        is_active=False,
    )
    walk_crop = Crop.objects.create(
        tenant=tenant,
        organization=org,
        facility=walk_block,
        crop_type="tomato",
        lot_ref="WT-LOT-80226",
        planting_date=datetime(2026, 12, 1).date(),
        is_active=False,
    )
    walk_audit = AuditLog.objects.create(
        tenant=tenant,
        actor="user:test",
        action="crop_delete",
        target=str(walk_crop.id),
        payload={"reason": "walkthrough"},
    )
    walk_resource = Resource.objects.create(
        tenant=tenant, organization=org, name="Walkthrough Resource EDITED", is_active=False
    )
    walk_material = InputMaterial.objects.create(
        code="BRV",
        name="Brown Rice Vinegar",
        system="organic",
        role="pest",
        materials="brown rice vinegar",
        application="foliar spray",
    )
    walk_stock = InputStock.objects.create(
        tenant=tenant,
        organization=org,
        material=walk_material,
        quantity=Decimal(11),
        uom="L",
        is_active=False,
    )
    AuditLog.objects.create(
        tenant=tenant,
        actor="user:adrian",
        action="input_stock_delete",
        target=str(walk_stock.id),
        payload={"reason": "walkthrough cleanup"},
    )
    AuditLog.objects.create(
        tenant=tenant,
        actor="user:maria",
        action="POST /farm/land",
        target="/farm/land",
        payload={"status": 302},
    )
    real_material = InputMaterial.objects.create(
        code="REALNP",
        name="Real Fertilizer",
        system="organic",
        role="nutrient",
        materials="compost",
        application="soil application",
    )
    real_stock = InputStock.objects.create(
        tenant=tenant,
        organization=org,
        material=real_material,
        quantity=Decimal(5),
        uom="kg",
        is_active=True,
    )
    return {
        "tenant": tenant,
        "org": org,
        "real_lot": real_lot,
        "real_sector": real_sector,
        "real_block": real_block,
        "real_person": real_person,
        "real_audit": real_audit,
        "walk_lots": walk_lots,
        "walk_events": walk_events,
        "walk_sector": walk_sector,
        "walk_block": walk_block,
        "walk_person": walk_person,
        "walk_sensor": walk_sensor,
        "walk_crop": walk_crop,
        "walk_audit": walk_audit,
        "walk_resource": walk_resource,
        "walk_stock_id": str(walk_stock.id),
        "real_stock_id": str(real_stock.id),
    }


@pytest.mark.django_db
class TestPurgeResidue:
    def test_dry_run_deletes_nothing(self, world):
        call_command("purge_demo_data")
        assert Lot.objects.filter(lot_ref__in=WALK_LOTS).count() == len(WALK_LOTS)
        assert Event.objects.count() == len(world["walk_events"])
        assert Crop.objects.filter(lot_ref="WT-LOT-80226").exists()
        assert InputStock.objects.filter(id=world["walk_stock_id"]).exists()

    def test_purge_removes_walkthrough_residue_and_keeps_real_records(self, world):
        call_command("purge_demo_data", "--yes")

        # residue gone
        assert not Lot.objects.filter(lot_ref__in=WALK_LOTS).exists()
        assert Event.objects.count() == 0
        assert not Crop.objects.filter(lot_ref="WT-LOT-80226").exists()
        assert not Facility.objects.filter(name__startswith="Walkthrough").exists()
        assert not Sector.objects.filter(name__startswith="Walkthrough").exists()
        assert not Personnel.objects.filter(full_name__startswith="Walkthrough").exists()
        assert not Sensor.objects.filter(name__startswith="Walkthrough").exists()
        assert not Resource.objects.filter(name__startswith="Walkthrough").exists()
        assert not InputStock.objects.filter(id=world["walk_stock_id"]).exists()
        assert not AuditLog.objects.filter(target=str(world["walk_crop"].id)).exists()
        assert not AuditLog.objects.filter(target=world["walk_stock_id"]).exists()
        assert not AuditLog.objects.filter(actor="user:maria").exists()

        # real records survive untouched
        assert Lot.objects.filter(lot_ref="REAL-LOT-1").exists()
        assert Facility.objects.filter(name="Real Block 1").exists()
        assert Sector.objects.filter(name="Real Ridge").exists()
        assert Personnel.objects.filter(full_name="Real Worker").exists()
        assert InputStock.objects.filter(id=world["real_stock_id"]).exists()
        assert AuditLog.objects.filter(target=str(world["real_block"].id)).exists()

    def test_purge_leaves_empty_valid_genesis_chain(self, world):
        call_command("purge_demo_data", "--yes")
        assert Event.objects.count() == 0
        assert verify_chain([]) is True

    def test_purge_is_idempotent(self, world):
        call_command("purge_demo_data", "--yes")
        call_command("purge_demo_data", "--yes")
        assert Event.objects.count() == 0
        assert Lot.objects.filter(lot_ref="REAL-LOT-1").exists()


@pytest.mark.django_db
class TestChainGuard:
    def test_purge_refuses_when_survivor_chains_onto_synthetic_event(self, world):
        # a "real" event chained directly onto the last walkthrough event
        synthetic = world["walk_events"][0]
        survivor = Event.objects.create(
            tenant=world["tenant"],
            cte_type="harvest",
            occurred_at=datetime(2026, 12, 8, tzinfo=UTC),
            kdes={},
            prev_hash=world["walk_events"][-1].event_hash,
            event_hash=hashlib.sha256(uuid.uuid4().bytes).hexdigest(),
            chain_index=17,
        )

        call_command("purge_demo_data", "--yes")

        # nothing was deleted — deleting would have broken the hash chain
        assert Event.objects.filter(id=synthetic.id).exists()
        assert Event.objects.filter(id=survivor.id).exists()
