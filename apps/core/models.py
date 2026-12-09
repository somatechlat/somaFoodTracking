# SPDX-License-Identifier: Apache-2.0
"""Shared kernel models: Tenant, AuditLog, OutboxEntry (SFT-03 §5, SFT-09 §3)."""
from __future__ import annotations

from django.db import models
from django.utils import timezone

from apps.core.ulids import prefixed_id


def _gen_aud_id() -> str:
    return prefixed_id("aud")


def _gen_out_id() -> str:
    return prefixed_id("out")


def _gen_tenant_id() -> str:
    return prefixed_id("tenant")


class Tenant(models.Model):
    """One tenant = one Odoo database (SFT-04 §3). Crop overlay is data, never schema (FR-SFT-07)."""

    OVERLAY_NONE = ""
    OVERLAY_CANNABIS = "cannabis"
    OVERLAY_CHOICES = [
        (OVERLAY_NONE, "None (FoodTraze model)"),
        (OVERLAY_CANNABIS, "Cannabis (OpenTHC overlay)"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_tenant_id, editable=False)
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    overlay = models.CharField(
        max_length=32, choices=OVERLAY_CHOICES, default=OVERLAY_NONE, blank=True
    )
    # Company identity (wizard, docs/31 §1.6): the tenant-creation wizard records
    # the primary industry vertical + 0..N secondaries (module set = union).
    primary_vertical = models.CharField(max_length=64, blank=True)
    secondary_verticals = models.JSONField(
        default=list, blank=True, help_text="Secondary industry vertical keys (docs/31 §1.2)"
    )
    odoo_database = models.CharField(
        max_length=100, blank=True, help_text="Odoo DB name (= tenant anchor)"
    )
    default_organization = models.ForeignKey(
        "directory.Organization",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Default console farm (FR-SFT-116) — used when no ?org= is given",
    )
    # Django creates the FK attname at runtime; declared for type checkers.
    default_organization_id: str | None
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["slug"]

    def __str__(self) -> str:
        return self.name


class AuditLog(models.Model):
    """Append-only audit trail for mutating actions (FR-SFT-42, SEC-SFT-10)."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_aud_id, editable=False)
    tenant = models.ForeignKey(
        Tenant, null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_logs"
    )
    # Django creates the FK attname at runtime; declared for type checkers.
    tenant_id: str | None
    actor = models.CharField(max_length=200, blank=True, help_text="user_ref or API credential ref")
    action = models.CharField(max_length=100)
    target = models.CharField(max_length=200, blank=True)
    payload = models.JSONField(default=dict, blank=True)
    correlation_id = models.CharField(max_length=64, blank=True, db_index=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.action} {self.target}"


class OutboxEntry(models.Model):
    """Transactional outbox (SFT-03 §3.2): domain events dispatched reliably to
    SomaLink webhooks and/or ledger anchoring."""

    STATUS_PENDING = "pending"
    STATUS_RUNNING = "running"
    STATUS_DELIVERED = "delivered"
    STATUS_FAILED = "failed"
    STATUS_DEAD = "dead"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_RUNNING, "Running (claimed by a worker)"),
        (STATUS_DELIVERED, "Delivered"),
        (STATUS_FAILED, "Failed (will retry)"),
        (STATUS_DEAD, "Dead (retry budget exhausted)"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_out_id, editable=False)
    tenant = models.ForeignKey(
        Tenant, null=True, blank=True, on_delete=models.CASCADE, related_name="outbox_entries"
    )
    event_type = models.CharField(max_length=100, db_index=True)
    payload = models.JSONField(default=dict)
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True
    )
    attempts = models.PositiveIntegerField(default=0)
    next_attempt_at = models.DateTimeField(default=timezone.now, db_index=True)
    last_error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["next_attempt_at"]
        verbose_name_plural = "outbox entries"
        indexes = [
            # Dispatch drain path (architect F-18): status filter + due-time order.
            models.Index(fields=["status", "next_attempt_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.event_type} [{self.status}]"


def _gen_feat_id() -> str:
    return prefixed_id("feat")


class TenantFeature(models.Model):
    """Per-tenant feature toggle store (docs/32 §1.3 — `feature.pos`, .logistics,
    .labs, .cannabis, .market).

    Toggle semantics (normative): evaluated at the command layer for writes and
    at the UI layer for display (hidden, never shown-disabled); toggling OFF
    never deletes data or history — it hides entry points and blocks new
    writes. A missing row means the feature is OFF (fail-closed)."""

    FEATURE_POS = "pos"
    FEATURE_LOGISTICS = "logistics"
    FEATURE_LABS = "labs"
    FEATURE_CANNABIS = "cannabis"
    FEATURE_MARKET = "market"
    FEATURE_CHOICES = [
        (FEATURE_POS, "POS (farm-gate point of sale)"),
        (FEATURE_LOGISTICS, "Logistics (dispatch, guia 06, POD)"),
        (FEATURE_LABS, "Labs (LIMS: sampling, COA, release gates)"),
        (FEATURE_CANNABIS, "Cannabis overlay (license gates, THC, seed-to-sale)"),
        (FEATURE_MARKET, "Soma Market listing"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_feat_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="features")
    # Django creates the FK attname at runtime; declared for type checkers.
    tenant_id: str | None
    feature = models.CharField(max_length=32, choices=FEATURE_CHOICES)
    enabled = models.BooleanField(default=False)
    updated_by = models.CharField(max_length=200, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["feature"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "feature"], name="uniq_tenant_feature")
        ]

    def __str__(self) -> str:
        return f"{self.feature}={'on' if self.enabled else 'off'}"


def _gen_tmod_id() -> str:
    return prefixed_id("tmod")


class TenantModule(models.Model):
    """`Tenant × Module` subscription row — "what does this company use?"
    (DEC-L30, SFT-37 §4.2).

    Fail-closed semantics: no row (or `suspended`) means the module is hidden
    from the tenant (never shown-disabled) and blocked at the command layer.
    Assignment/suspension is an audited settings change — it never re-provisions
    and never deletes data or history. Module keys come from the code catalog
    (`apps.core.modules.MODULE_MANIFESTS`) — unknown keys are refused at the
    application layer."""

    STATUS_ACTIVE = "active"
    STATUS_SUSPENDED = "suspended"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_SUSPENDED, "Suspended"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_tmod_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="tenant_modules")
    tenant_id: str | None
    module_key = models.CharField(max_length=40)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    config = models.JSONField(default=dict, blank=True)
    assigned_by = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["module_key"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "module_key"], name="uniq_tenant_module")
        ]

    def __str__(self) -> str:
        return f"{self.module_key}[{self.status}]"


def _gen_rprof_id() -> str:
    return prefixed_id("rprof")


class RoleProfile(models.Model):
    """A custom **profile** in the global Roles & Profiles catalog (DEC-L31,
    SFT-37 §5): a named bundle of permission keys from the fixed vocabulary
    (`apps.core.access.ACTIONS`), managed by SYS ADMIN in SomaNetworkCore.

    System profiles (`sys_admin`, `tenant_admin`, `farm_*`) live in code and are
    never DB rows. Custom profiles may never grant `platform.*` keys
    (`access.validate_profile_permissions` refuses them) — SYS ADMIN alone
    holds those."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_rprof_id, editable=False)
    key = models.SlugField(unique=True, max_length=64)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    scope = models.CharField(
        max_length=40, blank=True, help_text="Blank = tenant-wide; else one module key"
    )
    permissions = models.JSONField(default=list, blank=True)
    created_by = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


def _gen_rpa_id() -> str:
    return prefixed_id("rpa")


class RoleProfileAssignment(models.Model):
    """`user × tenant × profile` grant (DEC-L31, SFT-37 §5.1) — audited at the
    call site. The effective permissions of a principal = its system profiles
    (matrix) ∪ its assigned custom profiles, resolved within the tenant
    namespace only."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_rpa_id, editable=False)
    user = models.ForeignKey(
        "identity.SomaUser", on_delete=models.CASCADE, related_name="profile_assignments"
    )
    user_id: str | None
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="profile_assignments")
    tenant_id: str | None
    profile = models.ForeignKey(RoleProfile, on_delete=models.CASCADE, related_name="assignments")
    profile_id: str | None
    assigned_by = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "tenant", "profile"], name="uniq_user_tenant_profile"
            )
        ]

    def __str__(self) -> str:
        return f"{self.user_id}×{self.tenant_id}×{self.profile_id}"
