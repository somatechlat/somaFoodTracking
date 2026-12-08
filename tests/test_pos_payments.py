# SPDX-License-Identifier: Apache-2.0
"""POS payments (SFT-24 Part A, FR-SFT-76..81) — methods, status, comprobante capture.

Operational payment methods (cash/debit/credit/transfer/wallet). SRI formas-de-pago
codes are NOT authored here — they come from Odoo (A6). Transfer payments capture
the bank comprobante fields needed for Pichincha/Guayaquil reconciliation.
"""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.catalog.models import ProductProfile
from apps.pos.models import PosPayment
from apps.pos.payments import record_payment
from apps.pos.sales import SaleLineInput, record_sale
from apps.traceability.models import Lot


@pytest.fixture()
def product(tenant):
    return ProductProfile.objects.create(tenant=tenant, name="Andean Blueberries 250g")


def _make_lot(tenant, product, lot_ref, qty, age_minutes=0):
    lot = Lot.objects.create(
        tenant=tenant,
        lot_ref=lot_ref,
        product=product,
        quantity=Decimal(qty),
        unit="kg",
        status=Lot.STATUS_ACTIVE,
    )
    Lot.objects.filter(pk=lot.pk).update(created_at=timezone.now() - timedelta(minutes=age_minutes))
    lot.refresh_from_db()
    return lot


def _sell(tenant, product, qty="10", price="3.00"):
    _make_lot(tenant, product, "LOT-A", "10", age_minutes=1)
    return record_sale(
        tenant=tenant,
        lines=[
            SaleLineInput(
                product=product,
                quantity=Decimal(qty),
                unit_price=Decimal(price),
                unit_cost=Decimal("1.00"),
            )
        ],
    )


def test_partial_then_full_payment_marks_sale_paid(tenant, product):
    recorded = _sell(tenant, product, qty="10", price="3.00")  # total 30.00

    record_payment(sale=recorded.sale, method=PosPayment.METHOD_CASH, amount=Decimal("20.00"))
    recorded.sale.refresh_from_db()
    assert recorded.sale.payment_status == PosPayment.STATUS_PARTIAL
    assert recorded.sale.amount_paid == Decimal("20.00")

    record_payment(sale=recorded.sale, method=PosPayment.METHOD_CASH, amount=Decimal("10.00"))
    recorded.sale.refresh_from_db()
    assert recorded.sale.payment_status == PosPayment.STATUS_PAID
    assert recorded.sale.amount_paid == Decimal("30.00")


def test_transfer_payment_captures_comprobante_for_reconciliation(tenant, product):
    recorded = _sell(tenant, product, qty="10", price="3.00")

    pay = record_payment(
        sale=recorded.sale,
        method=PosPayment.METHOD_TRANSFER,
        amount=Decimal("30.00"),
        reference="0918273645",
        bank="Pichincha",
        payer_name="CADENA PEÑA",
    )

    assert pay.method == PosPayment.METHOD_TRANSFER
    assert pay.reference == "0918273645"
    assert pay.bank == "Pichincha"
    assert pay.payer_name == "CADENA PEÑA"
    assert pay.reconciled is False
    recorded.sale.refresh_from_db()
    assert recorded.sale.payment_status == PosPayment.STATUS_PAID
