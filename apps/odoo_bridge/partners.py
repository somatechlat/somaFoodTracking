# SPDX-License-Identifier: Apache-2.0
"""Odoo res.partner anchoring for organizations (contract SOMA-INT-ODOO-001).

The anchor is the organization's ``Organization.erp_ref`` (the Odoo
``res.partner`` id).  :func:`ensure_partner` is idempotent by VAT: an existing
partner is adopted, never duplicated.  It NEVER re-anchors — an organization
already anchored to a different partner id is a scope violation
(:class:`OdooScopeError`), because silently repointing an ERP identity would
fork the tenant's fiscal history.

Writes are validated against the real identification rules
(``apps/directory/sri.validate_identification``) BEFORE anything goes on the
wire — a fabricated VAT must never reach Odoo.
"""
from __future__ import annotations

from typing import Any

from apps.directory.models import Organization
from apps.directory.sri import validate_identification
from apps.odoo_bridge.client import OdooClient, OdooScopeError

# The partner fields every bridge read maps (mirrors the Odoo MCP tool's
# PARTNER_FIELDS/_partner_dict contract).
PARTNER_FIELDS = [
    "id",
    "name",
    "vat",
    "street",
    "city",
    "email",
    "phone",
    "company_type",
    "l10n_ec_identifier_type",
    "l10n_ec_taxpayer_type",
]


def _partner_dict(row: dict[str, Any]) -> dict[str, Any]:
    """Map a res.partner row to the shared partner shape of the contract."""
    return {
        "id": row.get("id"),
        "name": row.get("name"),
        "vat": row.get("vat"),
        "street": row.get("street"),
        "city": row.get("city"),
        "email": row.get("email"),
        "phone": row.get("phone"),
        "company_type": row.get("company_type"),
        "id_type": row.get("l10n_ec_identifier_type"),
        "taxpayer_type": row.get("l10n_ec_taxpayer_type"),
    }


def _validated_identification(ruc: str) -> tuple[str, str]:
    """(digits, id_type) of a valid RUC/cédula — ValueError before any wire."""
    validation = validate_identification(ruc)
    if not validation.valid or validation.id_type not in ("ruc", "cedula"):
        raise ValueError("; ".join(validation.errors) or "invalid identification")
    return validation.digits, validation.id_type or "cedula"


def ensure_partner(client: OdooClient, organization: Organization) -> dict[str, Any]:
    """Anchor ``organization`` to its Odoo ``res.partner``, idempotently.

    Resolution order (contract SOMA-INT-ODOO-001):

    1. validate the RUC/cédula locally (no wire on failure);
    2. find a ``res.partner`` with that VAT — exactly 0 or 1, several is an
       honest ambiguity refusal;
    3. absent one, create it and write ``Organization.erp_ref``.

    If ``erp_ref`` already points at another partner id, nothing is written —
    :class:`OdooScopeError` — and ``erp_ref`` is left untouched.
    """
    vat, id_type = _validated_identification(organization.ruc or "")
    rows = client.search_read("res.partner", [("vat", "=", vat)], PARTNER_FIELDS, limit=2)
    if len(rows) > 1:
        raise OdooScopeError(
            f"several res.partner rows carry vat={vat} — refusing to guess the anchor"
        )
    created = False
    if rows:
        partner = _partner_dict(rows[0])
    else:
        if organization.erp_ref:
            raise OdooScopeError(
                f"organization is anchored to res.partner {organization.erp_ref},"
                f" which does not carry vat={vat} — refusing to re-anchor"
            )
        name = organization.legal_name or organization.name
        if not (name or "").strip():
            raise ValueError(
                "the organization has no name — res.partner requires one; set"
                " legal_name or name before anchoring"
            )
        new_id = client.create(
            "res.partner",
            {
                "name": name,
                "vat": vat,
                "company_type": "company",
                "is_company": True,
                "l10n_ec_identifier_type": id_type,
            },
        )
        created = True
        readback = client.search_read("res.partner", [("id", "=", new_id)], PARTNER_FIELDS, limit=1)
        partner = _partner_dict(
            readback[0] if readback else {"id": new_id, "name": name, "vat": vat}
        )

    erp_ref = str(partner["id"])
    if organization.erp_ref and organization.erp_ref != erp_ref:
        raise OdooScopeError(
            f"organization is anchored to res.partner {organization.erp_ref},"
            f" refusing to re-anchor to res.partner {erp_ref}"
        )
    if organization.erp_ref != erp_ref:
        organization.erp_ref = erp_ref
        organization.save(update_fields=["erp_ref"])
    return {
        "status": "ok",
        "created": created,
        "already_exists": not created,
        "partner": partner,
        "erp_ref": erp_ref,
    }


def fetch_partner(client: OdooClient, vat: str) -> dict[str, Any] | None:
    """Read the ``res.partner`` carrying ``vat``, or None when there is none.

    A row that does not actually carry the requested VAT is treated as "not
    found" (never returned as a match).  Several matches are an honest
    ambiguity refusal (:class:`OdooScopeError`).
    """
    wanted = (vat or "").strip()
    rows = client.search_read("res.partner", [("vat", "=", wanted)], PARTNER_FIELDS, limit=2)
    if len(rows) > 1:
        raise OdooScopeError(f"several res.partner rows carry vat={wanted}")
    if not rows or (rows[0].get("vat") or "").strip() != wanted:
        return None
    return _partner_dict(rows[0])
