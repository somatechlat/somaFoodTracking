# SPDX-License-Identifier: Apache-2.0
"""Farm services — crop lifecycle operations that write real CTE events.

Every activity (fertilize, irrigate, spray, harvest) is recorded through
`traceability.record_event`, so farm work lands in the same hash chain and the
same TrustQR consumer journey as every other traceability event.
"""
from __future__ import annotations

import uuid
from datetime import UTC, date, datetime

from apps.core.models import Tenant
from apps.directory.models import Organization
from apps.farm.models import Crop, FarmMembership
from apps.traceability.application.record_event import record_event
from apps.traceability.domain.events import EventEnvelope
from apps.traceability.models import Lot

# Activity kind -> CTE type and KDE builder. One place, no duplication (SFT-06).
ACTIVITY_CTES = {
    "fertilize": "input_application",
    "spray": "input_application",
    "irrigate": "irrigation",
    "harvest": "harvest",
}

ACTIVITY_INPUT_TYPES = {
    "fertilize": "fertilizer",
    "spray": "pesticide",
}


class FarmPermissionError(Exception):
    """Membership role does not allow the action."""


def membership_for(user, organization: Organization) -> FarmMembership | None:
    # Platform admins hold every permission on every farm: they act with owner
    # rights without needing a membership row (SomaUser.has_perm is_superuser).
    if getattr(user, "is_superuser", False):
        return FarmMembership(user=user, organization=organization, role=FarmMembership.ROLE_OWNER)
    return FarmMembership.objects.filter(user=user, organization=organization).first()


def create_crop(
    *,
    tenant: Tenant,
    user,
    organization: Organization,
    facility,
    crop_type: str,
    variety: str,
    lot_ref: str,
    planting_date: date,
    quantity_planted: float = 0,
    unit: str = "kg",
    area_hectares: float | None = None,
    responsible=None,
) -> Crop:
    """Register a new crop season and its planting CTE + traceability lot.

    MASTER-DATA-FIRST GATE (docs/22): a crop can only exist on top of the
    registries — the parcel must sit in a sector, the farm must have people,
    and a responsible person must be named. No process without masters.
    """
    membership = membership_for(user, organization)
    if membership is None or not membership.can_manage:
        raise FarmPermissionError("Only managers/owners can create crops")

    from apps.directory.models import Personnel, Sector

    if not Sector.objects.filter(organization=organization, is_active=True).exists():
        raise FarmPermissionError(
            "Master data missing: define at least one SECTOR for this farm first"
        )
    if facility.sector_id is None:
        raise FarmPermissionError("Master data missing: assign this parcel to a SECTOR first")
    if not Personnel.objects.filter(organization=organization, is_active=True).exists():
        raise FarmPermissionError("Master data missing: register the farm PEOPLE (personnel) first")
    if responsible is None:
        raise FarmPermissionError("Master data missing: name the responsible person for this crop")
    if responsible.organization_id != organization.id or not responsible.is_active:
        raise FarmPermissionError("Responsible person must be active on this farm")

    # Capability gate (docs/31 §10.2 rule 1): planting/sowing is a gated
    # operation under the cannabis scope (Lic. 2/3/4, AM 003-2025). Enforced
    # HERE at the command layer — refused with an explicit "license required
    # (Lic. N)" reason and an audited refusal BEFORE anything is written.
    # Non-cannabis crops have no requirements at all (docs/31 §10.1).
    from apps.directory.capability import require_capability

    gate_decision = require_capability(
        tenant,
        "planting_sowing",
        crop_key=crop_type,
        organization=organization,
        actor=f"user:{getattr(user, 'username', '')}",
    )

    lot, _ = Lot.objects.get_or_create(
        tenant=tenant,
        lot_ref=lot_ref,
        defaults={"organization": organization, "quantity": quantity_planted, "unit": unit},
    )
    crop = Crop.objects.create(
        tenant=tenant,
        organization=organization,
        facility=facility,
        crop_type=crop_type,
        variety=variety,
        lot=lot,
        lot_ref=lot_ref,
        planting_date=planting_date,
        quantity_planted=quantity_planted,
        unit=unit,
        area_hectares=area_hectares,
        created_by=user,
        responsible=responsible,
    )
    planting_kdes = {
        "farm_location": organization.name,
        "crop_type": crop_type,
        "crop_variety": variety,
        "field_id": facility.code or facility.name,
        "planting_date": planting_date.isoformat(),
    }
    if gate_decision.license_refs:
        # Rule 5: every gated event carries the license reference that
        # unlocked it (docs/31 §10.2).
        planting_kdes["license_ref"] = ",".join(gate_decision.license_refs)
    record_event(
        EventEnvelope(
            tenant_slug=tenant.slug,
            cte_type="planting",
            occurred_at=_iso(planting_date),
            kdes=planting_kdes,
            outputs=({"lot_ref": lot_ref, "qty": 1, "uom": "unit"},),
            source={"system": "farm_console"},
        ),
        idempotency_key=f"farm:{lot_ref}:planting:{planting_date.isoformat()}",
    )
    return crop


