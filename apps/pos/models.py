# SPDX-License-Identifier: Apache-2.0
"""POS persistence — operational sale + FIFO stock consumption ledger (SFT-24 Part A).

`PosSale`/`PosSaleLine` are the **operational** sale record (farm UX, margin, lot
trace). The fiscal/inventory source of truth is Odoo (ADR-SFT-007): totals here
drive margin + the trace seam; the SRI voucher + inventory decrement live in Odoo.

`PosLotAllocation` records a FIFO draw of a production lot (for a sale line, an
adjustment, or a transfer). Lot availability is computed non-destructively as
produced `quantity` − Σ allocations, so the trace record of what was produced is
never overwritten and every unit sold is auditable back to its lot.
"""
from __future__ import annotations

from django.db import models

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id


def _gen_sal_id() -> str:
    return prefixed_id("sal")

def _gen_sln_id() -> str:
    return prefixed_id("sln")

def _gen_pla_id() -> str:
    return prefixed_id("pla")

def _gen_pay_id() -> str:
    return prefixed_id("pay")


class PosSale(models.Model):
    """An operational sale at the farm POS (drives Odoo for the fiscal record)."""

    STATUS_RECORDED = "recorded"          # held operationally (e.g. offline till)
    STATUS_PENDING_INVOICE = "pending"    # awaiting SRI emission via Odoo
    STATUS_INVOICED = "invoiced"          # SRI voucher emitted (clave de acceso set)
    STATUS_CHOICES = [
        (STATUS_RECORDED, "Recorded"),
        (STATUS_PENDING_INVOICE, "Pending invoice"),
        (STATUS_INVOICED, "Invoiced"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_sal_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="pos_sales")
    organization = models.ForeignKey("directory.Organization", null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name="pos_sales")
    customer_ref = models.CharField(max_length=64, blank=True,
                                    help_text="Odoo res.partner id / VAT of the customer")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_RECORDED)
    currency = models.CharField(max_length=8, default="USD")
    total = models.DecimalField(max_digits=16, decimal_places=4, default=0)
    cost = models.DecimalField(max_digits=16, decimal_places=4, default=0)
    margin = models.DecimalField(max_digits=16, decimal_places=4, default=0)
    amount_paid = models.DecimalField(max_digits=16, decimal_places=4, default=0)
    payment_status = models.CharField(
        max_length=16, default="unpaid",
        choices=[("unpaid", "Unpaid"), ("partial", "Partial"), ("paid", "Paid")],
    )
    odoo_order_ref = models.CharField(max_length=64, blank=True,
                                      help_text="Odoo pos.order id once posted")
    sri_access_key = models.CharField(max_length=64, blank=True,
                                      help_text="SRI clave de acceso once emitted (the trace seam)")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"{self.id} ({self.status})"


class PosSaleLine(models.Model):
    """A sold product line: quantity, price, cost, and the margin it earned."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_sln_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="pos_sale_lines")
    sale = models.ForeignKey(PosSale, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey("catalog.ProductProfile", on_delete=models.PROTECT,
                                related_name="pos_sale_lines")
    quantity = models.DecimalField(max_digits=16, decimal_places=4)
    unit = models.CharField(max_length=20, blank=True)
    unit_price = models.DecimalField(max_digits=16, decimal_places=4)
    line_total = models.DecimalField(max_digits=16, decimal_places=4)
    unit_cost = models.DecimalField(max_digits=16, decimal_places=4, default=0)
    line_cost = models.DecimalField(max_digits=16, decimal_places=4, default=0)
    line_margin = models.DecimalField(max_digits=16, decimal_places=4, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self) -> str:
        return f"{self.quantity} x {self.product_id}"


class PosLotAllocation(models.Model):
    """A FIFO draw of `quantity` from a production `lot` (consumption ledger)."""

    SOURCE_SALE = "sale"
    SOURCE_ADJUSTMENT = "adjustment"
    SOURCE_TRANSFER = "transfer"
    SOURCE_CHOICES = [
        (SOURCE_SALE, "Sale"),
        (SOURCE_ADJUSTMENT, "Adjustment"),
        (SOURCE_TRANSFER, "Transfer"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_pla_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE,
                               related_name="pos_lot_allocations")
    lot = models.ForeignKey("traceability.Lot", on_delete=models.PROTECT,
                            related_name="pos_allocations")
    sale_line = models.ForeignKey(PosSaleLine, null=True, blank=True, on_delete=models.CASCADE,
                                  related_name="allocations")
    quantity = models.DecimalField(max_digits=16, decimal_places=4)
    source = models.CharField(max_length=16, choices=SOURCE_CHOICES, default=SOURCE_SALE)
    reference = models.CharField(max_length=64, blank=True,
                                 help_text="Document reference for the audit chain")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self) -> str:
        return f"{self.quantity} x {self.lot.lot_ref}"


class PosPayment(models.Model):
    """A payment received against a sale (operational; SRI codes come from Odoo).

    Transfer payments carry the bank comprobante fields used to reconcile against
    Banco del Pichincha / Banco de Guayaquil transfer data (FR-SFT-77..81).
    """

    STATUS_UNPAID = "unpaid"
    STATUS_PARTIAL = "partial"
    STATUS_PAID = "paid"
    STATUS_CHOICES = [
        (STATUS_UNPAID, "Unpaid"),
        (STATUS_PARTIAL, "Partial"),
        (STATUS_PAID, "Paid"),
    ]

    METHOD_CASH = "cash"
    METHOD_CARD_DEBIT = "card_debit"
    METHOD_CARD_CREDIT = "card_credit"
    METHOD_TRANSFER = "transfer"
    METHOD_WALLET = "wallet"
    METHOD_CHOICES = [
        (METHOD_CASH, "Cash"),
        (METHOD_CARD_DEBIT, "Card (debit)"),
        (METHOD_CARD_CREDIT, "Card (credit)"),
        (METHOD_TRANSFER, "Bank transfer"),
        (METHOD_WALLET, "E-wallet"),
    ]

    id = models.CharField(primary_key=True, max_length=40, default=_gen_pay_id, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="pos_payments")
    sale = models.ForeignKey(PosSale, on_delete=models.CASCADE, related_name="payments")
    method = models.CharField(max_length=16, choices=METHOD_CHOICES)
    amount = models.DecimalField(max_digits=16, decimal_places=4)
    reference = models.CharField(max_length=64, blank=True,
                                 help_text="Transfer comprobante / voucher number")
    bank = models.CharField(max_length=64, blank=True,
                            help_text="Receiving bank, e.g. Pichincha / Guayaquil")
    payer_name = models.CharField(max_length=200, blank=True)
    received_by = models.CharField(max_length=200, blank=True)
    reconciled = models.BooleanField(default=False)
    reconciled_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self) -> str:
        return f"{self.method} {self.amount}"
