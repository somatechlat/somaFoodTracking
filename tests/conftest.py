# SPDX-License-Identifier: Apache-2.0
import pytest


@pytest.fixture(autouse=True)
def _clear_cache():
    """Isolate cache-backed state (e.g. login rate limiting) between tests."""
    from django.core.cache import cache

    cache.clear()
    yield


@pytest.fixture()
def tenant(db):
    from apps.core.models import Tenant

    return Tenant.objects.create(name="Soma Farms", slug="soma-farms")


@pytest.fixture()
def api_key(tenant):
    """Machine credential exercising the real SEC-SFT-02 auth path."""
    from apps.identity.models import APICredential, SomaUser

    user = SomaUser.objects.create(username="svc-capture", tenant=tenant,
                                   role=SomaUser.ROLE_FIELD)
    cred, token = APICredential.create_key(
        name="capture-agent", tenant=tenant, user=user, scopes=["events:write", "events:read"])
    return token
