# SPDX-License-Identifier: Apache-2.0
"""Frozen SRI legal constants (contract SOMA-INT-ODOO-001 / ADR-SFT-003).

Structural split of the former single ``apps.odoo_bridge.finance`` module
(REQ-QUAL-04): contract data unchanged — same values, same Spanish labels.
"""
from __future__ import annotations

# --- frozen legal constants (mcp_server/rules.py, Res. NAC-DGERCGC25-00000017)

CF_RUC_DEFAULT = "9999999999999"  # SRI Consumidor Final registry RUC
CF_LIMIT_DEFAULT = 50.0  # USD cap per CF invoice
ANNULMENT_DAY_DEFAULT = 7  # annulment window: day 7 of the next month

#: The 3 legal credit-note causes (RCV Art. 15). Frozen labels — contract data.
NC_LEGAL_REASONS = {
    "annulment": "Anulación de operación",
    "return": "Aceptación de devolución",
    "discount": "Descuento o bonificación",
}

#: SRI document codes (frozen contract data).
DOC_TYPES = {
    "01": "Factura",
    "03": "Liquidación de Compra",
    "04": "Nota de Crédito",
    "05": "Nota de Débito",
    "06": "Guía de Remisión",
    "07": "Comprobante de Retención",
}
