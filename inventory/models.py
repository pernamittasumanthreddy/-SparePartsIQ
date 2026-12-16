"""Core industrial inventory, warehouse, supplier, and consumption models."""
from decimal import Decimal
import uuid
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Warehouse(models.Model):
    code = models.CharField(max_length=25, unique=True)
    name = models.CharField(max_length=120)
    location = models.CharField(max_length=200)
    manager_name = models.CharField(max_length=100, blank=True, default="")
    capacity_units = models.PositiveIntegerField(default=10000)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} — {self.name}"


class Category(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, default="")

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Supplier(models.Model):
    code = models.CharField(max_length=25, unique=True)
    name = models.CharField(max_length=150)
    contact_person = models.CharField(max_length=100, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=40, blank=True, default="")
    address = models.TextField(blank=True, default="")
    avg_lead_time_days = models.PositiveIntegerField(default=7, validators=[MinValueValidator(1)])
    rating = models.FloatField(default=4.5)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"

    @property
    def delivery_stats(self):
        """Calculate real supplier delivery performance from completed purchase orders."""
        received_pos = self.purchase_orders.filter(
            status="RECEIVED",
            actual_delivery_date__isnull=False,
            expected_delivery_date__isnull=False,
        )
        total = received_pos.count()
        if total == 0:
            return {
                "total_received": 0,
                "on_time_count": 0,
                "on_time_rate": 100.0 if self.rating >= 4.0 else 85.0,
                "actual_avg_lead_time": float(self.avg_lead_time_days),
                "has_history": False,
            }
        on_time = 0
        lead_days = []
        for po in received_pos:
            if po.actual_delivery_date <= po.expected_delivery_date:
                on_time += 1
            if po.order_date:
                delta = (po.actual_delivery_date - po.order_date).days
                lead_days.append(max(1, delta))
        avg_lead = round(sum(lead_days) / len(lead_days), 1) if lead_days else float(self.avg_lead_time_days)
        return {
            "total_received": total,
            "on_time_count": on_time,
            "on_time_rate": round((on_time / total) * 100.0, 1),
            "actual_avg_lead_time": avg_lead,
            "has_history": True,
        }


