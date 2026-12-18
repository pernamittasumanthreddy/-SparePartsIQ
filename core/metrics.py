"""Reusable inventory and procurement KPI snapshot calculations."""
from decimal import Decimal
from django.db.models import F
from inventory.models import SparePart
from procurement.models import PurchaseOrder


def compute_inventory_kpis() -> dict:
    """Compute core inventory and procurement summary KPIs."""
    parts = list(SparePart.objects.all())
    total_value = sum((p.stock_value for p in parts), Decimal("0.00"))
    low_stock = SparePart.objects.filter(current_stock__gt=0, current_stock__lte=F("minimum_stock")).count()
    out_of_stock = SparePart.objects.filter(current_stock__lte=0).count()
    open_pos = PurchaseOrder.objects.exclude(
        status__in=[PurchaseOrder.Status.RECEIVED, PurchaseOrder.Status.CANCELLED]
    ).count()
    return {
        "total_parts": len(parts),
        "total_units": sum(p.current_stock for p in parts),
        "total_value": float(total_value),
        "low_stock_items": low_stock,
        "out_of_stock_items": out_of_stock,
        "open_purchase_orders": open_pos,
    }
