"""Views for ML Demand Forecasting Center, Algorithm Comparison, and Inventory Optimization."""
import json
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import role_required
from accounts.models import AuditLog, SystemSettings, User
from inventory.models import SparePart
from inventory.services import export_optimization_excel
from .engine import evaluate_all_algorithms, forecast_single_part, run_batch_forecast
from .models import ForecastRun, PartForecast


@login_required
@role_required(User.Role.ADMIN, User.Role.MANAGER)
def forecast_center_view(request):
    sys_settings = SystemSettings.get_solo()
    if request.method == "POST":
        algorithm = request.POST.get("algorithm", ForecastRun.Algorithm.BEST_AUTO)
        try:
            horizon_days = int(request.POST.get("horizon_days", sys_settings.default_forecast_horizon_days))
            horizon_days = max(7, min(365, horizon_days))
        except ValueError:
            horizon_days = 30

        run = run_batch_forecast(
            algorithm=algorithm,
            horizon_days=horizon_days,
            user=request.user,
            notes="Batch run from Demand Forecasting Center",
        )
        AuditLog.objects.create(
            user=request.user,
            action="BATCH_FORECAST_RUN",
            module="Forecasting",
            object_repr=f"Run #{run.id} ({run.get_algorithm_display()})",
            details=f"Parts={run.parts_processed}, Avg Accuracy={run.avg_accuracy_pct}%",
        )
        messages.success(
            request,
            f"ML Forecasting Run #{run.id} completed across {run.parts_processed} spare parts "
            f"(Avg Accuracy: {run.avg_accuracy_pct:.1f}%).",
        )
        return redirect("forecasting:forecast_center")

    active_forecasts = (
        PartForecast.objects.filter(is_active=True)
        .select_related("spare_part", "spare_part__category", "spare_part__supplier")
        .order_by("-predicted_demand")
    )
    recent_runs = ForecastRun.objects.select_related("executed_by")[:8]
    algo_filter = request.GET.get("algorithm", "")
    if algo_filter:
        active_forecasts = active_forecasts.filter(algorithm=algo_filter)

    return render(
        request,
        "forecasting/forecast_center.html",
        {
            "active_forecasts": active_forecasts,
            "recent_runs": recent_runs,
            "algorithm_choices": ForecastRun.Algorithm.choices,
            "algo_filter": algo_filter,
            "default_horizon": sys_settings.default_forecast_horizon_days,
        },
    )


@login_required
@role_required(User.Role.ADMIN, User.Role.MANAGER)
def part_forecast_detail_view(request, part_pk):
    part = get_object_or_404(SparePart.objects.select_related("category", "supplier"), pk=part_pk)
    sys_settings = SystemSettings.get_solo()
    horizon_days = int(request.GET.get("horizon", sys_settings.default_forecast_horizon_days))

    if request.method == "POST":
        selected_algo = request.POST.get("algorithm", ForecastRun.Algorithm.BEST_AUTO)
        horizon_days = int(request.POST.get("horizon_days", horizon_days))
        run = ForecastRun.objects.create(
            algorithm=selected_algo,
            horizon_days=horizon_days,
            executed_by=request.user,
            notes=f"Single-part run for {part.part_id}",
        )
        pf = forecast_single_part(part, run, selected_algo, horizon_days, sys_settings)
        run.parts_processed = 1
        run.avg_accuracy_pct = pf.forecast_accuracy_pct
        run.save(update_fields=["parts_processed", "avg_accuracy_pct"])
        messages.success(
            request,
            f"Forecast updated for {part.part_id} using {pf.get_algorithm_display()} "
            f"(Predicted {horizon_days}d demand: {pf.predicted_demand:.1f} units).",
        )
        return redirect("forecasting:part_forecast_detail", part_pk=part.pk)

    comparison = evaluate_all_algorithms(part, horizon_days=horizon_days)
    active_forecast = part.active_forecast

    series = active_forecast.series_json if active_forecast else {}
    return render(
        request,
        "forecasting/part_forecast_detail.html",
        {
            "part": part,
            "active_forecast": active_forecast,
            "comparison": comparison,
            "horizon_days": horizon_days,
            "algorithm_choices": ForecastRun.Algorithm.choices,
            "series_json": json.dumps(series),
            "feature_importance_json": json.dumps(
                active_forecast.feature_importance_json if active_forecast else {}
            ),
        },
    )


@login_required
@role_required(User.Role.ADMIN, User.Role.MANAGER)
def optimization_list_view(request):
    risk_filter = request.GET.get("risk", "")
    movement_filter = request.GET.get("movement", "")
    qs = (
        PartForecast.objects.filter(is_active=True)
        .select_related("spare_part", "spare_part__category", "spare_part__supplier")
        .order_by("-recommended_order_qty", "days_of_supply")
    )
    if risk_filter:
        qs = qs.filter(shortage_risk=risk_filter)
    if movement_filter:
        qs = qs.filter(movement_class=movement_filter)

    if request.GET.get("export") == "xlsx":
        return export_optimization_excel(qs)

    reorder_needed_count = qs.filter(recommended_order_qty__gt=0).count()
    critical_risk_count = qs.filter(shortage_risk__in=["CRITICAL", "HIGH"]).count()
    fast_count = qs.filter(movement_class="FAST").count()
    slow_count = qs.filter(movement_class__in=["SLOW", "NON_MOVING"]).count()

    return render(
        request,
        "forecasting/optimization_list.html",
        {
            "forecasts": qs,
            "risk_filter": risk_filter,
            "movement_filter": movement_filter,
            "reorder_needed_count": reorder_needed_count,
            "critical_risk_count": critical_risk_count,
            "fast_count": fast_count,
            "slow_count": slow_count,
        },
    )
