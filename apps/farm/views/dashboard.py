# SPDX-License-Identifier: Apache-2.0
"""Farm console dashboard (crop cards, stats, activity)."""
from __future__ import annotations

from datetime import date, datetime

from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect

from apps.directory.models import Facility
from apps.farm.models import Crop, FarmMembership
from apps.portal.console import (
    current_console_user as _current_user,
)
from apps.portal.console import (
    render_console as _render,
)

from ._common import _kernel_console_only, _memberships


@_kernel_console_only
def dashboard(request: HttpRequest) -> HttpResponse:
    user = _current_user(request)
    if user is None:
        return redirect("farm-login")
    from apps.farm import ui

    memberships = _memberships(user)
    farms = []
    crop_entries = []
    seen_crops: set[str] = set()
    for membership in memberships:
        org_crops = list(
            Crop.objects.filter(
                organization=membership.organization, is_active=True
            ).select_related("facility")
        )
        farms.append(
            {
                "organization": membership.organization,
                "role": membership.role,
                "crops": org_crops,
                "members": FarmMembership.objects.filter(
                    organization=membership.organization
                ).select_related("user"),
            }
        )
        for crop in org_crops:
            if crop.id in seen_crops:
                continue
            seen_crops.add(crop.id)
            events = ui.events_for_crop(crop)
            crop_entries.append(
                {
                    "crop": crop,
                    "profile": ui.profile_for(crop.crop_type),
                    "events": events,
                    "stage": ui.current_stage(ui.profile_for(crop.crop_type), events),
                }
            )

    all_events = [e for entry in crop_entries for e in entry["events"]]
    facilities = Facility.objects.filter(
        organization__in=[m.organization for m in memberships], is_active=True
    )

    stats = [
        {
            "ic": "🌱",
            "num": len(crop_entries),
            "lbl": "Active crops",
            "meta": f"across {len(farms)} farm{len(farms) != 1 and 's' or ''}",
        },
        {"ic": "🗺️", "num": facilities.count(), "lbl": "Parcels", "meta": "fields & blocks"},
        {
            "ic": "📓",
            "num": len(all_events),
            "lbl": "CTE events",
            "meta": "all recorded activities",
        },
        {
            "ic": "⚡",
            "num": sum(
                1
                for e in all_events
                if e.occurred_at and (date.today() - e.occurred_at.date()).days <= 30
            ),
            "lbl": "Last 30 days",
            "meta": "recent activity",
        },
    ]

    hour = datetime.now().hour
    greeting = "morning" if hour < 12 else ("afternoon" if hour < 18 else "evening")
    return _render(
        request,
        "farm/dashboard.html",
        {
            "user": user,
            "farms": farms,
            "nav": "farm",
            "stats": stats,
            "greeting": greeting,
            "distribution": ui.crop_distribution([e["crop"] for e in crop_entries]),
            "activity": ui.activity_series(all_events),
            "actions": ui.next_actions(crop_entries),
            "recent": sorted(
                all_events, key=lambda e: e.occurred_at or e.recorded_at, reverse=True
            )[:8],
        },
    )
