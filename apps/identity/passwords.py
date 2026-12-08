# SPDX-License-Identifier: Apache-2.0
"""Password policy (G-SEC-07, SEC-SFT-01 transitional control).

OIDC is the real human identity path (SEC-SFT-01); until the IdP lands, local
console passwords MUST satisfy this policy at every write path
(`SomaUser.set_password_checked`). Policy: minimum 12 characters and at least
three of {lowercase, uppercase, digit, symbol}.
"""
from __future__ import annotations

MIN_LENGTH = 12


def password_policy_errors(password: str) -> list[str]:
    """Return human-readable policy violations (empty list = compliant)."""
    errors: list[str] = []
    if len(password) < MIN_LENGTH:
        errors.append(f"must be at least {MIN_LENGTH} characters long")
    classes = sum(
        [
            any(c.islower() for c in password),
            any(c.isupper() for c in password),
            any(c.isdigit() for c in password),
            any(not c.isalnum() for c in password),
        ]
    )
    if classes < 3:
        errors.append("must combine at least three of: lowercase, uppercase, digit, symbol")
    return errors


def validate_password_policy(password: str) -> None:
    """Raise ValueError listing every violation when the password fails policy."""
    errors = password_policy_errors(password)
    if errors:
        raise ValueError("Password policy violation: " + "; ".join(errors))