class SparePart(models.Model):
    class Criticality(models.TextChoices):
        CRITICAL = "CRITICAL", "Critical (Line-Stop)"
        HIGH = "HIGH", "High"
        MEDIUM = "MEDIUM", "Medium"
        LOW = "LOW", "Low"

    part_id = models.CharField(max_length=30, unique=True, db_index=True)
    part_name = models.CharField(max_length=180)
    part_number = models.CharField(max_length=80, unique=True, db_index=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="spare_parts")
    description = models.TextField(blank=True, default="")
    manufacturer = models.CharField(max_length=120, blank=True, default="")
    compatible_machine = models.CharField(max_length=200, blank=True, default="")
    current_stock = models.PositiveIntegerField(default=0)
    minimum_stock = models.PositiveIntegerField(default=5)
    maximum_stock = models.PositiveIntegerField(default=100)
    unit_price = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    storage_location = models.CharField(max_length=80, blank=True, default="BIN-A1")
    warehouse = models.ForeignKey(
        Warehouse, null=True, blank=True, on_delete=models.SET_NULL, related_name="spare_parts"
    )
    supplier = models.ForeignKey(
        Supplier, null=True, blank=True, on_delete=models.SET_NULL, related_name="spare_parts"
    )
    average_lead_time = models.PositiveIntegerField(
        default=7, validators=[MinValueValidator(1)], help_text="Average replenishment lead time in days"
    )
    criticality_level = models.CharField(
        max_length=15, choices=Criticality.choices, default=Criticality.MEDIUM
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["part_id"]

    def save(self, *args, **kwargs):
        if not self.part_id:
            suffix = uuid.uuid4().hex[:6].upper()
            self.part_id = f"PRT-{suffix}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.part_id} | {self.part_name} ({self.part_number})"

    @property
    def stock_status(self) -> str:
        if self.current_stock <= 0:
            return "OUT_OF_STOCK"
        if self.current_stock <= self.minimum_stock:
            return "LOW_STOCK"
        if self.maximum_stock > 0 and self.current_stock > self.maximum_stock:
            return "OVERSTOCK"
        return "OPTIMAL"

    @property
    def stock_status_label(self) -> str:
        labels = {
            "OUT_OF_STOCK": "Out of Stock",
            "LOW_STOCK": "Low Stock",
            "OPTIMAL": "In Stock",
            "OVERSTOCK": "Overstock",
        }
        return labels[self.stock_status]

    @property
    def stock_value(self) -> Decimal:
        return Decimal(self.current_stock) * self.unit_price

    @property
    def active_forecast(self):
        return self.forecasts.filter(is_active=True).order_by("-created_at").first()

    def delete_safeguard_reasons(self) -> list[str]:
        """Return reasons why this part should not be hard-deleted."""
        reasons = []
        if self.po_items.filter(purchase_order__status__in=["DRAFT", "PENDING", "APPROVED", "ORDERED", "PARTIALLY_RECEIVED"]).exists():
            reasons.append("Part is referenced by an active/open Purchase Order.")
        if self.part_requests.filter(status__in=["PENDING", "APPROVED"]).exists():
            reasons.append("Part has pending or approved Maintenance Requests.")
        if self.current_stock > 0:
            reasons.append(f"Part still has {self.current_stock} units in physical stock.")
        return reasons


class StockMovement(models.Model):
    class MovementType(models.TextChoices):
        INITIAL = "INITIAL", "Initial Stock"
        CONSUMPTION = "CONSUMPTION", "Maintenance Consumption"
        PO_RECEIPT = "PO_RECEIPT", "Purchase Order Receipt"
        ADJUSTMENT = "ADJUSTMENT", "Manual Adjustment"
        RETURN = "RETURN", "Store Return"

    spare_part = models.ForeignKey(SparePart, on_delete=models.CASCADE, related_name="stock_movements")
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)
    quantity_change = models.IntegerField()
    balance_after = models.IntegerField()
    reference = models.CharField(max_length=80, blank=True, default="")
    notes = models.CharField(max_length=255, blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        sign = "+" if self.quantity_change > 0 else ""
        return f"{self.spare_part.part_id} {sign}{self.quantity_change} ({self.movement_type})"


class ConsumptionRecord(models.Model):
    class MaintenanceType(models.TextChoices):
        PREVENTIVE = "PREVENTIVE", "Preventive Maintenance"
        CORRECTIVE = "CORRECTIVE", "Corrective Maintenance"
        BREAKDOWN = "BREAKDOWN", "Emergency Breakdown"
        OVERHAUL = "OVERHAUL", "Scheduled Overhaul"
        INSPECTION = "INSPECTION", "Inspection / Calibration"

    record_id = models.CharField(max_length=32, unique=True, db_index=True)
    spare_part = models.ForeignKey(
        SparePart, on_delete=models.CASCADE, related_name="consumption_records"
    )
    consumption_date = models.DateField(db_index=True)
    quantity_consumed = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    machine_id = models.CharField(max_length=80)
    department = models.CharField(max_length=100)
    maintenance_type = models.CharField(
        max_length=20, choices=MaintenanceType.choices, default=MaintenanceType.PREVENTIVE
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    notes = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-consumption_date", "-id"]
        indexes = [
            models.Index(fields=["spare_part", "consumption_date"]),
        ]

    def save(self, *args, **kwargs):
        if not self.record_id:
            suffix = uuid.uuid4().hex[:7].upper()
            self.record_id = f"CSM-{suffix}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.record_id}: {self.spare_part.part_id} x{self.quantity_consumed} on {self.consumption_date}"
