# SPDX-License-Identifier: Apache-2.0
"""SomaID — identity & access (FR-SFT-45, SEC-SFT-01/02).

Humans authenticate through OIDC (federated; IdP wiring at P2 — no local password
store). Machine actors use scoped, hashed, rotatable API keys.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets

from django.conf import settings
from django.db import models

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id


def _gen_key_id() -> str:
    return prefixed_id("key")


def _gen_u_id() -> str:
    return prefixed_id("u")


KEY_PREFIX = "soma"


class SomaUser(models.Model):
    """Platform user. Identity is federated (OIDC subject in `oidc_subject`);
    roles follow the Soma role table (SFT-04 §7)."""

    ROLE_TENANT_ADMIN = "tenant_admin"
    ROLE_LOGISTICS = "logistics_operator"
    ROLE_PROCESS = "process_operator"
    ROLE_QUALITY = "quality_inspector"
    ROLE_FIELD = "field_operator"
    ROLE_AUDITOR = "auditor"
    ROLE_CHOICES = [
        (ROLE_TENANT_ADMIN, "Tenant admin"),
        (ROLE_LOGISTICS, "Logistics operator"),
        (ROLE_PROCESS, "Process operator"),
        (ROLE_QUALITY, "Quality inspector"),
        (ROLE_FIELD, "Field operator"),
        (ROLE_AUDITOR, "Auditor (read-only)"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_u_id, editable=False)
    username = models.CharField(max_length=150, unique=True)
    display_name = models.CharField(max_length=200, blank=True)
    email = models.EmailField(blank=True)
    oidc_subject = models.CharField(
        max_length=200, blank=True, db_index=True, help_text="IdP subject (sub) claim"
    )
    tenant = models.ForeignKey(
        Tenant, null=True, blank=True, on_delete=models.CASCADE, related_name="users"
    )
    role = models.CharField(max_length=32, choices=ROLE_CHOICES, default=ROLE_FIELD)
    # UI language preference (SFT-38 §3 + §2.3 owner ruling: Spanish is the
    # default). "" on legacy rows = no explicit preference → apps.core.i18n
    # continues down the chain (cookie → Accept-Language → es).
    language = models.CharField(
        max_length=8,
        choices=[("es", "Español (Latinoamérica)"), ("en", "English")],
        blank=True,
        default="es",
    )
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    # Django auth compatibility (OIDC is the real password path — SEC-SFT-01)
    password = models.CharField(max_length=128, blank=True)
    last_login = models.DateTimeField(null=True, blank=True)

    REQUIRED_FIELDS: list[str] = []
    USERNAME_FIELD = "username"

    class Meta:
        ordering = ["username"]

    def __str__(self) -> str:
        return self.username

    def set_password_checked(self, raw_password: str) -> None:
        """Hash and store a password only when it satisfies the policy (G-SEC-07).

        Every local password write path must go through this method — it raises
        ValueError on policy violations, so weak credentials cannot be stored.
        """
        from django.contrib.auth.hashers import make_password

        from apps.identity.passwords import validate_password_policy

        validate_password_policy(raw_password)
        self.password = make_password(raw_password)

    @property
    def is_authenticated(self) -> bool:
        """Authenticated only while the account is active (F-22 — the previous
        unconditional `True` made deactivated accounts look authenticated)."""
        return self.is_active

    @property
    def is_anonymous(self) -> bool:
        return False

    def has_perm(self, perm, obj=None) -> bool:
        return self.is_superuser

    def has_module_perms(self, app_label) -> bool:
        return self.is_superuser or self.is_staff


class APICredential(models.Model):
    """Machine credential (SEC-SFT-02): scoped, hashed at rest, rotatable, per tenant.

    The secret is shown once at creation; only a salted hash is stored."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_key_id, editable=False)
    name = models.CharField(max_length=100)
    prefix = models.CharField(max_length=16, unique=True, help_text="Public lookup part of the key")
    secret_hash = models.CharField(max_length=128)
    salt = models.CharField(max_length=64)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="api_credentials")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="api_credentials"
    )
    scopes = models.JSONField(
        default=list, blank=True, help_text='e.g. ["events:write", "lots:read"]'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["name"]

    @staticmethod
    def _hash_secret(salt: str, secret: str) -> str:
        return hashlib.pbkdf2_hmac("sha256", secret.encode(), salt.encode(), 200_000).hex()

    @classmethod
    def create_key(
        cls, *, name: str, tenant: Tenant, user: SomaUser, scopes: list[str]
    ) -> tuple[APICredential, str]:
        secret = secrets.token_urlsafe(32)
        prefix = secrets.token_hex(4)
        salt = secrets.token_hex(16)
        cred = cls.objects.create(
            name=name,
            prefix=prefix,
            secret_hash=cls._hash_secret(salt, secret),
            salt=salt,
            tenant=tenant,
            user=user,
            scopes=scopes,
        )
        return cred, f"{KEY_PREFIX}_{prefix}.{secret}"

    def verify(self, secret: str) -> bool:
        return hmac.compare_digest(self.secret_hash, self._hash_secret(self.salt, secret))

    def __str__(self) -> str:
        return f"{self.name} ({self.prefix}…)"
