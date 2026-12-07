# SPDX-License-Identifier: Apache-2.0
"""SomaFood Farm POS — bounded context (SFT-24, ADR-SFT-007).

Operational point-of-sale for farm-to-fork: lot-based FIFO stock, trace QR,
variable weight, smart pricing/margin, Ecuador payments. The fiscal/SRI source
of truth is Odoo; this app holds the operational sale + trace seam only (A6).
"""
