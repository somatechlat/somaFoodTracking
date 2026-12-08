# SPDX-License-Identifier: Apache-2.0
"""Bearer authentication for machine actors (SEC-SFT-02).

Header: ``Authorization: Bearer soma_<prefix>.<secret>``
"""
from __future__ import annotations

from django.utils import timezone
from rest_framework import authentication, exceptions

from apps.identity.models import KEY_PREFIX, APICredential


class BearerTokenAuthentication(authentication.BaseAuthentication):
    keyword = "Bearer"

    def authenticate(self, request):
        auth = authentication.get_authorization_header(request).decode("utf-8", errors="ignore")
        if not auth.startswith(f"{self.keyword} "):
            return None
        token = auth[len(self.keyword) + 1 :].strip()
        if not token.startswith(f"{KEY_PREFIX}_"):
            raise exceptions.AuthenticationFailed("Unsupported token scheme")
        try:
            prefix, secret = token[len(KEY_PREFIX) + 1 :].split(".", 1)
        except ValueError:
            raise exceptions.AuthenticationFailed("Malformed token")
        try:
            cred = APICredential.objects.select_related("user", "tenant").get(
                prefix=prefix, is_active=True
            )
        except APICredential.DoesNotExist:
            raise exceptions.AuthenticationFailed("Invalid credentials")
        if not cred.verify(secret):
            raise exceptions.AuthenticationFailed("Invalid credentials")
        if not cred.user.is_active:
            raise exceptions.AuthenticationFailed("Credential owner is inactive")
        APICredential.objects.filter(pk=cred.pk).update(last_used_at=timezone.now())
        request.auth = cred  # carries tenant + scopes for authorization
        return (cred.user, cred)
