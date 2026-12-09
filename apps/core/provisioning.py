# SPDX-License-Identifier: Apache-2.0
"""Company-driven provisioning engine (docs/31 §1.6, docs/32 SCR-SFT-16, DEC-L5/L6).

`provision_company` is the ONE write path behind the SYS ADMIN tenant wizard and
the `provision_company` management command. Given a company spec (RUC + legal
identity, industry verticals, crop systems, cannabis licenses, feature toggles,
THC thresholds, first user) it creates or re-provisions the whole tenant:

* one RUC = one tenant (RUC-boundary invariant — every created row carries the
  tenant + RUC scope);
* one process pack per selected crop system (multi-crop, data-driven — cannabis
  provisions its `hmp_*`/`can_*` chains per segment);
* cannabis license overlay + capability gates (AM 003-2025 — exactly seven
  license types, NO transport license);
* feature toggles (docs/32 §1.3) and per-segment THC thresholds;
* the first user with the owner role + credential hand-off (real SMTP seam,
  console fallback when unconfigured — never faked).

Idempotent end to end: re-running with the same spec is a no-op (same rows,
same owner, no duplicates); edits add/remove crops and licenses idempotently,
soft-removing (never deleting) and auditing every change — history is never
retro-deleted.

Real-data honesty (SFT-32 §7.3): this engine performs NO network I/O and never
invents company facts. Live SRI/Odoo lookups happen in the wizard's explicit
lookup step; whatever could not be verified stays EMPTY.
"""
from __future__ import annotations

import re
import secrets
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from django.db import transaction
from django.utils.text import slugify

from apps.agri.crop_packs import CANNABIS_SEGMENTS, CROP_SYSTEMS, packs_for
from apps.agri.models import TenantCrop
from apps.agri.thc import configure_thc_limit
from apps.core.features import FEATURE_KEYS, set_feature
from apps.core.mailer import InviteDelivery, deliver_invite, load_mail_config
from apps.core.models import Tenant
from apps.directory.license_catalog import LICENSE_TYPE_BY_CODE
from apps.directory.models import License, Organization
from apps.directory.sri import validate_identification
from apps.identity.models import SomaUser


class ProvisioningError(RuntimeError):
    """The spec cannot be provisioned as given — nothing is half-created."""


class CannabisLicenseRequired(ProvisioningError):
    """A cannabis crop system is selected but no license type was chosen."""


class RucBoundaryError(ProvisioningError):
    """The RUC does not belong to this tenant (one RUC = one tenant)."""


@dataclass(frozen=True)
class CropSpec:
    """One selected crop system (multi-crop, docs/31 §10.1)."""

    crop_key: str
    segment: str = ""  # cannabis segments only: hemp / medicinal / adult_use


@dataclass(frozen=True)
class LicenseSpec:
    """One selected AM 003-2025 license type with its per-license fields."""

    license_type: str  # lic_1 … lic_7 (the EXACT catalog)
    number: str
    issuer: str = ""
    jurisdiction: str = ""
    issued_on: date | None = None
    expires_on: date | None = None


@dataclass(frozen=True)
class OwnerSpec:
    """The company's first user (owner role)."""

    username: str
    email: str = ""
    display_name: str = ""
    role: str = "tenant_admin"


@dataclass(frozen=True)
class ThcSpec:
    """One per-segment THC threshold (strict value < limit, CAN-F5)."""

    segment: str
    limit: Decimal


@dataclass(frozen=True)
class CompanyProvisionSpec:
    """Everything the wizard collects, in provisionable form."""

    ruc: str
    legal_name: str
    industry: str = "agriculture"
    crops: Sequence[CropSpec] = ()
    licenses: Sequence[LicenseSpec] = ()
    features: Mapping[str, bool] = field(default_factory=dict)
    thc_thresholds: Sequence[ThcSpec] = ()
    owner: OwnerSpec | None = None
    actor: str = ""
    erp_ref: str = ""
    secondary_verticals: Sequence[str] = ()
    # Live-verified SRI facts — EMPTY when the lookup was unavailable. Never
    # invented (SFT-32 §7.3).
    sri_status: str = ""
    taxpayer_type: str = ""


@dataclass(frozen=True)
class ProvisionResult:
    """What happened — the wizard report renders exactly this."""

    created: bool
    tenant: Tenant
    organization: Organization
    owner: SomaUser | None
    invite: InviteDelivery | None
    changes: tuple[str, ...] = ()


