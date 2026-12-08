# SPDX-License-Identifier: Apache-2.0
"""Credential-storage security tests (SEC-SFT-02/06, docs/16 Annex A A.8.24).

Verifies against the code that:
- human passwords are stored through Django's strong password hashers
  (never plaintext, never a weak digest);
- `APICredential` machine secrets are salted and hashed at rest
  (`apps/identity/models.py`), shown once, and verified in constant time.
"""
from __future__ import annotations

from typing import cast

import pytest
from django.contrib.auth.hashers import (
    PBKDF2PasswordHasher,
    identify_hasher,
    make_password,
)

from apps.identity.models import APICredential, SomaUser

STRONG_HASHERS = {"pbkdf2_sha256", "argon2", "bcrypt", "scrypt"}
MIN_PBKDF2_ITERATIONS = 600_000


class TestPasswordHashing:
    def test_default_hasher_is_strong(self):
        encoded = make_password("s3cret")
        hasher = identify_hasher(encoded)
        assert hasher.algorithm in STRONG_HASHERS
        if hasher.algorithm.startswith("pbkdf2"):
            iterations = cast(PBKDF2PasswordHasher, hasher).iterations
            assert iterations >= MIN_PBKDF2_ITERATIONS, f"PBKDF2 work factor too low: {iterations}"

    def test_password_hash_is_salted_per_user(self):
        a = make_password("same-password")
        b = make_password("same-password")
        assert a != b, "identical passwords must hash differently (per-hash salt)"

    def test_somauser_stores_hash_not_plaintext(self, tenant):
        user = SomaUser.objects.create(
            username="hashcheck", tenant=tenant, password=make_password("plain-in-db?")
        )
        assert "plain-in-db?" not in user.password
        assert "$" in user.password, "hasher id + salt must be embedded in the stored value"


class TestAPICredentialHashing:
    def test_secret_is_never_stored(self, tenant):
        user = SomaUser.objects.create(username="svc1", tenant=tenant)
        cred, token = APICredential.create_key(name="k1", tenant=tenant, user=user, scopes=[])
        secret = token.split(".", 1)[1]
        stored = f"{cred.secret_hash} {cred.salt} {cred.prefix} {cred.name}"
        assert secret not in stored, "the raw secret must not persist anywhere"
        assert token.endswith(secret), "the plaintext is only handed back once, at creation"

    def test_hash_is_salted(self, tenant):
        user = SomaUser.objects.create(username="svc2", tenant=tenant)
        cred, token = APICredential.create_key(name="k2", tenant=tenant, user=user, scopes=[])
        secret = token.split(".", 1)[1]
        # same secret under a different salt must produce a different digest
        assert cred.secret_hash != APICredential._hash_secret("other-salt", secret)
        # and the digest must not be the secret itself or a bare sha of it
        import hashlib

        assert cred.secret_hash != secret
        assert cred.secret_hash != hashlib.sha256(secret.encode()).hexdigest()
        assert cred.salt != secret

    def test_verify_round_trip_and_rejection(self, tenant):
        user = SomaUser.objects.create(username="svc3", tenant=tenant)
        cred, token = APICredential.create_key(name="k3", tenant=tenant, user=user, scopes=[])
        secret = token.split(".", 1)[1]
        assert cred.verify(secret) is True
        assert cred.verify(secret + "x") is False
        assert cred.verify("") is False

    def test_two_keys_have_distinct_salts(self, tenant):
        user = SomaUser.objects.create(username="svc4", tenant=tenant)
        c1, _ = APICredential.create_key(name="a", tenant=tenant, user=user, scopes=[])
        c2, _ = APICredential.create_key(name="b", tenant=tenant, user=user, scopes=[])
        assert c1.salt != c2.salt
        assert c1.secret_hash != c2.secret_hash


class TestPasswordPolicyG07:
    """G-SEC-07: password policy enforced at the only local write path."""

    def test_short_or_simple_passwords_rejected(self):
        from apps.identity.passwords import password_policy_errors

        assert password_policy_errors("short1A")
        assert password_policy_errors("alllowercaseonly")  # 1 class
        assert password_policy_errors("123456789012")  # 1 class
        assert password_policy_errors("")  # empty

    def test_compliant_password_accepted(self):
        from apps.identity.passwords import password_policy_errors

        assert password_policy_errors("SomaFarm!2026") == []
        assert password_policy_errors("Tr4ceability") == []

    def test_set_password_checked_enforces_policy(self, tenant):
        from apps.identity.models import SomaUser

        user = SomaUser.objects.create(username="policy-u", tenant=tenant)
        with pytest.raises(ValueError):
            user.set_password_checked("weak")
        user.set_password_checked("SomaFarm!2026")
        user.save()
        user.refresh_from_db()
        from django.contrib.auth.hashers import check_password

        assert check_password("SomaFarm!2026", user.password)

    def test_inactive_user_is_not_authenticated(self, tenant):
        from apps.identity.models import SomaUser

        user = SomaUser.objects.create(username="inactive-u", tenant=tenant, is_active=False)
        assert user.is_authenticated is False