def log_activity(
    *,
    crop: Crop,
    user,
    kind: str,
    when: date,
    product_name: str = "",
    quantity: str = "",
    method: str = "",
    water_source: str = "",
    water_quantity: str = "",
    notes: str = "",
    submission_id: str = "",
) -> dict:
    """Record one farm activity as a CTE event (fertilize/irrigate/spray/harvest).

    Idempotency (architect F-20): the identity is (crop, kind, date, product,
    submission_id) — one rendered form equals one activity. Replays return the
    original event with `already_logged=True`; two real same-day sprays of the
    same product are two events (no silent data loss).
    """
    membership = membership_for(user, crop.organization)
    if membership is None or not membership.can_log:
        raise FarmPermissionError("Membership does not allow logging activities")

    cte_type = ACTIVITY_CTES.get(kind)
    if cte_type is None:
        raise ValueError(f"Unknown activity kind: {kind}")

    if kind == "irrigate":
        kdes = {
            "irrigation_method": method or "drip",
            "water_source": water_source or "unspecified",
            "irrigation_date": when.isoformat(),
            "water_quantity": water_quantity or "0",
        }
    elif kind == "harvest":
        kdes = {
            "harvest_date": when.isoformat(),
            "harvest_quantity": quantity or "0",
            "batch_id": crop.lot_ref,
            "harvest_location": crop.facility.code or crop.facility.name,
        }
        if notes:
            kdes["notes"] = notes
    else:  # fertilize / spray -> input_application
        kdes = {
            "input_type": ACTIVITY_INPUT_TYPES[kind],
            "product_name": product_name or "unspecified",
            "application_date": when.isoformat(),
            "quantity_applied": quantity or "0",
        }
        if notes:
            kdes["notes"] = notes

    idem_key = (
        f"farm:{crop.lot_ref}:{kind}:{when.isoformat()}:"
        f"{product_name}:{submission_id or uuid.uuid4().hex}"
    )
    from apps.traceability.models import Event

    existing = Event.objects.filter(tenant=crop.tenant, idempotency_key=idem_key).first()
    if existing is not None:
        # Honest replay (F-20): tell the console this was already logged —
        # never create a duplicate, never silently drop a second real activity.
        return {"kind": kind, "event_id": str(existing.id), "already_logged": True}

    event = record_event(
        EventEnvelope(
            tenant_slug=crop.tenant.slug,
            cte_type=cte_type,
            occurred_at=_iso(when),
            kdes=kdes,
            inputs=({"lot_ref": crop.lot_ref, "qty": 1, "uom": "unit"},),
            outputs=({"lot_ref": crop.lot_ref, "qty": 1, "uom": "unit"},),
            source={"system": "farm_console"},
        ),
        idempotency_key=idem_key,
    )

    if kind == "harvest":
        crop.status = Crop.STATUS_HARVESTED
        crop.save(update_fields=["status"])
    return {"kind": kind, "event_id": str(event.event_id), "already_logged": False}


def activity_counts(crop: Crop) -> dict:
    """Live counters for the crop card — derived from the CTE events themselves."""
    from apps.traceability.models import Event, EventLot

    event_ids = EventLot.objects.filter(lot=crop.lot).values_list("event_id", flat=True)
    events = Event.objects.filter(id__in=event_ids)
    counts = {"fertilized": 0, "sprayed": 0, "irrigated": 0, "harvested": 0}
    for event in events:
        kdes = event.kdes or {}
        if event.cte_type == "input_application":
            if kdes.get("input_type") == "fertilizer":
                counts["fertilized"] += 1
            elif kdes.get("input_type") == "pesticide":
                counts["sprayed"] += 1
        elif event.cte_type == "irrigation":
            counts["irrigated"] += 1
        elif event.cte_type == "harvest":
            counts["harvested"] += 1
    return counts


def _iso(when: date) -> str:
    dt = datetime(when.year, when.month, when.day, tzinfo=UTC)
    return dt.isoformat().replace("+00:00", "Z")
