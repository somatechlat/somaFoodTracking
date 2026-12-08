# SPDX-License-Identifier: Apache-2.0
"""Scope-based authorization for machine credentials (SEC-SFT-02, G-SEC-01/F-09).

`APICredential.scopes` is enforced per endpoint via the `required_scope` view
attribute — a `events:read` key can no longer post events or call the agent.

Rules (fail closed):
- machine credentials (`request.auth` is an `APICredential`) must carry the
  view's `required_scope`; empty scope lists and undeclared endpoint scopes are
  DENIED;
- human console sessions pass (they are gated by role at the view level) —
  `IsAuthenticated` still applies globally.
"""
from __future__ import annotations

from rest_framework.permissions import BasePermission

# Canonical machine scopes (SFT-07 §4, SEC-SFT-02).
SCOPE_EVENTS_READ = "events:read"
SCOPE_EVENTS_WRITE = "events:write"
SCOPE_BRIDGE_INGEST = "bridge:ingest"
SCOPE_AI_USE = "ai:use"
SCOPE_COMPLIANCE_EXPORT = "compliance:export"
SCOPE_SENSORS_READ = "sensors:read"
SCOPE_SENSORS_WRITE = "sensors:write"
ALL_SCOPES = [
    SCOPE_EVENTS_READ,
    SCOPE_EVENTS_WRITE,
    SCOPE_BRIDGE_INGEST,
    SCOPE_AI_USE,
    SCOPE_COMPLIANCE_EXPORT,
    SCOPE_SENSORS_READ,
    SCOPE_SENSORS_WRITE,
]


class ScopePermission(BasePermission):
    """Enforce `view.required_scope` for machine credentials; fail closed."""

    message = (
        "Machine credential lacks the scope required for this endpoint, "
        "or the endpoint does not declare a scope."
    )

    def has_permission(self, request, view) -> bool:
        from apps.identity.models import APICredential

        auth = getattr(request, "auth", None)
        if not isinstance(auth, APICredential):
            return True  # human session (or anonymous — IsAuthenticated decides)
        required = getattr(view, "required_scope", "")
        scopes = auth.scopes or []
        return bool(required) and required in scopes
