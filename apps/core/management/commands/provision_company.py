# SPDX-License-Identifier: Apache-2.0
"""Provision one company tenant from the command line (WS-PROD).

The SAME domain engine the SYS ADMIN wizard calls (apps.core.provisioning) —
one write path, fully idempotent and audited. Example:

    python manage.py provision_company \
        --ruc 1793125212001 --legal-name "CANNACHAIN S.A.S." \
        --crop cannabis:hemp --crop cacao \
        --license lic_3:MAG-AGRO-2026-0031:MAG \
        --feature pos=on --feature cannabis=on \
        --thc hemp=0.3 \
        --owner-username cannachain_owner --owner-email ops@cannachain.ec

Credential delivery follows the real SMTP seam: sent when SOMA_SMTP_* is
configured, printed to the console when not (documented fallback), reported as
FAILED when the relay is unreachable — success is never faked.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from django.core.management.base import BaseCommand, CommandError

from apps.core.provisioning import (
    CompanyProvisionSpec,
    CropSpec,
    LicenseSpec,
    OwnerSpec,
    ProvisioningError,
    ThcSpec,
    provision_company,
)


def _parse_crop(value: str) -> CropSpec:
    crop_key, _, segment = value.partition(":")
    return CropSpec(crop_key=crop_key.strip(), segment=segment.strip())


def _parse_license(value: str) -> LicenseSpec:
    parts = value.split(":")
    if len(parts) < 2:
        raise CommandError(f"--license needs 'code:number[:issuer]' — got {value!r}")
    return LicenseSpec(
        license_type=parts[0].strip(),
        number=parts[1].strip(),
        issuer=parts[2].strip() if len(parts) > 2 else "",
    )


def _parse_thc(value: str) -> ThcSpec:
    segment, _, limit = value.partition("=")
    try:
        return ThcSpec(segment=segment.strip(), limit=Decimal(limit.strip()))
    except (InvalidOperation, ValueError) as exc:
        raise CommandError(f"--thc needs 'segment=limit' — got {value!r}") from exc


def _parse_feature(value: str) -> tuple[str, bool]:
    feature, _, state = value.partition("=")
    state = state.strip().lower()
    if state not in ("on", "off", "1", "0", "true", "false"):
        raise CommandError(f"--feature needs 'key=on|off' — got {value!r}")
    return feature.strip(), state in ("on", "1", "true")


class Command(BaseCommand):
    help = "Create or re-provision one company tenant (multi-crop, licenses, features, owner)."

    def add_arguments(self, parser):
        parser.add_argument("--ruc", required=True, help="Ecuadorian RUC (13 digits)")
        parser.add_argument("--legal-name", required=True, help="Legal name (razón social)")
        parser.add_argument("--industry", default="agriculture", help="Primary vertical key")
        parser.add_argument("--secondary-vertical", action="append", default=[], dest="secondaries")
        parser.add_argument("--erp-ref", default="", help="Odoo res.partner id (anchor)")
        parser.add_argument(
            "--crop",
            action="append",
            default=[],
            dest="crops",
            help="Crop system 'key[:segment]' (repeatable) — e.g. cannabis:hemp, cacao",
        )
        parser.add_argument(
            "--license",
            action="append",
            default=[],
            dest="licenses",
            help="AM 003-2025 license 'code:number[:issuer]' (repeatable)",
        )
        parser.add_argument(
            "--feature", action="append", default=[], dest="features", help="key=on|off"
        )
        parser.add_argument(
            "--thc", action="append", default=[], dest="thc", help="segment=limit (strict <)"
        )
        parser.add_argument("--owner-username", default="", help="First user (owner role)")
        parser.add_argument("--owner-email", default="", help="Where the invite is delivered")
        parser.add_argument("--actor", default="cli:provision_company", help="Audit actor")

    def handle(self, *args, **options):
        owner = None
        if options["owner_username"]:
            owner = OwnerSpec(
                username=options["owner_username"], email=options["owner_email"] or ""
            )
        spec = CompanyProvisionSpec(
            ruc=options["ruc"],
            legal_name=options["legal_name"],
            industry=options["industry"],
            secondary_verticals=tuple(options["secondaries"]),
            erp_ref=options["erp_ref"],
            crops=tuple(_parse_crop(v) for v in options["crops"]),
            licenses=tuple(_parse_license(v) for v in options["licenses"]),
            features=dict(_parse_feature(v) for v in options["features"]),
            thc_thresholds=tuple(_parse_thc(v) for v in options["thc"]),
            owner=owner,
            actor=options["actor"],
        )
        try:
            result = provision_company(spec)
        except ProvisioningError as exc:
            raise CommandError(str(exc)) from exc

        verb = "PROVISIONED (new tenant)" if result.created else "RE-PROVISIONED (idempotent)"
        self.stdout.write(f"{verb}: {result.organization.legal_name} — RUC {spec.ruc}")
        self.stdout.write(f"  tenant:     {result.tenant.name} ({result.tenant.slug})")
        self.stdout.write(
            f"  changes:    {', '.join(result.changes) or '(none — already current)'}"
        )
        if result.owner is not None:
            self.stdout.write(f"  owner:      {result.owner.username} ({result.owner.email})")
        if result.invite is not None:
            self.stdout.write(
                f"  invite:     {result.invite.mode.upper()} — {result.invite.detail}"
            )
            if result.invite.error:
                self.stderr.write(f"  delivery FAILED: {result.invite.error}")
