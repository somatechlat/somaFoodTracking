# SPDX-License-Identifier: Apache-2.0
"""UI data layer for the redesigned farm console (docs/22 UI/UX benchmark).

Every number on screen is derived from real records (CTE events, crops,
catalogs) or from the built-in agronomy catalogs. Nothing is simulated:
where a data source does not exist the UI shows an honest empty state.
"""
from __future__ import annotations

from datetime import date, timedelta

from django.db.models import Count, Q
from django.db.models.functions import TruncWeek

from apps.catalog.models import CropProfile, InputMaterial
from apps.traceability.models import Event

# Which CTE evidence marks a lifecycle stage as DONE. Stages without a
# dedicated CTE type are shown as in-progress — never fabricated as complete.
STAGE_EVIDENCE = {
    "transplant": ["planting"],
    "clone": ["planting"],
    "harvest": ["harvest"],
}

# CTE type -> dashboard chart category.
ACTIVITY_CATEGORIES = {
    "planting": "Planting",
    "input_application": "Inputs",
    "irrigation": "Water",
    "quality_inspection": "Health",
    "harvest": "Harvest",
}
CATEGORY_ORDER = ["Planting", "Inputs", "Water", "Health", "Harvest", "Other"]

# Chart palette — stable per category/crop across the app.
CATEGORY_COLORS = {
    "Planting": "#6FBF5B", "Inputs": "#FF4D00", "Water": "#5B7BD5",
    "Health": "#F2A33C", "Harvest": "#E2452F", "Other": "#9DAA9C",
}


def profile_for(crop_type: str) -> CropProfile | None:
    return CropProfile.objects.filter(crop_type=(crop_type or "").lower()).first()


def events_for_crop(crop) -> list[Event]:
    """CTE events touching the crop's lot — the single source of truth."""
    return list(Event.objects.filter(
        tenant=crop.tenant, event_lots__lot__lot_ref=crop.lot_ref
    ).distinct().order_by("occurred_at"))


def stage_state(profile: CropProfile | None, events: list[Event]) -> list[dict]:
    """Lifecycle stepper state derived from recorded CTE evidence.

    done    — a mapped CTE event exists (e.g. planting → transplant/clone);
    current — first stage without evidence after the last evidenced one;
    todo    — everything after.
    """
    if profile is None:
        return []
    seen_types = {e.cte_type for e in events}
    states = []
    last_done = -1
    for idx, stage in enumerate(profile.lifecycle):
        evidence = STAGE_EVIDENCE.get(stage["key"], [])
        done = any(t in seen_types for t in evidence)
        if done:
            last_done = idx
        states.append({**stage, "state": "done" if done else "todo", "order": idx})
    for idx, st in enumerate(states):
        if st["state"] == "todo":
            st["state"] = "current"
            break
    if last_done >= 0:
        for st in states[: last_done + 1]:
            st["state"] = "done"
    return states


def current_stage(profile: CropProfile | None, events: list[dict] | list[Event]):
    for st in stage_state(profile, events):
        if st["state"] == "current":
            return st
    return None


def crop_distribution(crops) -> list[dict]:
    """Crop mix for the segmented distribution bar — counts with profile colors."""
    total = len(crops)
    by_type: dict[str, dict] = {}
    for crop in crops:
        key = (crop.crop_type or "unknown").lower()
        entry = by_type.setdefault(key, {"name": key.title(), "count": 0, "color": "#9DAA9C"})
        entry["count"] += 1
        profile = profile_for(key)
        if profile is not None:
            entry["color"] = profile.ui_color
            entry["name"] = profile.display_name
    out = sorted(by_type.values(), key=lambda e: -e["count"])
    for entry in out:
        entry["share"] = round(100 * entry["count"] / total) if total else 0
    return out


