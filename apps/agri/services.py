# SPDX-License-Identifier: Apache-2.0
"""Crop process-pack operations — schedules and real CTE-writing stage records.

Every stage record links to a real `traceability.record_event` event (the same
hash chain as the rest of the platform): progress is recorded, never simulated
(FR-SFT-143).

CTE binding (docs/29 §5.5 classes -> platform catalog types, docs/06 §6):

    P  -> agronomic_activity   GLOBALG.A.P. agronomic activity records; the
                               `planting` CTE itself is written when the crop
                               season is created (apps.farm.services.create_crop)
    H  -> harvest              21 CFR §1.1325(a)
    C  -> cooling              §1.1325(b) — cold-chain KDEs (REQ-13)
    IP -> packaging            §1.1330 — TLC assignment point
    T  -> processing           §1.1350 — input lot -> output lot
    S  -> shipment_dispatch    §1.1340
    R  -> product_receiving    §1.1345
    Q  -> quality_inspection   ISO 22000 / GLOBALG.A.P. quality record

Required CTE KDEs are resolved from REAL data (crop, facility, actor, date) or
from operator-measured ``observations``. When a measured value is missing the
record is REJECTED naming the missing keys — values are never fabricated.
"""
from __future__ import annotations

from datetime import UTC, date, datetime

from apps.agri.crop_packs import CropPack, get_pack
from apps.agri.models import CropStageRecord, CropStageSchedule
from apps.traceability.application.record_event import record_event
from apps.traceability.domain.catalog import CTE_TYPES
from apps.traceability.domain.events import EventEnvelope

#: docs/29 §5.5 stage-record class -> real traceability catalog CTE type.
CTE_CODE_TYPES = {
    "P": "agronomic_activity",
    "H": "harvest",
    "IP": "packaging",
    "Q": "quality_inspection",
    "C": "cooling",
    "S": "shipment_dispatch",
    "T": "processing",
    "R": "product_receiving",
    # Cannabis chains (research 2026-12-08): REC/DEST classes land on
    # `reconciliation` — the CTE catalog has no `destruction` type yet
    # (CAN-F3 gap-to-build ⏳, docs/31 §10.2 rule 6): destruction records fall
    # back to reconciliation events + witness evidence until it is added.
    "REC": "reconciliation",
    "DEST": "reconciliation",
}


class StagePermissionError(PermissionError):
    """The user is not a member of the crop's farm."""


def _iso(when: date) -> str:
    return datetime(when.year, when.month, when.day, tzinfo=UTC).isoformat().replace("+00:00", "Z")


def _pack_for(crop) -> CropPack:
    pack = get_pack(crop.crop_type)
    if pack is None:
        raise LookupError(
            f"no process pack for crop_type '{crop.crop_type}' — "
            "declare stages explicitly (generic_pack) or use banana/coffee/cacao"
        )
    return pack


def _assert_member(user, crop) -> None:
    from apps.farm.services import membership_for

    if user is None or membership_for(user, crop.organization) is None:
        raise StagePermissionError("farm membership required to record stages")


def instantiate_pack(*, crop, user) -> CropStageSchedule:
    """Instantiate the crop's process pack on this crop season (FR-SFT-141).

    Idempotent per (crop, pack, version): re-running returns the existing
    schedule. Raises LookupError when the crop has no pack."""
    _assert_member(user, crop)
    pack = _pack_for(crop)
    schedule, created = CropStageSchedule.objects.get_or_create(
        crop=crop,
        pack_key=pack.crop_key,
        pack_version=pack.version,
        defaults={"tenant": crop.tenant, "created_by": user},
    )
    if created:
        CropStageRecord.objects.bulk_create(
            [
                CropStageRecord(
                    tenant=crop.tenant,
                    schedule=schedule,
                    stage_key=stage.key,
                    stage_order=stage.order,
                )
                for stage in pack.stages
            ]
        )
    return schedule


# Required-KDE names derivable from real record data (never invented).
_KDE_DERIVATIONS = {
    "activity_date": "date",
    "harvest_date": "date",
    "cooling_date": "date",
    "processing_date": "date",
    "packaging_date": "date",
    "inspection_date": "date",
    "dispatch_datetime": "date",
    "receiving_date": "date",
    "receiving_datetime": "date",
    "delivery_datetime": "date",
    "farm_location": "organization",
    "harvest_location": "field",
    "cooling_location": "field",
    "dispatch_location": "field",
    "field_id": "field",
    "crop_type": "crop_type",
    "crop_variety": "crop_variety",
    "batch_id": "lot_ref",
    "product_lot_number": "lot_ref",
    "input_batch": "lot_ref",
    "batch": "lot_ref",
    "source_batch": "lot_ref",
    "operation": "stage_name",
    "processing_method": "stage_name",
    "performed_by": "username",
    "inspector_name": "username",
}


