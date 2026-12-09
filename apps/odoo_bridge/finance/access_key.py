# SPDX-License-Identifier: Apache-2.0
"""SRI clave de acceso validation (49 digits, frozen mod-11 algorithm).

Structural split of the former single ``apps.odoo_bridge.finance`` module
(REQ-QUAL-04): behavior unchanged — a tampered key is reported invalid,
never repaired.
"""
from __future__ import annotations

import datetime
from typing import Any

from apps.odoo_bridge.finance.constants import DOC_TYPES

# --- access key (49 digits) — frozen mod-11 algorithm -----------------------


def _compute_check_digit_48(key_48: str) -> str | None:
    """Mod-11 check digit (weights 2..7) for the 48-digit access-key base."""
    if len(key_48) != 48 or not key_48.isdigit():
        return None
    weights = [2, 3, 4, 5, 6, 7]
    total = 0
    for i, ch in enumerate(reversed(key_48)):
        total += int(ch) * weights[i % 6]
    remainder = total % 11
    check = 11 - remainder
    if check == 11:
        check = 0
    elif check == 10:
        check = 1
    return str(check)


def validate_access_key(key: str | None) -> dict[str, Any]:
    """Validate a 49-digit SRI clave de acceso (structure + mod-11 + date).

    Same output shape as ``mcp_server/rules.validate_access_key``: the frozen
    mod-11 of the first 48 digits must equal the 49th — a tampered key is
    reported invalid, never repaired.
    """
    if not key or not str(key).isdigit() or len(str(key)) != 49:
        return {"valid": False, "errors": ["the access key must be 49 digits"]}
    key = str(key)
    errors: list[str] = []
    dd, mm, yyyy = key[0:2], key[2:4], key[4:8]
    try:
        datetime.date(int(yyyy), int(mm), int(dd))
    except ValueError:
        errors.append("invalid emission date inside the access key")
    doc = key[8:10]
    if doc not in DOC_TYPES:
        errors.append(f"invalid document code: {doc}")
    if key[23] not in ("1", "2"):
        errors.append("invalid environment (must be 1=test, 2=production)")
    check = _compute_check_digit_48(key[:48])
    if check is None or check != key[48]:
        errors.append("invalid mod-11 check digit")
    return {
        "valid": not errors,
        "errors": errors,
        "doc_type": doc,
        "doc_name": DOC_TYPES.get(doc),
        "emission_date": f"{yyyy}-{mm}-{dd}",
        "ruc_emisor": key[10:23],
        "ambiente": key[23],
    }
