"""Purchase Order and Maintenance Spare Part Request workflow models."""
from decimal import Decimal
import uuid
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from inventory.models import SparePart, Supplier, Warehouse


class PurchaseOrder(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PENDING = "PENDING", "Pending Approval"
        APPROVED = "APPROVED", "Approved"
        ORDERED = "ORDERED", "Ordered / In Transit"
        PARTIALLY_RECEIVED = "PARTIALLY_RECEIVED", "Partially Received"
        RECEIVED = "RECEIVED", "Received"
        CANCELLED = "CANCELLED", "Cancelled"

    po_number = models.CharField(max_length=32, unique=True, db_index=True)
    supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name="purchase_orders"
    )
    warehouse = models.ForeignKey(
        Warehouse, null=True, blank=True, on_delete=models.SET_NULL, related_name="purchase_orders"
    )
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.PENDING)
    order_date = models.DateField(default=timezone.localdate)
    expected_delivery_date = models.DateField(null=True, blank=True)
    actual_delivery_date = models.DateField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_pos",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="approved_pos",
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-order_date", "-id"]

    def save(self, *args, **kwargs):
        if not self.po_number:
            self.po_number = f"PO-{timezone.localdate().strftime('%Y%m')}-{uuid.uuid4().hex[:4].upper()}"
        if not self.expected_delivery_date and self.supplier_id:
            self.expected_delivery_date = self.order_date + timezone.timedelta(
                days=self.supplier.avg_lead_time_days
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.po_number} — {self.supplier.name} ({self.get_status_display()})"

    @property
    def total_amount(self) -> Decimal:
        total = Decimal("0.00")
        for item in self.items.all():
            total += item.line_total
        return total

    @property
    def is_overdue(self) -> bool:
        if self.status in [self.Status.RECEIVED, self.Status.CANCELLED]:
            return False
        if self.expected_delivery_date:
            return timezone.localdate() > self.expected_delivery_date
        return False


class PurchaseOrderItem(models.Model):
    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.CASCADE, related_name="items"
    )
    spare_part = models.ForeignKey(
        SparePart, on_delete=models.PROTECT, related_name="po_items"
    )
    quantity_ordered = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    quantity_received = models.PositiveIntegerField(default=0)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)

    def __str__(self):
        return f"{self.purchase_order.po_number}: {self.spare_part.part_id} x{self.quantity_ordered}"

    @property
    def line_total(self) -> Decimal:
        return Decimal(self.quantity_ordered) * self.unit_cost


class SparePartRequest(models.Model):
    class Urgency(models.TextChoices):
        NORMAL = "NORMAL", "Normal"
        URGENT = "URGENT", "Urgent"
        EMERGENCY = "EMERGENCY", "Emergency (Line-Down)"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending Review"
        APPROVED = "APPROVED", "Approved (Ready for Issue)"
        ISSUED = "ISSUED", "Issued & Consumed"
        REJECTED = "REJECTED", "Rejected"

    request_number = models.CharField(max_length=32, unique=True, db_index=True)
    spare_part = models.ForeignKey(
        SparePart, on_delete=models.CASCADE, related_name="part_requests"
    )
    quantity_requested = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    machine_id = models.CharField(max_length=80)
    department = models.CharField(max_length=100, default="Maintenance")
    maintenance_type = models.CharField(max_length=20, default="CORRECTIVE")
    urgency = models.CharField(max_length=15, choices=Urgency.choices, default=Urgency.NORMAL)
    reason = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="spare_requests",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reviewed_requests",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.request_number:
            self.request_number = f"REQ-{timezone.localdate().strftime('%Y%m')}-{uuid.uuid4().hex[:4].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.request_number}: {self.spare_part.part_id} x{self.quantity_requested}"
