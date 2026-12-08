# SPDX-License-Identifier: Apache-2.0
"""SomaFood→Odoo outbound connector (contract SOMA-INT-ODOO-001 / ADR-SFT-003).

The write path from SomaFood into the Odoo ERP — the counterpart of the
read/consult path in ``apps/directory/sri.py``.  Modules:

* :mod:`~apps.odoo_bridge.client` — XML-RPC transport, fail-closed errors and
  the RUC-boundary guard (``resolve_company`` / ``require_company``);
* :mod:`~apps.odoo_bridge.partners` — idempotent ``res.partner`` anchoring on
  ``Organization.erp_ref``;
* :mod:`~apps.odoo_bridge.finance` — invoices, SRI posting (clave de acceso),
  payments and credit notes;
* :mod:`~apps.odoo_bridge.inventory` — harvest lots + done IN receipts;
* :mod:`~apps.odoo_bridge.lab` — the frozen 12-analyte LAB contract (FR-AG-03);
* :mod:`~apps.odoo_bridge.trace` — traceability events (CTE seam).

Invariants (see ``docs/integration/ODOO_FINANCE_POS_CONTRACT.md``):

* every call is scoped ``db`` + ``company_id`` (the organization RUC) — a
  write never crosses a RUC boundary and nothing is guessed on ambiguity;
* local legal validation runs BEFORE the wire; the wire only ever receives
  validated data;
* failures are honest exceptions (:class:`OdooUnavailable`,
  :class:`OdooRejected`, :class:`OdooScopeError`) — a write is never reported
  as done when it is not.
"""
from apps.odoo_bridge.client import (
    CLIENT_REF_PATTERN,
    OdooBridgeError,
    OdooClient,
    OdooRejected,
    OdooScopeError,
    OdooUnavailable,
    require_company,
    resolve_company,
    validate_client_ref,
)

__all__ = [
    "CLIENT_REF_PATTERN",
    "OdooBridgeError",
    "OdooClient",
    "OdooRejected",
    "OdooScopeError",
    "OdooUnavailable",
    "require_company",
    "resolve_company",
    "validate_client_ref",
]
