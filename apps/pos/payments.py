# SPDX-License-Identifier: Apache-2.0
"""POS payments (SFT-24 Part A, FR-SFT-76..81).

Records payments received against a sale and keeps the sale's payment status in
sync. Transfer payments capture the bank comprobante fields (reference / bank /
payer) used to reconcile against Banco del Pichincha / Banco de Guayaquil data.

SRI formas-de-pago codes are NOT authored here — they come from Odoo (A6).
"""
from __future__ import annotations

from decimal import Decimal

from django.db import transaction
from django.db.models import Sum

from apps.pos.models import PosPayment


def record_payment(
    *,
    sale,
    method: str,
    amount: Decimal,
    reference: str = "",
    bank: str = "",
    payer_name: str = "",
    received_by: str = "",
) -> PosPayment:
    """Record a payment against `sale` and refresh its payment status."""
    amount = Decimal(amount)
    if amount <= 0:
        raise ValueError("payment amount must be positive")

    with transaction.atomic():
        payment = PosPayment.objects.create(
            tenant=sale.tenant,
            sale=sale,
            method=method,
            amount=amount,
            reference=reference,
            bank=bank,
            payer_name=payer_name,
            received_by=received_by,
        )
        paid = sale.payments.aggregate(t=Sum("amount"))["t"] or Decimal(0)
        sale.amount_paid = paid
        if paid >= sale.total and sale.total > 0:
            sale.payment_status = PosPayment.STATUS_PAID
        elif paid > 0:
            sale.payment_status = PosPayment.STATUS_PARTIAL
        else:
            sale.payment_status = PosPayment.STATUS_UNPAID
        sale.save(update_fields=["amount_paid", "payment_status"])

    return payment