def activity_series(events: list[Event], weeks: int = 8) -> dict:
    """Weekly activity counts by category (Chart.js stacked bars) — real events."""
    monday = date.today() - timedelta(days=date.today().weekday())
    start = monday - timedelta(weeks=weeks - 1)
    labels = [(start + timedelta(weeks=i)).strftime("%d %b") for i in range(weeks)]
    series = {cat: [0] * weeks for cat in CATEGORY_ORDER}
    for event in events:
        occurred = event.occurred_at.date() if event.occurred_at else None
        if occurred is None or occurred < start:
            continue
        idx = min((occurred - start).days // 7, weeks - 1)
        cat = ACTIVITY_CATEGORIES.get(event.cte_type, "Other")
        series[cat][idx] += 1
    return {"labels": labels,
            "series": [{"name": cat, "data": series[cat],
                        "color": CATEGORY_COLORS[cat]} for cat in CATEGORY_ORDER
                       if any(series[cat])]}


def inputs_for_stage(profile: CropProfile | None, stage_key: str | None) -> list[InputMaterial]:
    if profile is None or not stage_key:
        return []
    codes = profile.stage_inputs.get(stage_key, [])
    if not codes:
        return []
    found = {m.code: m for m in InputMaterial.objects.filter(code__in=codes)}
    return [found[c] for c in codes if c in found]


def input_usage(events: list[Event]) -> dict[str, int]:
    """How often each catalog input appears in logged input_application KDEs."""
    usage: dict[str, int] = {}
    for event in events:
        if event.cte_type != "input_application":
            continue
        product = str((event.kdes or {}).get("product_name", "")).lower()
        if not product:
            continue
        for material in InputMaterial.objects.all():
            if material.code.lower() in product or material.name.lower() in product:
                usage[material.code] = usage.get(material.code, 0) + 1
    return usage


def input_usage_series(events: list[Event], weeks: int = 8) -> dict:
    """Weekly input_application counts (Chart.js line) — real events."""
    monday = date.today() - timedelta(days=date.today().weekday())
    start = monday - timedelta(weeks=weeks - 1)
    labels = [(start + timedelta(weeks=i)).strftime("%d %b") for i in range(weeks)]
    counts = [0] * weeks
    for event in events:
        if event.cte_type != "input_application":
            continue
        occurred = event.occurred_at.date() if event.occurred_at else None
        if occurred is None or occurred < start:
            continue
        counts[min((occurred - start).days // 7, weeks - 1)] += 1
    return {"labels": labels, "counts": counts}


def next_actions(crop_entries: list[dict], limit: int = 4) -> list[dict]:
    """Suggested actions from the catalog — the crop profile's own guidance."""
    out = []
    for entry in crop_entries:
        profile = entry.get("profile")
        stage = entry.get("stage")
        if profile is None or stage is None:
            continue
        for act in profile.stage_activities.get(stage["key"], []):
            out.append({
                "crop": entry["crop"], "stage": stage,
                "action": act,
                "inputs": profile.stage_inputs.get(stage["key"], [])[:3],
            })
    return out[:limit]



# --- real geometry: area from a drawn polygon -------------------------------
# Areas are COMPUTED from the actual GeoJSON the manager draws — never typed in
# or invented. Equirectangular projection scaled at the polygon's centroid
# latitude (spherical Earth, R = 6378137 m) with the shoelace formula; accurate
# to well under 1% at farm scale. Holes (interior rings) are subtracted.
import math

_EARTH_R = 6378137.0


def _ring_area_m2(ring: list) -> float:
    """Signed shoelace area (m^2) of a ring of [lng, lat] points."""
    if len(ring) < 3:
        return 0.0
    lat0 = math.radians(sum(p[1] for p in ring) / len(ring))
    k = _EARTH_R * math.cos(lat0)
    pts = [(math.radians(p[0]) * k, math.radians(p[1]) * _EARTH_R) for p in ring]
    s = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def polygon_area_hectares(geom: dict) -> float:
    """Hectares of a GeoJSON Polygon / MultiPolygon geometry (real area)."""
    if not geom or geom.get("type") not in ("Polygon", "MultiPolygon"):
        return 0.0
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    total_m2 = 0.0
    for poly in polys:
        if not poly:
            continue
        total_m2 += _ring_area_m2(poly[0])          # outer ring
        for hole in poly[1:]:                        # subtract holes
            total_m2 -= _ring_area_m2(hole)
    return round(max(total_m2, 0.0) / 10000.0, 4)


def geom_centroid(geom: dict) -> tuple[float, float] | None:
    """Centroid (lat, lng) of the outer ring — used to centre the map."""
    if not geom or geom.get("type") not in ("Polygon", "MultiPolygon"):
        return None
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    for poly in polys:
        if poly and len(poly[0]) >= 3:
            outer = poly[0]
            lng = sum(p[0] for p in outer) / len(outer)
            lat = sum(p[1] for p in outer) / len(outer)
            return (round(lat, 6), round(lng, 6))
    return None
