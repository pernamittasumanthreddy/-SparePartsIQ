"""Warehouse capacity utilization and valuation summary analytics."""
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

from .models import Warehouse


def compute_warehouse_summary() -> list[dict]:
    """Compute stored units, SKU count, valuation, and utilization % per warehouse."""
    summary = []
    for wh in Warehouse.objects.prefetch_related("spare_parts").order_by("code"):
        parts = list(wh.spare_parts.all())
        units = sum(p.current_stock for p in parts)
        val = float(sum((p.stock_value for p in parts), Decimal("0.00")))
        util_pct = round((units / wh.capacity_units) * 100.0, 2) if wh.capacity_units > 0 else 0.0
        summary.append({
            "code": wh.code,
            "name": wh.name,
            "sku_count": len(parts),
            "stored_units": units,
            "capacity_units": wh.capacity_units,
            "utilization_pct": util_pct,
            "stock_value": round(val, 2),
        })
    return summary


@login_required
def warehouse_summary_json_view(request):
    return JsonResponse({"warehouses": compute_warehouse_summary()})
