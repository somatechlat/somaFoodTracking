# SPDX-License-Identifier: Apache-2.0
"""Sync captured sensor readings to the Voyant analysis engine.

    python manage.py sync_to_voyant [--org ORG_ID]

Only real captured readings are sent. With Voyant unconfigured this fails
loudly (fail closed) instead of silently pretending to sync.
"""
from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError

from apps.directory.models import Organization
from apps.sensors.sync import sync_all_to_voyant
from apps.sensors.voyant import VoyantError, VoyantNotConfigured


class Command(BaseCommand):
    help = "Push captured sensor readings to Voyant (analytics engine)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--org", dest="org_id", default="", help="Limit to one organization (farm) id"
        )

    def handle(self, *args, **options):
        org = None
        if options["org_id"]:
            org = Organization.objects.filter(id=options["org_id"]).first()
            if org is None:
                raise CommandError(f"organization {options['org_id']} not found")
        try:
            result = sync_all_to_voyant(organization=org)
        except VoyantNotConfigured as exc:
            raise CommandError(str(exc)) from exc
        except VoyantError as exc:
            raise CommandError(f"Voyant sync failed: {exc}") from exc
        self.stdout.write(
            self.style.SUCCESS(
                f"Synced {result['readings']} reading(s) across {result['sensors']} sensor(s) to Voyant."
            )
        )
