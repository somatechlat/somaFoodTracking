# SPDX-License-Identifier: Apache-2.0
"""Odoo outbound finance writes (contract SOMA-INT-ODOO-001 / ADR-SFT-003).

Mirrors the frozen semantics of the Odoo MCP tools of this project
(``odoo_saas_ecuador/mcp_server/tools.py``: ``create_invoice`` /
``post_invoice`` / ``record_payment`` / ``create_credit_note``) and the legal
rules of ``mcp_server/rules.py``: the 49-digit SRI clave de acceso (mod-11),
the Consumidor Final $50 cap, the 3 credit-note causes of RCV Art. 15 and the
day-7 annulment window (Res. NAC-DGERCGC25-00000017).  Argument names and
return shapes match the tools so the two sides of the bridge stay one contract.

Every write is scoped ``db`` + ``company_id``: the company is resolved from the
organization RUC and a move of another company is refused
(:class:`OdooScopeError`) before anything is posted.  The SRI access key lives
in Odoo's ``l10n_ec_sri_access_key`` field and surfaces as ``clave_acceso``.

Package layout (REQ-QUAL-04 — structural split of the former single module;
behavior unchanged): ``constants`` holds the frozen legal data, ``access_key``
the clave de acceso validation, ``checks`` the shared legal rules and ``wire``
the shared Odoo helpers, while ``invoices`` / ``payments`` / ``credit_notes``
hold the write commands.  Every name of the former module surface is
re-exported here so ``from apps.odoo_bridge.finance import X`` keeps working.
"""
from apps.odoo_bridge.client import OdooClient, OdooRejected, OdooScopeError, require_company
from apps.odoo_bridge.finance.access_key import _compute_check_digit_48 as _compute_check_digit_48
from apps.odoo_bridge.finance.access_key import validate_access_key
from apps.odoo_bridge.finance.checks import _annulment_ok as _annulment_ok
from apps.odoo_bridge.finance.checks import _credit_note_refusal as _credit_note_refusal
from apps.odoo_bridge.finance.checks import _estimate_lines_total as _estimate_lines_total
from apps.odoo_bridge.finance.checks import _is_consumidor_final as _is_consumidor_final
from apps.odoo_bridge.finance.checks import _nc_reason_key as _nc_reason_key
from apps.odoo_bridge.finance.constants import (
    ANNULMENT_DAY_DEFAULT,
    CF_LIMIT_DEFAULT,
    CF_RUC_DEFAULT,
    DOC_TYPES,
    NC_LEGAL_REASONS,
)
from apps.odoo_bridge.finance.credit_notes import create_credit_note
from apps.odoo_bridge.finance.invoices import create_invoice, post_invoice
from apps.odoo_bridge.finance.payments import record_payment
from apps.odoo_bridge.finance.wire import _document_type_id as _document_type_id
from apps.odoo_bridge.finance.wire import _move_company as _move_company
from apps.odoo_bridge.finance.wire import _move_partner as _move_partner
from apps.odoo_bridge.finance.wire import _tax_ids_for_rate as _tax_ids_for_rate

__all__ = [
    "ANNULMENT_DAY_DEFAULT",
    "CF_LIMIT_DEFAULT",
    "CF_RUC_DEFAULT",
    "DOC_TYPES",
    "NC_LEGAL_REASONS",
    "OdooClient",
    "OdooRejected",
    "OdooScopeError",
    "create_credit_note",
    "create_invoice",
    "post_invoice",
    "record_payment",
    "require_company",
    "validate_access_key",
]
