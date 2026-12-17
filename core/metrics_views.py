"""JSON KPI metrics endpoint for external BI dashboards and live UI widgets."""
import datetime
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.http import JsonResponse
from django.utils import timezone

from forecasting.models import PartForecast
from inventory.models import ConsumptionRecord, SparePart
from procurement.models import PurchaseOrder


@login_required
def dashboard_metrics_json_view(request):
    """Return the 10 core industrial KPIs computed from database state."""
    parts = SparePart.objects.all()
    total_parts = parts.count()
    available_stock_units = sum(p.current_stock for p in parts)
    total_inventory_value = float(sum((p.stock_value for p in parts), Decimal("0.00")))
    low_stock_items = parts.filter(current_stock__gt=0, current_stock__lte=F("minimum_stock")).count()
    out_of_stock_items = parts.filter(current_stock__lte=0).count()

    active_forecasts = list(PartForecast.objects.filter(is_active=True))
    predicted_30d_demand = round(sum(pf.predicted_daily_demand * 30.0 for pf in active_forecasts), 1)
    forecast_accuracy = (
        round(sum(pf.forecast_accuracy_pct for pf in active_forecasts) / len(active_forecasts), 1)
        if active_forecasts
        else 0.0
    )
    pending_pos = PurchaseOrder.objects.filter(
        status__in=[
            PurchaseOrder.Status.DRAFT,
            PurchaseOrder.Status.PENDING,
            PurchaseOrder.Status.APPROVED,
            PurchaseOrder.Status.ORDERED,
            PurchaseOrder.Status.PARTIALLY_RECEIVED,
        ]
    ).count()

    cutoff_12m = timezone.localdate() - datetime.timedelta(days=365)
    annual_val = sum(
        (Decimal(c.quantity_consumed) * c.spare_part.unit_price for c in ConsumptionRecord.objects.filter(consumption_date__gte=cutoff_12m).select_related("spare_part")),
        Decimal("0.00"),
    )
    inventory_turnover = round(float(annual_val) / total_inventory_value, 2) if total_inventory_value > 0 else 0.0

    return JsonResponse({
        "total_parts": total_parts,
        "total_inventory_value": round(total_inventory_value, 2),
        "available_stock_units": available_stock_units,
        "low_stock_items": low_stock_items,
        "out_of_stock_items": out_of_stock_items,
        "predicted_30d_demand": predicted_30d_demand,
        "pending_purchase_orders": pending_pos,
        "inventory_turnover": inventory_turnover,
        "forecast_accuracy_pct": forecast_accuracy,
    })