def _audit(tenant: Tenant, action: str, target: str, payload: dict) -> None:
    from apps.core.models import AuditLog

    AuditLog.objects.create(
        tenant=tenant,
        actor=payload.get("actor", ""),
        action=action,
        target=target,
        payload={k: v for k, v in payload.items() if k != "actor"},
    )


def assert_ruc_boundary(tenant: Tenant, ruc: str) -> Organization:
    """RUC-boundary invariant: the RUC must be anchored to THIS tenant.

    Returns the anchoring organization. Raises RucBoundaryError when the RUC is
    anchored to another tenant (or to nobody)."""
    rows = list(Organization.objects.filter(ruc=ruc))
    if not rows:
        raise RucBoundaryError(f"RUC {ruc} is not anchored to any organization")
    org = rows[0]
    if org.tenant_id != tenant.id:
        raise RucBoundaryError(
            f"RUC {ruc} is anchored to another tenant — one RUC = one tenant "
            "(RUC-boundary invariant)"
        )
    return org


def _validate_ruc(ruc: str) -> str:
    validation = validate_identification(ruc)
    if not validation.valid or validation.id_type != "ruc":
        raise ProvisioningError(
            f"invalid RUC {ruc!r}: {'; '.join(validation.errors) or 'not a 13-digit RUC'}"
        )
    return validation.digits


def _validate_spec(spec: CompanyProvisionSpec) -> tuple[str, ...]:
    """Validate the whole spec up front — nothing is written for a bad spec.

    Returns the selected cannabis segments."""
    _validate_ruc(spec.ruc)
    if not (spec.legal_name or "").strip():
        raise ProvisioningError("legal_name is required (never invented — typed by the operator)")
    cannabis_segments: list[str] = []
    for crop in spec.crops:
        system = CROP_SYSTEMS.get(crop.crop_key)
        if system is None:
            raise ProvisioningError(
                f"unknown crop system {crop.crop_key!r} — known: {sorted(CROP_SYSTEMS)}"
            )
        if system.is_cannabis:
            segment = crop.segment or "hemp"
            if segment not in system.segments:
                raise ProvisioningError(
                    f"unknown cannabis segment {segment!r} — known: {system.segments}"
                )
            cannabis_segments.append(segment)
        elif crop.segment:
            raise ProvisioningError(
                f"crop {crop.crop_key!r} is not cannabis — segments do not apply "
                "(non-cannabis crops have ZERO license/segment concepts, docs/31 §10.1)"
            )
    seen_numbers: set[str] = set()
    for lic in spec.licenses:
        if lic.license_type not in LICENSE_TYPE_BY_CODE:
            raise ProvisioningError(
                f"unknown license type {lic.license_type!r} — AM 003-2025 defines exactly "
                "seven types (lic_1 … lic_7); no transport license exists and none may "
                "be invented"
            )
        if not (lic.number or "").strip():
            raise ProvisioningError(f"license {lic.license_type} needs its real license number")
        if lic.number in seen_numbers:
            raise ProvisioningError(f"duplicate license number {lic.number!r} in spec")
        seen_numbers.add(lic.number)
    if cannabis_segments and not spec.licenses:
        raise CannabisLicenseRequired(
            "cannabis is selected: at least one AM 003-2025 license type is REQUIRED "
            "(Lic. 1-7 — there is no transport license). Fill the license number of the "
            "types the company holds."
        )
    for feature in spec.features:
        if feature not in FEATURE_KEYS:
            raise ProvisioningError(f"unknown feature {feature!r} — known: {FEATURE_KEYS}")
    for thc in spec.thc_thresholds:
        if thc.segment not in CANNABIS_SEGMENTS:
            raise ProvisioningError(
                f"unknown cannabis segment {thc.segment!r} for a THC threshold — "
                f"known: {CANNABIS_SEGMENTS}"
            )
        if not (Decimal(0) < thc.limit <= Decimal("1.0")):
            raise ProvisioningError(
                f"THC limit {thc.limit} out of range for segment {thc.segment!r} "
                "(Ecuador rule: > 0 and <= 1.0)"
            )
    return tuple(cannabis_segments)


def _tenant_slug(legal_name: str, ruc: str) -> str:
    base = slugify(f"{legal_name} {ruc}") or f"tenant-{ruc}"
    slug = base
    n = 2
    while Tenant.objects.filter(slug=slug).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug


