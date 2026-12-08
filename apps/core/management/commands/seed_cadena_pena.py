# SPDX-License-Identifier: Apache-2.0
"""Create/normalize the CADENA PEÑA default test farm (FR-SFT-115, plan F1).

The reference farm for the whole platform: **CADENA PEÑA, RUC 1713488185001**
(medicinal plants). NON-DESTRUCTIVE: never renames, deactivates or edits other
farms; ``get_or_create`` on the (tenant, RUC) identity.

SRI facts (legal name, taxpayer type, status) come from the LIVE lookup through
Odoo (``l10n_ec.sri.ruc.service``). When the SRI cannot be reached the org is
still created from the operator-known facts (name + RUC) and the SRI fields are
left EMPTY with a loud warning — taxpayer data is never fabricated.
"""
from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.core.models import Tenant
from apps.directory.models import Organization
from apps.directory.sri import (
    SriLookupError,
    SriUnavailable,
    lookup_taxpayer,
    validate_identification,
)

CADENA_PENA_RUC = "1713488185001"
CADENA_PENA_NAME = "CADENA PEÑA"


class Command(BaseCommand):
    help = "Create/normalize CADENA PEÑA (RUC 1713488185001) as the default test farm."

    def add_arguments(self, parser):
        parser.add_argument("--tenant", default="soma-farms", help="tenant slug")
        parser.add_argument(
            "--owner-username",
            default="adrian",
            help="console login for the farm owner (real person, from the SRI razón social)",
        )
        parser.add_argument(
            "--owner-password",
            default="SomaFarm!2026",
            help="initial console password (operator-changeable)",
        )
        parser.add_argument(
            "--require-sri",
            action="store_true",
            help="fail hard when the live SRI lookup is unavailable (default: warn)",
        )

    def handle(self, *args, **options):
        tenant = Tenant.objects.filter(slug=options["tenant"], is_active=True).first()
        if tenant is None:
            raise CommandError(f"tenant '{options['tenant']}' not found")

        validation = validate_identification(CADENA_PENA_RUC)
        if not validation.valid:
            raise CommandError(f"the reference RUC is invalid?! {validation.errors}")

        org, created = Organization.objects.get_or_create(
            tenant=tenant,
            ruc=CADENA_PENA_RUC,
            defaults={"name": CADENA_PENA_NAME, "kind": Organization.KIND_FARM},
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"{'created' if created else 'normalized'} farm: {org.name} (RUC {org.ruc})"
            )
        )

        # Live SRI enrichment — or an honest, loud gap.
        try:
            info = lookup_taxpayer(CADENA_PENA_RUC)
        except SriLookupError as exc:
            raise CommandError(str(exc))
        except SriUnavailable as exc:
            if options["require_sri"]:
                raise CommandError(f"SRI lookup unavailable: {exc}")
            self.stdout.write(
                self.style.WARNING(
                    f"SRI lookup unavailable — leaving legal_name/taxpayer_type/sri_status "
                    f"EMPTY (nothing fabricated): {exc}"
                )
            )
        else:
            org.legal_name = info.legal_name
            org.taxpayer_type = info.tipo_contribuyente
            org.sri_status = info.estado
            org.sri_checked_at = timezone.now()
            org.save()
            self.stdout.write(
                self.style.SUCCESS(
                    f"SRI verified: {info.legal_name or '(no razón social)'} · "
                    f"{info.tipo_contribuyente or '?'} · {info.estado or '?'}"
                )
            )

        # Default console farm (F1) — set, never removing any other farm.
        previous = tenant.default_organization_id
        tenant.default_organization = org
        tenant.save(update_fields=["default_organization"])
        self.stdout.write(
            self.style.SUCCESS(f"default console farm set: {org.name} (was: {previous or 'none'})")
        )

        # Existing users of this tenant can see/open the farm (memberships are
        # additive): first farm of a user -> owner (they must manage something);
        # users who already have farms -> worker on this one.
        from apps.farm.models import FarmMembership
        from apps.identity.models import SomaUser

        owner_username = options["owner_username"]
        owner, owner_created = SomaUser.objects.get_or_create(
            username=owner_username,
            tenant=tenant,
            defaults={
                "display_name": org.legal_name or CADENA_PENA_NAME,
                "role": "farm_owner",
            },
        )
        if owner_created:
            # Real identity (SRI razón social); the password is an operator-set
            # bootstrap credential, printed once and changeable via the console.
            owner.set_password_checked(options["owner_password"])
            owner.save()
            self.stdout.write(
                self.style.SUCCESS(
                    f"console owner created: {owner.username} "
                    f"({owner.display_name}) — password: {options['owner_password']}"
                )
            )

        for user in SomaUser.objects.filter(tenant=tenant, is_active=True):
            _membership, made = FarmMembership.objects.get_or_create(
                user=user,
                organization=org,
                defaults={
                    "role": (
                        "owner"
                        if not FarmMembership.objects.filter(user=user).exists()
                        else "worker"
                    )
                },
            )
            if made:
                self.stdout.write(f"  membership: {user.username} -> {org.name}")
