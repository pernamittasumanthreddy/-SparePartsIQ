"""Industrial Dashboard and Analytics & Reports views powered by real DB and ML data."""
import datetime
import json
from collections import defaultdict
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import F, Sum
from django.db.models.functions import TruncMonth
from django.shortcuts import render
from django.utils import timezone

from accounts.models import SystemSettings
from forecasting.models import PartForecast
from inventory.models import Category, ConsumptionRecord, SparePart, Supplier
from procurement.models import PurchaseOrder, PurchaseOrderItem, SparePartRequest


@login_required
def dashboard_view(request):
    sys_settings = SystemSettings.get_solo()
    parts = SparePart.objects.select_related("category", "supplier").all()

    total_parts = parts.count()
    total_units = sum(p.current_stock for p in parts)
    total_inventory_value = sum((p.stock_value for p in parts), Decimal("0.00"))
    low_stock_items = parts.filter(current_stock__gt=0, current_stock__lte=F("minimum_stock")).count()
    out_of_stock_items = parts.filter(current_stock__lte=0).count()

    # Active ML forecasts
    active_forecasts = list(
        PartForecast.objects.filter(is_active=True).select_related("spare_part")
    )
    predicted_30d_demand = round(
        sum(pf.predicted_daily_demand * 30.0 for pf in active_forecasts), 1
    )
    avg_forecast_accuracy = (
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

    # Real Supplier Delivery Performance across all received POs
    received_pos = PurchaseOrder.objects.filter(
        status=PurchaseOrder.Status.RECEIVED,
        actual_delivery_date__isnull=False,
        expected_delivery_date__isnull=False,
    )
    total_rec_pos = received_pos.count()
    if total_rec_pos > 0:
        on_time_pos = sum(
            1 for po in received_pos if po.actual_delivery_date <= po.expected_delivery_date
        )
        supplier_delivery_perf = round((on_time_pos / total_rec_pos) * 100.0, 1)
    else:
        suppliers = list(Supplier.objects.filter(is_active=True))
        supplier_delivery_perf = (
            round(sum(s.delivery_stats["on_time_rate"] for s in suppliers) / len(suppliers), 1)
            if suppliers
            else 100.0
        )

    # Real Inventory Turnover = Annualized COGS (12m consumption value) / Average Inventory Value
    cutoff_12m = timezone.localdate() - datetime.timedelta(days=365)
    recent_consumptions = ConsumptionRecord.objects.filter(
        consumption_date__gte=cutoff_12m
    ).select_related("spare_part")
    annual_consumption_value = sum(
        (Decimal(c.quantity_consumed) * c.spare_part.unit_price for c in recent_consumptions),
        Decimal("0.00"),
    )
    inventory_turnover = (
        round(float(annual_consumption_value / total_inventory_value), 2)
        if total_inventory_value > 0
        else 0.0
    )

    # --- CHART 1: Monthly Consumption Trend (Last 12 Months) ---
    monthly_rows = list(
        ConsumptionRecord.objects.annotate(month=TruncMonth("consumption_date"))
        .values("month")
        .annotate(total_qty=Sum("quantity_consumed"))
        .order_by("month")
    )
    last_12 = monthly_rows[-12:]
    consumption_labels = [r["month"].strftime("%b %Y") for r in last_12]
    consumption_values = [int(r["total_qty"]) for r in last_12]

    # --- CHART 2: Predicted vs Actual Demand (Aggregated across active forecasts) ---
    pva_actual_by_label = defaultdict(float)
    pva_pred_by_label = defaultdict(float)
    ordered_val_labels = []
    for pf in active_forecasts:
        s = pf.series_json or {}
        v_labels = s.get("validation_labels", [])
        v_actual = s.get("validation_actual", [])
        v_pred = s.get("validation_predicted", [])
        for lbl, act, prd in zip(v_labels, v_actual, v_pred):
            if lbl not in ordered_val_labels:
                ordered_val_labels.append(lbl)
            pva_actual_by_label[lbl] += float(act)
            pva_pred_by_label[lbl] += float(prd)
    # Include next month future prediction
    future_label = None
    future_sum = 0.0
    for pf in active_forecasts:
        s = pf.series_json or {}
        f_labels = s.get("future_labels", [])
        f_vals = s.get("future_values", [])
        if f_labels and f_vals:
            future_label = f_labels[0]
            future_sum += float(f_vals[0])

    pva_labels = ordered_val_labels[:]
    pva_actual = [round(pva_actual_by_label[lbl], 1) for lbl in pva_labels]
    pva_predicted = [round(pva_pred_by_label[lbl], 1) for lbl in pva_labels]
    if future_label:
        pva_labels.append(f"{future_label} (Forecast)")
        pva_actual.append(None)
        pva_predicted.append(round(future_sum, 1))

    # --- CHART 3: Stock Distribution by Category ---
    cat_labels = []
    cat_stock_units = []
    cat_stock_values = []
    for cat in Category.objects.prefetch_related("spare_parts").all():
        cat_parts = list(cat.spare_parts.all())
        if cat_parts:
            cat_labels.append(cat.name)
            cat_stock_units.append(sum(p.current_stock for p in cat_parts))
            cat_stock_values.append(round(float(sum(p.stock_value for p in cat_parts)), 2))

    # --- CHART 4: Fast-Moving vs Slow-Moving Parts ---
    mv_counts = {"FAST": 0, "MEDIUM": 0, "SLOW": 0, "NON_MOVING": 0}
    for pf in active_forecasts:
        mv_counts[pf.movement_class] = mv_counts.get(pf.movement_class, 0) + 1
    movement_labels = ["Fast-Moving", "Medium-Moving", "Slow-Moving", "Non-Moving"]
    movement_values = [
        mv_counts["FAST"],
        mv_counts["MEDIUM"],
        mv_counts["SLOW"],
        mv_counts["NON_MOVING"],
    ]

    # --- CHART 5: Monthly Inventory Value (Derived from monthly consumption & PO receipts) ---
    monthly_cons_val = defaultdict(float)
    for c in ConsumptionRecord.objects.select_related("spare_part").all():
        key = c.consumption_date.strftime("%Y-%m")
        monthly_cons_val[key] += float(c.quantity_consumed) * float(c.spare_part.unit_price)

    monthly_po_val = defaultdict(float)
    for item in PurchaseOrderItem.objects.select_related("purchase_order").filter(
        purchase_order__status=PurchaseOrder.Status.RECEIVED,
        purchase_order__actual_delivery_date__isnull=False,
    ):
        key = item.purchase_order.actual_delivery_date.strftime("%Y-%m")
        monthly_po_val[key] += float(item.quantity_received) * float(item.unit_cost)

    # Walk backwards from current inventory value over the last 12 months
    inv_val_labels = []
    inv_val_series = []
    running_val = float(total_inventory_value)
    today = timezone.localdate().replace(day=1)
    month_keys = []
    for i in range(12):
        # Compute month i months ago
        y = today.year
        m = today.month - i
        while m <= 0:
            m += 12
            y -= 1
        dt = datetime.date(y, m, 1)
        month_keys.append((dt.strftime("%Y-%m"), dt.strftime("%b %Y")))
    temp_points = []
    for m_key, m_lbl in month_keys:
        temp_points.append((m_lbl, round(max(0.0, running_val), 2)))
        # Previous month value ≈ current + consumption - receipts
        running_val = running_val + monthly_cons_val.get(m_key, 0.0) - monthly_po_val.get(m_key, 0.0)
    temp_points.reverse()
    inv_val_labels = [x[0] for x in temp_points]
    inv_val_series = [x[1] for x in temp_points]

    # --- CHART 6: Shortage Risk Distribution ---
    risk_counts = {"CRITICAL": 0, "HIGH": 0, "MODERATE": 0, "LOW": 0}
    for pf in active_forecasts:
        risk_counts[pf.shortage_risk] = risk_counts.get(pf.shortage_risk, 0) + 1
    risk_labels = ["Critical Risk", "High Risk", "Moderate Risk", "Low Risk"]
    risk_values = [
        risk_counts["CRITICAL"],
        risk_counts["HIGH"],
        risk_counts["MODERATE"],
        risk_counts["LOW"],
    ]

    # Actionable watchlists
    critical_parts = [
        p for p in parts if p.stock_status in ("OUT_OF_STOCK", "LOW_STOCK")
    ][:8]
    reorder_alerts = [
        pf for pf in active_forecasts if pf.recommended_order_qty > 0
    ]
    reorder_alerts.sort(key=lambda x: x.days_of_supply)
    recent_requests = SparePartRequest.objects.select_related("spare_part", "requested_by")[:6]

    context = {
        "kpi": {
            "total_parts": total_parts,
            "total_inventory_value": total_inventory_value,
            "available_stock_units": total_units,
            "low_stock_items": low_stock_items,
            "out_of_stock_items": out_of_stock_items,
            "predicted_30d_demand": predicted_30d_demand,
            "pending_pos": pending_pos,
            "supplier_delivery_perf": supplier_delivery_perf,
            "inventory_turnover": inventory_turnover,
            "forecast_accuracy": avg_forecast_accuracy,
        },
        "charts_json": json.dumps({
            "consumption": {"labels": consumption_labels, "values": consumption_values},
            "pred_vs_actual": {
                "labels": pva_labels,
                "actual": pva_actual,
                "predicted": pva_predicted,
            },
            "category_stock": {
                "labels": cat_labels,
                "units": cat_stock_units,
                "values": cat_stock_values,
            },
            "movement": {"labels": movement_labels, "values": movement_values},
            "inventory_value": {"labels": inv_val_labels, "values": inv_val_series},
            "shortage_risk": {"labels": risk_labels, "values": risk_values},
        }),
        "critical_parts": critical_parts,
        "reorder_alerts": reorder_alerts[:8],
        "recent_requests": recent_requests,
        "sys_settings": sys_settings,
    }
    return render(request, "core/dashboard.html", context)


@login_required
def analytics_view(request):
    """Detailed Inventory Analytics, ABC Classification, and Supplier Performance Reports."""
    active_forecasts = (
        PartForecast.objects.filter(is_active=True)
        .select_related("spare_part", "spare_part__category", "spare_part__supplier")
        .order_by("abc_class", "-predicted_demand")
    )
    abc_summary = {"A": {"count": 0, "value": 0.0}, "B": {"count": 0, "value": 0.0}, "C": {"count": 0, "value": 0.0}}
    for pf in active_forecasts:
        cls = pf.abc_class if pf.abc_class in abc_summary else "C"
        abc_summary[cls]["count"] += 1
        abc_summary[cls]["value"] += round(
            float(pf.predicted_daily_demand) * 365.0 * float(pf.spare_part.unit_price), 2
        )

    suppliers = Supplier.objects.all()
    supplier_perf = [{"supplier": s, "stats": s.delivery_stats} for s in suppliers]

    # Department consumption breakdown
    dept_rows = list(
        ConsumptionRecord.objects.values("department")
        .annotate(total_qty=Sum("quantity_consumed"))
        .order_by("-total_qty")
    )

    return render(
        request,
        "core/analytics.html",
        {
            "active_forecasts": active_forecasts,
            "abc_summary": abc_summary,
            "supplier_perf": supplier_perf,
            "dept_rows": dept_rows,
            "dept_chart_json": json.dumps({
                "labels": [r["department"] for r in dept_rows],
                "values": [int(r["total_qty"]) for r in dept_rows],
            }),
        },
    )