def _sync_crops(tenant: Tenant, spec: CompanyProvisionSpec, changes: list[str]) -> bool:
    """Idempotent add/remove of crop systems (multi-crop). Returns has-cannabis."""
    has_cannabis = False
    wanted: set[tuple[str, str]] = set()
    for crop in spec.crops:
        system = CROP_SYSTEMS[crop.crop_key]
        segment = (crop.segment or "hemp") if system.is_cannabis else ""
        wanted.add((crop.crop_key, segment))
        has_cannabis = has_cannabis or system.is_cannabis
        pack_keys = [pack.crop_key for pack in packs_for(crop.crop_key, segment)]
        row, created = TenantCrop.objects.get_or_create(
            tenant=tenant,
            crop_key=crop.crop_key,
            segment=segment,
            defaults={
                "crop_name": system.name,
                "pack_keys": pack_keys,
                "is_active": True,
            },
        )
        if created:
            changes.append(f"crop:{crop.crop_key}:{segment}:added")
        else:
            updates = []
            if row.pack_keys != pack_keys:
                row.pack_keys = pack_keys
                updates.append("packs")
            if not row.is_active:
                row.is_active = True
                updates.append("reactivated")
            if updates:
                row.save()
                changes.append(f"crop:{crop.crop_key}:{segment}:{'+'.join(updates)}")
    for row in TenantCrop.objects.filter(tenant=tenant, is_active=True):
        if (row.crop_key, row.segment) not in wanted:
            row.is_active = False
            row.save()
            changes.append(f"crop:{row.crop_key}:{row.segment}:removed")
    return has_cannabis


def _sync_licenses(
    tenant: Tenant, org: Organization, spec: CompanyProvisionSpec, changes: list[str]
) -> None:
    """Idempotent license overlay — soft-remove what the spec no longer selects."""
    wanted: set[str] = set()
    for lic in spec.licenses:
        wanted.add(lic.number)
        _row, created = License.objects.update_or_create(
            tenant=tenant,
            organization=org,
            number=lic.number,
            defaults={
                "license_type": lic.license_type,
                "issuer": lic.issuer,
                "jurisdiction": lic.jurisdiction,
                "issued_on": lic.issued_on,
                "expires_on": lic.expires_on,
                "is_active": True,
            },
        )
        changes.append(f"license:{lic.license_type}:{lic.number}:{'added' if created else 'kept'}")
    for row in License.objects.filter(tenant=tenant, organization=org, is_active=True):
        if row.number not in wanted:
            row.is_active = False
            row.save()
            changes.append(f"license:{row.license_type}:{row.number}:removed")


def _sync_features(
    tenant: Tenant, spec: CompanyProvisionSpec, has_cannabis: bool, changes: list[str]
) -> None:
    for feature in FEATURE_KEYS:
        if feature in spec.features:
            enabled = bool(spec.features[feature])
        elif feature == "cannabis":
            enabled = has_cannabis  # the cannabis overlay follows the crop selection
        else:
            enabled = False
        set_feature(tenant, feature, enabled, actor=spec.actor)
        changes.append(f"feature:{feature}:{'on' if enabled else 'off'}")


def _sync_thc(tenant: Tenant, spec: CompanyProvisionSpec, changes: list[str]) -> None:
    for thc in spec.thc_thresholds:
        configure_thc_limit(tenant, thc.segment, thc.limit, actor=spec.actor)
        changes.append(f"thc:{thc.segment}<{thc.limit}")


def _generate_password() -> str:
    """A first credential that passes the platform policy by construction
    (>= 12 chars, 3 of 4 classes — apps/identity/passwords.py)."""
    return "Soma#2026!" + secrets.token_hex(6)


def _sync_owner(
    tenant: Tenant, org: Organization, spec: CompanyProvisionSpec, changes: list[str]
) -> tuple[SomaUser | None, InviteDelivery | None]:
    """Create-or-link the first user with the owner role + credential hand-off."""
    if spec.owner is None:
        return None, None
    owner = spec.owner
    user = SomaUser.objects.filter(username=owner.username).first()
    invite: InviteDelivery | None = None
    if user is not None and user.tenant is not None and user.tenant.id != tenant.id:
        raise ProvisioningError(
            f"username {owner.username!r} already belongs to another tenant "
            "(never re-pointed — RUC boundary)"
        )
    if user is None:
        password = _generate_password()
        user = SomaUser(
            username=owner.username,
            email=owner.email,
            display_name=owner.display_name,
            tenant=tenant,
            role=owner.role,
        )
        user.set_password_checked(password)
        user.save()
        changes.append(f"user:{owner.username}:created")
        invite = deliver_invite(
            to=owner.email,
            username=owner.username,
            temporary_password=password,
            config=load_mail_config(),
            headline=f"Welcome to SomaFoodTracking — {spec.legal_name}.",
        )
    else:
        changed = False
        if owner.email and user.email != owner.email:
            user.email = owner.email
            changed = True
        if user.tenant is None or user.tenant.id != tenant.id:
            user.tenant = tenant
            changed = True
        if changed:
            user.save()
        changes.append(f"user:{owner.username}:kept")
    from apps.farm.models import FarmMembership

    _membership, created = FarmMembership.objects.get_or_create(
        user=user, organization=org, defaults={"role": FarmMembership.ROLE_OWNER}
    )
    if created:
        changes.append(f"membership:{owner.username}:owner")
    return user, invite