def _resolve_kdes(*, stage, schedule, user, occurred_on, observations):
    """Every required CTE KDE from real data or measured observations (FR-SFT-142)."""
    crop = schedule.crop
    observations = observations or {}
    context = {
        "date": occurred_on.isoformat(),
        "organization": crop.organization.name,
        "field": crop.facility.code or crop.facility.name,
        "crop_type": crop.crop_type,
        "crop_variety": crop.variety,
        "lot_ref": crop.lot_ref,
        "stage_name": stage.name,
        "username": user.username,
    }
    cte_type = CTE_CODE_TYPES[stage.cte_code]
    kdes = {
        # Identity/audit KDEs present on every stage event.
        "stage_key": stage.key,
        "stage_name": stage.name,
        "lot_ref": crop.lot_ref,
        "field_id": context["field"],
        "crop_type": crop.crop_type,
        "crop_variety": crop.variety,
    }
    missing = []
    for kde in CTE_TYPES[cte_type].required_kdes:
        value = observations.get(kde)
        if value is None or (isinstance(value, str) and not value.strip()):
            source = _KDE_DERIVATIONS.get(kde)
            value = context.get(source) if source else None
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(kde)
        else:
            kdes[kde] = value
    if missing:
        raise ValueError(
            f"stage '{stage.key}': CTE '{cte_type}' needs measured values for "
            f"{', '.join(missing)} — supply them in observations (never fabricated)"
        )
    for key, value in observations.items():
        kdes.setdefault(key, value)  # operator extras: notes, tools, crew, …
    return kdes, cte_type


def record_stage(
    *,
    schedule: CropStageSchedule,
    stage_key: str,
    user,
    occurred_on: date,
    observations: dict | None = None,
) -> CropStageRecord:
    """Record one stage's real execution and write its CTE event (FR-SFT-142/143).

    Control-parameter values arrive in ``observations`` as measured; required
    CTE KDEs are resolved from real data and those values — nothing is inferred
    or fabricated. Raises ValueError for an unknown stage or missing measured
    values, and StagePermissionError for a non-member."""
    _assert_member(user, schedule.crop)
    pack = get_pack(schedule.pack_key, version=schedule.pack_version)
    if pack is None:
        raise ValueError(f"unknown pack {schedule.pack_key}@{schedule.pack_version}")
    try:
        stage = pack.stage(stage_key)
    except KeyError:
        raise ValueError(f"stage '{stage_key}' is not in pack {pack.crop_key}") from None

    # Capability gate (docs/31 §10.2 rule 1): gated stages are enforced at THIS
    # command layer — API/console/mobile/AI all land here; the UI hiding is a
    # courtesy, never the control. Stages without an `operation` are ungated,
    # and non-cannabis crops have no requirements at all (docs/31 §10.1).
    gate_decision = None
    if stage.operation:
        from apps.directory.capability import require_capability

        gate_decision = require_capability(
            schedule.tenant,
            stage.operation,
            crop_key=schedule.crop.crop_type,
            organization=schedule.crop.organization,
            actor=f"user:{getattr(user, 'username', '')}",
        )

    kdes, cte_type = _resolve_kdes(
        stage=stage,
        schedule=schedule,
        user=user,
        occurred_on=occurred_on,
        observations=observations,
    )
    if gate_decision is not None and gate_decision.license_refs:
        # Rule 5: every gated event carries the license reference that
        # unlocked it — auditors reconstruct "which license permitted this".
        kdes["license_ref"] = ",".join(gate_decision.license_refs)

    record, _ = CropStageRecord.objects.get_or_create(
        schedule=schedule,
        stage_key=stage_key,
        defaults={
            "tenant": schedule.tenant,
            "stage_order": stage.order,
            "occurred_on": occurred_on,
            "observations": observations or {},
            "recorded_by": user,
            "status": CropStageRecord.STATUS_DONE,
        },
    )
    if record.event_id is None:
        crop = schedule.crop
        lot_row = {"lot_ref": crop.lot_ref, "qty": 1, "uom": "unit"}
        outputs = (
            ({"lot_ref": kdes["output_batch"], "qty": 1, "uom": "unit"},)
            if "output_batch" in kdes
            else (lot_row,)
        )
        envelope = EventEnvelope(
            tenant_slug=schedule.tenant.slug,
            cte_type=cte_type,
            occurred_at=_iso(occurred_on),
            kdes=kdes,
            inputs=(dict(lot_row),),
            outputs=outputs,
            source={"system": "agri_crop_pack", "stage": stage.key},
        )
        recorded = record_event(envelope, idempotency_key=f"stage:{schedule.id}:{stage.key}")
        record.event_id = recorded.event_id
        record.status = CropStageRecord.STATUS_DONE
        record.occurred_on = occurred_on
        record.observations = observations or {}
        record.recorded_by = user
        record.save()
    return record
