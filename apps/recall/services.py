# SPDX-License-Identifier: Apache-2.0
"""Recall services — bridge proposals (SFT-04 F8). Propose only; never issue
fiscal documents from Soma (ADR-SFT-003)."""
from __future__ import annotations

from apps.core.models import OutboxEntry
from apps.recall.models import Recall
from apps.traceability.models import Lot, LotRelation


def blast_radius(tenant, lot_refs, *, max_depth: int = 32) -> dict:
    """Trace the genealogy blast radius of a recall (FR-SFT-05, architect F-06).

    Walks LotRelation edges both ways from the given lots and returns every
    affected lot with its direction and depth:
    {"upstream": [...], "downstream": [...], "all": [...]} of
    {"lot_ref", "depth"} dicts. Cycle-safe (visited set), breadth-first.
    """
    seeds = list(Lot.objects.filter(tenant=tenant, lot_ref__in=lot_refs))
    seen = {lot.id for lot in seeds}
    result: dict[str, list[dict]] = {"upstream": [], "downstream": []}

    for direction, field, related in (
        ("upstream", "child", "parents"),   # child -> its parents (source lots)
        ("downstream", "parent", "children"),  # parent -> its children (derived lots)
    ):
        frontier = [(lot, 0) for lot in seeds]
        local_seen = set(seen)
        while frontier:
            current, depth = frontier.pop(0)
            if depth >= max_depth:
                continue
            for rel in (LotRelation.objects
                        .filter(tenant=tenant, **{field: current})
                        .select_related("parent", "child")):
                neighbor = rel.parent if field == "child" else rel.child
                if neighbor.id in local_seen:
                    continue
                local_seen.add(neighbor.id)
                result[direction].append({"lot_ref": neighbor.lot_ref, "depth": depth + 1})
                frontier.append((neighbor, depth + 1))

    result["all"] = result["upstream"] + result["downstream"]
    return result


def propose_credit_note(recall: Recall) -> OutboxEntry:
    """Queue a credit-note *proposal* for the Odoo bridge (F8)."""
    lots = list(recall.lots.values("lot_ref", "quantity", "unit"))
    return OutboxEntry.objects.create(
        tenant=recall.tenant,
        event_type="bridge.recall_proposal",
        payload={
            "recall_id": recall.id,
            "title": recall.title,
            "severity": recall.severity,
            "reason": recall.reason,
            "lots": lots,
            "action": "credit_note_proposal",
        },
    )