def _norm_name(name: str) -> str:
    return re.sub(r"\s+", " ", (name or "").strip().lower())


@transaction.atomic
def provision_company(spec: CompanyProvisionSpec) -> ProvisionResult:
    """Create or re-provision one company tenant — idempotent, audited, honest."""
    ruc = _validate_ruc(spec.ruc)
    cannabis_segments = _validate_spec(spec)

    # RUC-boundary invariant (one RUC = one tenant): the engine may only ever
    # touch the tenant that anchors this RUC — and only when the anchored
    # company identity matches. A RUC registered under another company is a
    # boundary violation, never a re-link.
    anchored = Organization.objects.filter(ruc=ruc).first()
    if anchored is not None:
        anchored_name = _norm_name(anchored.legal_name or anchored.name)
        if anchored_name != _norm_name(spec.legal_name):
            raise RucBoundaryError(
                f"RUC {ruc} is already anchored to another company "
                f"({(anchored.legal_name or anchored.name)!r}) — one RUC = one tenant; "
                "refusing to re-point it"
            )
        tenant = anchored.tenant
        created = False
        assert_ruc_boundary(tenant, ruc)
    else:
        tenant = Tenant.objects.create(
            name=spec.legal_name.strip(),
            slug=_tenant_slug(spec.legal_name, ruc),
            overlay=Tenant.OVERLAY_CANNABIS if cannabis_segments else Tenant.OVERLAY_NONE,
            primary_vertical=spec.industry,
            secondary_verticals=list(spec.secondary_verticals),
        )
        created = True

    org = Organization.objects.filter(tenant=tenant, ruc=ruc).first()
    if org is None:
        org = Organization.objects.create(
            tenant=tenant,
            name=spec.legal_name.strip(),
            kind=Organization.KIND_FARM,
            ruc=ruc,
            legal_name=spec.legal_name.strip(),
            erp_ref=spec.erp_ref,
            taxpayer_type=spec.taxpayer_type,
            sri_status=spec.sri_status,
        )
        org_changes = ["organization:created"]
    else:
        org_changes = []
        if spec.legal_name and org.legal_name != spec.legal_name.strip():
            org.legal_name = spec.legal_name.strip()
            org_changes.append("organization:legal_name")
        if spec.erp_ref and org.erp_ref != spec.erp_ref:
            org.erp_ref = spec.erp_ref
            org_changes.append("organization:erp_ref")
        if spec.sri_status and org.sri_status != spec.sri_status:
            org.sri_status = spec.sri_status
            org.taxpayer_type = spec.taxpayer_type
            org_changes.append("organization:sri")
        if org_changes:
            org.save()

    changes: list[str] = list(org_changes)
    if not created and tenant.primary_vertical != spec.industry:
        tenant.primary_vertical = spec.industry
        tenant.save(update_fields=["primary_vertical"])
        changes.append("industry:updated")

    has_cannabis = _sync_crops(tenant, spec, changes)
    _sync_licenses(tenant, org, spec, changes)
    _sync_features(tenant, spec, has_cannabis, changes)
    _sync_thc(tenant, spec, changes)
    owner, invite = _sync_owner(tenant, org, spec, changes)

    _audit(
        tenant,
        "provision_company.create" if created else "provision_company.update",
        f"ruc:{ruc}",
        {
            "ruc": ruc,
            "legal_name": spec.legal_name,
            "changes": changes,
            "invite_mode": invite.mode if invite is not None else "",
            "actor": spec.actor,
        },
    )
    return ProvisionResult(
        created=created,
        tenant=tenant,
        organization=org,
        owner=owner,
        invite=invite,
        changes=tuple(changes),
    )
