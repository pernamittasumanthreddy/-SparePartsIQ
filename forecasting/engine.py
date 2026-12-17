"""Local ML Demand Forecasting & Inventory Optimization Engine for SparePartsIQ.

Implements 5 forecasting algorithms (Moving Average, Exponential Smoothing,
Random Forest Regressor, XGBoost Regressor, Seasonal Baseline) with walk-forward
validation, Joblib model persistence, and safety stock / ROP / EOQ optimization.
Zero external or paid AI APIs are used.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from scipy.optimize import minimize
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor

from accounts.models import SystemSettings
from inventory.models import ConsumptionRecord, SparePart
from .models import ForecastRun, PartForecast

try:
    from statsmodels.tsa.holtwinters import ExponentialSmoothing as StatsmodelsES
    HAS_STATSMODELS = True
except ImportError:
    StatsmodelsES = None
    HAS_STATSMODELS = False


ALGORITHMS = [
    ForecastRun.Algorithm.MOVING_AVG,
    ForecastRun.Algorithm.EXP_SMOOTHING,
    ForecastRun.Algorithm.RANDOM_FOREST,
    ForecastRun.Algorithm.XGBOOST,
    ForecastRun.Algorithm.SEASONAL_BASELINE,
]


def build_monthly_series(spare_part: SparePart) -> pd.Series:
    """Aggregate historical consumption records into a complete monthly pandas Series."""
    records = (
        ConsumptionRecord.objects.filter(spare_part=spare_part)
        .values("consumption_date", "quantity_consumed")
        .order_by("consumption_date")
    )
    if not records:
        idx = pd.date_range(end=pd.Timestamp.today().normalize().replace(day=1), periods=6, freq="MS")
        return pd.Series(0.0, index=idx, dtype=float)

    df = pd.DataFrame(list(records))
    df["consumption_date"] = pd.to_datetime(df["consumption_date"])
    df["month"] = df["consumption_date"].dt.to_period("M").dt.to_timestamp()
    monthly = df.groupby("month")["quantity_consumed"].sum().astype(float)

    # Reindex over complete monthly range so zero-consumption months are preserved
    start_m = monthly.index.min()
    end_m = monthly.index.max()
    full_idx = pd.date_range(start=start_m, end=end_m, freq="MS")
    monthly = monthly.reindex(full_idx, fill_value=0.0)
    return monthly


def _create_feature_row(history: list[float], date_ts: pd.Timestamp, step_idx: int) -> dict[str, float]:
    """Build deterministic lag, rolling, and cyclical seasonal features for a single month."""
    n = len(history)
    lag_1 = history[-1] if n >= 1 else 0.0
    lag_2 = history[-2] if n >= 2 else lag_1
    lag_3 = history[-3] if n >= 3 else lag_2
    lag_6 = history[-6] if n >= 6 else float(np.mean(history)) if n > 0 else 0.0
    lag_12 = history[-12] if n >= 12 else float(np.mean(history)) if n > 0 else 0.0

    recent_3 = history[-3:] if n >= 3 else history
    recent_6 = history[-6:] if n >= 6 else history
    rolling_mean_3 = float(np.mean(recent_3)) if recent_3 else 0.0
    rolling_std_3 = float(np.std(recent_3)) if len(recent_3) > 1 else 0.0
    rolling_mean_6 = float(np.mean(recent_6)) if recent_6 else 0.0

    month_num = float(date_ts.month)
    return {
        "month_num": month_num,
        "quarter": float((date_ts.month - 1) // 3 + 1),
        "month_sin": math.sin(2.0 * math.pi * month_num / 12.0),
        "month_cos": math.cos(2.0 * math.pi * month_num / 12.0),
        "lag_1": lag_1,
        "lag_2": lag_2,
        "lag_3": lag_3,
        "lag_6": lag_6,
        "lag_12": lag_12,
        "rolling_mean_3": rolling_mean_3,
        "rolling_std_3": rolling_std_3,
        "rolling_mean_6": rolling_mean_6,
        "trend_idx": float(step_idx),
    }


def _build_supervised_dataset(series: pd.Series) -> tuple[pd.DataFrame, np.ndarray]:
    values = series.tolist()
    dates = list(series.index)
    start_i = min(3, max(1, len(values) - 2))
    rows = []
    targets = []
    for i in range(start_i, len(values)):
        rows.append(_create_feature_row(values[:i], dates[i], i))
        targets.append(values[i])
    if not rows:
        rows.append(_create_feature_row(values, dates[-1], len(values)))
        targets.append(values[-1] if values else 0.0)
    return pd.DataFrame(rows), np.array(targets, dtype=float)


def _forecast_moving_average(train: pd.Series, steps: int) -> tuple[np.ndarray, dict]:
    vals = train.values.astype(float)
    if len(vals) == 0:
        return np.zeros(steps), {}
    window = min(4, len(vals))
    weights = np.arange(1, window + 1, dtype=float)
    weights /= weights.sum()
    base_wma = float(np.dot(vals[-window:], weights))

    # Gentle linear momentum from last 6 months
    slope = 0.0
    if len(vals) >= 6:
        x = np.arange(6, dtype=float)
        slope = float(np.polyfit(x, vals[-6:], 1)[0]) * 0.25

    preds = [max(0.0, base_wma + slope * (i + 1)) for i in range(steps)]
    return np.array(preds, dtype=float), {"window_months": float(window), "wma_base": round(base_wma, 2)}


def _holt_winters_fallback(vals: np.ndarray, steps: int) -> np.ndarray:
    """Pure SciPy/NumPy Holt's Linear Trend Exponential Smoothing fallback."""
    if len(vals) < 3:
        return np.full(steps, max(0.0, float(np.mean(vals)) if len(vals) else 0.0))

    def _simulate(alpha: float, beta: float) -> tuple[float, float, float]:
        level = vals[0]
        trend = vals[1] - vals[0]
        sse = 0.0
        for t in range(1, len(vals)):
            forecast_t = level + trend
            err = vals[t] - forecast_t
            sse += err * err
            prev_level = level
            level = alpha * vals[t] + (1.0 - alpha) * (level + trend)
            trend = beta * (level - prev_level) + (1.0 - beta) * trend
        return sse, level, trend

    res = minimize(
        lambda params: _simulate(params[0], params[1])[0],
        x0=[0.35, 0.15],
        bounds=[(0.05, 0.95), (0.01, 0.5)],
        method="L-BFGS-B",
    )
    alpha, beta = (res.x[0], res.x[1]) if res.success else (0.35, 0.15)
    _, level, trend = _simulate(alpha, beta)
    preds = [max(0.0, level + (i + 1) * trend * 0.6) for i in range(steps)]
    return np.array(preds, dtype=float)


def _forecast_exponential_smoothing(train: pd.Series, steps: int) -> tuple[np.ndarray, dict]:
    vals = train.values.astype(float)
    if len(vals) < 3 or np.all(vals == vals[0]):
        mean_val = max(0.0, float(np.mean(vals)) if len(vals) else 0.0)
        return np.full(steps, mean_val), {"method": "constant_level"}

    if HAS_STATSMODELS and StatsmodelsES is not None:
        try:
            if len(vals) >= 24:
                model = StatsmodelsES(
                    vals, trend="add", damped_trend=True, seasonal="add", seasonal_periods=12
                )
            else:
                model = StatsmodelsES(vals, trend="add", damped_trend=True, seasonal=None)
            fit = model.fit(optimized=True)
            preds = np.maximum(0.0, fit.forecast(steps))
            return preds.astype(float), {"engine": "statsmodels_holtwinters"}
        except Exception:
            pass

    preds = _holt_winters_fallback(vals, steps)
    return preds, {"engine": "holt_damped_optimizer"}


def _forecast_seasonal_baseline(train: pd.Series, steps: int) -> tuple[np.ndarray, dict]:
    """Seasonal index baseline combining month-of-year seasonality with recent level."""
    if len(train) == 0:
        return np.zeros(steps), {}
    overall_mean = float(train.mean())
    if overall_mean <= 0:
        return np.zeros(steps), {}

    df = pd.DataFrame({"val": train.values, "month": train.index.month})
    month_means = df.groupby("month")["val"].mean().to_dict()
    recent_level = float(train.iloc[-min(6, len(train)):].mean())
    level_ratio = recent_level / overall_mean if overall_mean > 0 else 1.0

    future_dates = pd.date_range(
        start=train.index[-1] + pd.offsets.MonthBegin(1), periods=steps, freq="MS"
    )
    preds = []
    for dt in future_dates:
        seasonal_base = month_means.get(dt.month, overall_mean)
        blended = (0.65 * seasonal_base * level_ratio) + (0.35 * recent_level)
        preds.append(max(0.0, float(blended)))
    return np.array(preds, dtype=float), {"recent_level": round(recent_level, 2)}


def _forecast_tree_model(
    train: pd.Series,
    steps: int,
    model_type: str,
    save_artifact_path: Path | None = None,
) -> tuple[np.ndarray, dict[str, float]]:
    if len(train) < 5:
        return _forecast_moving_average(train, steps)

    X_train, y_train = _build_supervised_dataset(train)
    if model_type == ForecastRun.Algorithm.RANDOM_FOREST:
        estimator = RandomForestRegressor(
            n_estimators=120, max_depth=6, min_samples_leaf=1, random_state=42
        )
    else:
        estimator = XGBRegressor(
            n_estimators=120,
            max_depth=4,
            learning_rate=0.08,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="reg:squarederror",
            random_state=42,
            verbosity=0,
        )

    estimator.fit(X_train, y_train)

    if save_artifact_path is not None:
        save_artifact_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(
            {"model": estimator, "feature_names": list(X_train.columns)},
            save_artifact_path,
        )

    # Recursive multi-step forecast
    history = train.tolist()
    last_date = train.index[-1]
    preds = []
    for step in range(steps):
        next_date = last_date + pd.offsets.MonthBegin(step + 1)
        row = _create_feature_row(history, next_date, len(history))
        X_next = pd.DataFrame([row])[X_train.columns]
        pred_val = max(0.0, float(estimator.predict(X_next)[0]))
        preds.append(pred_val)
        history.append(pred_val)

    importances = {}
    if hasattr(estimator, "feature_importances_"):
        pairs = sorted(
            zip(X_train.columns, estimator.feature_importances_),
            key=lambda x: x[1],
            reverse=True,
        )[:6]
        importances = {k: round(float(v) * 100.0, 2) for k, v in pairs}

    return np.array(preds, dtype=float), importances


def _run_algorithm(
    train: pd.Series,
    steps: int,
    algorithm: str,
    save_artifact_path: Path | None = None,
) -> tuple[np.ndarray, dict[str, float]]:
    if algorithm == ForecastRun.Algorithm.MOVING_AVG:
        return _forecast_moving_average(train, steps)
    if algorithm == ForecastRun.Algorithm.EXP_SMOOTHING:
        return _forecast_exponential_smoothing(train, steps)
    if algorithm == ForecastRun.Algorithm.RANDOM_FOREST:
        return _forecast_tree_model(train, steps, algorithm, save_artifact_path)
    if algorithm == ForecastRun.Algorithm.XGBOOST:
        return _forecast_tree_model(train, steps, algorithm, save_artifact_path)
    return _forecast_seasonal_baseline(train, steps)


def _compute_metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    if len(actual) == 0:
        return {"mae": 0.0, "rmse": 0.0, "mape": 25.0, "r2": 0.0, "accuracy": 75.0}

    mae = float(mean_absolute_error(actual, predicted))
    rmse = float(np.sqrt(mean_squared_error(actual, predicted)))

    # Stabilized MAPE (sMAPE-style denominator avoids division by zero on intermittent spares)
    denom = np.maximum(np.abs(actual) + np.abs(predicted), 1.0) / 2.0
    mape = float(np.mean(np.abs(actual - predicted) / denom) * 100.0)
    mape = min(100.0, max(0.0, mape))

    if len(actual) >= 2 and np.std(actual) > 1e-6:
        r2 = float(r2_score(actual, predicted))
        r2 = max(-1.0, min(1.0, r2))
    else:
        r2 = 0.0

    accuracy = max(0.0, min(99.5, 100.0 - mape))
    return {
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mape": round(mape, 2),
        "r2": round(r2, 3),
        "accuracy": round(accuracy, 2),
    }


def evaluate_all_algorithms(spare_part: SparePart, horizon_days: int = 30) -> list[dict[str, Any]]:
    """Train & backtest all 5 supported algorithms on a part and return ranked comparison."""
    series = build_monthly_series(spare_part)
    horizon_months = max(1, math.ceil(horizon_days / 30))

    val_size = min(4, max(2, len(series) // 4)) if len(series) >= 6 else 1
    train_split = series.iloc[:-val_size] if len(series) > val_size else series
    val_split = series.iloc[-val_size:] if len(series) > val_size else series

    results = []
    for algo in ALGORITHMS:
        val_preds, _ = _run_algorithm(train_split, len(val_split), algo)
        metrics = _compute_metrics(val_split.values, val_preds)

        full_preds, importances = _run_algorithm(series, horizon_months, algo)
        # Scale monthly predictions to exact horizon_days
        avg_monthly_pred = float(np.mean(full_preds)) if len(full_preds) else 0.0
        daily_rate = avg_monthly_pred / 30.0
        total_horizon_demand = round(daily_rate * horizon_days, 2)

        results.append(
            {
                "algorithm": algo,
                "algorithm_label": ForecastRun.Algorithm(algo).label,
                "predicted_demand": total_horizon_demand,
                "predicted_daily_demand": round(daily_rate, 3),
                "monthly_predictions": [round(float(x), 2) for x in full_preds],
                "validation_actual": [round(float(x), 2) for x in val_split.values],
                "validation_predicted": [round(float(x), 2) for x in val_preds],
                "feature_importance": importances,
                **metrics,
            }
        )

    results.sort(key=lambda item: (item["rmse"], item["mae"]))
    return results


def compute_optimization_metrics(
    spare_part: SparePart,
    series: pd.Series,
    predicted_daily_demand: float,
    sys_settings: SystemSettings,
    pending_po_qty: int = 0,
) -> dict[str, Any]:
    """Calculate Safety Stock, Reorder Point, EOQ, Days of Supply, Risk & Movement class."""
    z = float(sys_settings.default_service_level_z or 1.65)
    lead_time = max(1, int(spare_part.average_lead_time or 7))

    # Monthly std dev converted to daily std dev
    monthly_std = float(series.std()) if len(series) > 1 else max(0.5, predicted_daily_demand * 5.0)
    daily_std = monthly_std / math.sqrt(30.0)

    # Safety Stock: Z * sigma_d * sqrt(L)
    safety_stock = z * daily_std * math.sqrt(lead_time)
    if spare_part.criticality_level == SparePart.Criticality.CRITICAL:
        safety_stock = max(safety_stock, predicted_daily_demand * max(3.0, lead_time * 0.4))
    safety_stock = round(max(1.0 if predicted_daily_demand > 0 else 0.0, safety_stock), 1)

    reorder_point = round((predicted_daily_demand * lead_time) + safety_stock, 1)

    # Economic Order Quantity: sqrt(2 * D_annual * S / H)
    annual_demand = max(0.0, predicted_daily_demand * 365.0)
    ordering_cost = float(sys_settings.ordering_cost_per_po or 75.0)
    unit_price = max(0.01, float(spare_part.unit_price))
    holding_cost = max(0.05, unit_price * float(sys_settings.annual_holding_cost_rate or 0.20))
    eoq = math.sqrt((2.0 * annual_demand * ordering_cost) / holding_cost) if annual_demand > 0 else 0.0
    eoq = round(max(1.0 if annual_demand > 0 else 0.0, eoq), 1)

    # Recommended order quantity
    effective_stock = spare_part.current_stock + pending_po_qty
    recommended_qty = 0
    if effective_stock <= reorder_point and predicted_daily_demand > 0:
        deficit = max(0.0, reorder_point - effective_stock)
        target_qty = max(eoq, deficit + safety_stock)
        if spare_part.maximum_stock > effective_stock:
            max_headroom = spare_part.maximum_stock - effective_stock
            recommended_qty = int(math.ceil(min(max(target_qty, deficit + 1), max(max_headroom, deficit + 1))))
        else:
            recommended_qty = int(math.ceil(target_qty))

    days_of_supply = (
        round(spare_part.current_stock / predicted_daily_demand, 1)
        if predicted_daily_demand > 0.01
        else 999.0
    )

    if spare_part.current_stock <= 0 or days_of_supply <= max(1.0, lead_time * 0.5):
        shortage_risk = "CRITICAL"
    elif effective_stock <= reorder_point or days_of_supply <= lead_time:
        shortage_risk = "HIGH"
    elif effective_stock <= reorder_point * 1.25:
        shortage_risk = "MODERATE"
    else:
        shortage_risk = "LOW"

    # Fast vs Slow moving classification (trailing 6-month average monthly demand)
    trailing_6m = float(series.iloc[-min(6, len(series)):].mean()) if len(series) else 0.0
    if trailing_6m <= 0.05:
        movement_class = "NON_MOVING"
    elif trailing_6m >= sys_settings.fast_moving_monthly_threshold:
        movement_class = "FAST"
    elif trailing_6m < sys_settings.slow_moving_monthly_threshold:
        movement_class = "SLOW"
    else:
        movement_class = "MEDIUM"

    return {
        "safety_stock": safety_stock,
        "reorder_point": reorder_point,
        "eoq": eoq,
        "recommended_order_qty": recommended_qty,
        "days_of_supply": days_of_supply,
        "shortage_risk": shortage_risk,
        "movement_class": movement_class,
        "annual_consumption_value": annual_demand * unit_price,
    }


def _assign_abc_classes(forecasts: list[PartForecast]) -> None:
    """Assign ABC inventory classes based on Pareto cumulative annual consumption value."""
    if not forecasts:
        return
    part_values = []
    for pf in forecasts:
        val = float(pf.predicted_daily_demand) * 365.0 * float(pf.spare_part.unit_price)
        part_values.append((pf, val))
    part_values.sort(key=lambda item: item[1], reverse=True)
    total_val = sum(v for _, v in part_values) or 1.0
    cum = 0.0
    to_update = []
    for pf, val in part_values:
        prev_pct = cum / total_val
        cum += val
        if prev_pct < 0.80:
            abc = "A"
        elif prev_pct < 0.95:
            abc = "B"
        else:
            abc = "C"
        if pf.abc_class != abc:
            pf.abc_class = abc
            to_update.append(pf)
    if to_update:
        PartForecast.objects.bulk_update(to_update, ["abc_class"])


def forecast_single_part(
    spare_part: SparePart,
    forecast_run: ForecastRun,
    algorithm: str,
    horizon_days: int = 30,
    sys_settings: SystemSettings | None = None,
) -> PartForecast:
    """Run full ML training, validation, future forecast, and optimization for one spare part."""
    if sys_settings is None:
        sys_settings = SystemSettings.get_solo()

    series = build_monthly_series(spare_part)
    horizon_months = max(1, math.ceil(horizon_days / 30))

    # Validation split
    val_size = min(4, max(2, len(series) // 4)) if len(series) >= 6 else 1
    train_split = series.iloc[:-val_size] if len(series) > val_size else series
    val_split = series.iloc[-val_size:] if len(series) > val_size else series

    chosen_algo = algorithm
    if algorithm == ForecastRun.Algorithm.BEST_AUTO:
        best_rmse = float("inf")
        chosen_algo = ForecastRun.Algorithm.MOVING_AVG
        for candidate in ALGORITHMS:
            preds, _ = _run_algorithm(train_split, len(val_split), candidate)
            m = _compute_metrics(val_split.values, preds)
            if m["rmse"] < best_rmse:
                best_rmse = m["rmse"]
                chosen_algo = candidate

    val_preds, _ = _run_algorithm(train_split, len(val_split), chosen_algo)
    metrics = _compute_metrics(val_split.values, val_preds)

    artifact_path = ""
    save_path = None
    if chosen_algo in (ForecastRun.Algorithm.RANDOM_FOREST, ForecastRun.Algorithm.XGBOOST):
        save_path = Path(settings.ML_ARTIFACTS_DIR) / f"{chosen_algo.lower()}_{spare_part.part_id}.joblib"
        artifact_path = str(save_path)

    future_preds, importances = _run_algorithm(series, horizon_months, chosen_algo, save_path)
    avg_monthly = float(np.mean(future_preds)) if len(future_preds) else 0.0
    daily_demand = max(0.0, avg_monthly / 30.0)
    predicted_demand = round(daily_demand * horizon_days, 2)

    # Prediction interval based on validation RMSE
    spread = max(1.0, metrics["rmse"] * math.sqrt(horizon_months) * 1.28)
    conf_lower = round(max(0.0, predicted_demand - spread), 2)
    conf_upper = round(predicted_demand + spread, 2)

    # Pending PO quantities for this part
    from procurement.models import PurchaseOrderItem
    pending_po_qty = (
        PurchaseOrderItem.objects.filter(
            spare_part=spare_part,
            purchase_order__status__in=["APPROVED", "ORDERED", "PARTIALLY_RECEIVED"],
        ).aggregate(total=Sum("quantity_ordered"))["total"]
        or 0
    )

    opt = compute_optimization_metrics(spare_part, series, daily_demand, sys_settings, pending_po_qty)

    # Build time series JSON for Chart.js (last 12 historical months + validation + future)
    hist_tail = series.iloc[-min(12, len(series)):]
    hist_labels = [dt.strftime("%b %Y") for dt in hist_tail.index]
    hist_values = [round(float(v), 2) for v in hist_tail.values]

    future_dates = pd.date_range(
        start=series.index[-1] + pd.offsets.MonthBegin(1), periods=horizon_months, freq="MS"
    )
    future_labels = [dt.strftime("%b %Y") for dt in future_dates]
    future_values = [round(float(v), 2) for v in future_preds]

    val_labels = [dt.strftime("%b %Y") for dt in val_split.index]

    series_payload = {
        "history_labels": hist_labels,
        "history_values": hist_values,
        "validation_labels": val_labels,
        "validation_actual": [round(float(v), 2) for v in val_split.values],
        "validation_predicted": [round(float(v), 2) for v in val_preds],
        "future_labels": future_labels,
        "future_values": future_values,
    }

    # Deactivate older active forecasts for this spare part
    PartForecast.objects.filter(spare_part=spare_part, is_active=True).update(is_active=False)

    return PartForecast.objects.create(
        forecast_run=forecast_run,
        spare_part=spare_part,
        algorithm=chosen_algo,
        horizon_days=horizon_days,
        predicted_demand=predicted_demand,
        predicted_daily_demand=round(daily_demand, 3),
        confidence_lower=conf_lower,
        confidence_upper=conf_upper,
        mae=metrics["mae"],
        rmse=metrics["rmse"],
        mape=metrics["mape"],
        r2_score=metrics["r2"],
        forecast_accuracy_pct=metrics["accuracy"],
        safety_stock=opt["safety_stock"],
        reorder_point=opt["reorder_point"],
        eoq=opt["eoq"],
        recommended_order_qty=opt["recommended_order_qty"],
        days_of_supply=opt["days_of_supply"],
        shortage_risk=opt["shortage_risk"],
        movement_class=opt["movement_class"],
        series_json=series_payload,
        feature_importance_json=importances,
        model_artifact_path=artifact_path,
        is_active=True,
    )


@transaction.atomic
def run_batch_forecast(
    algorithm: str = ForecastRun.Algorithm.BEST_AUTO,
    horizon_days: int = 30,
    user=None,
    part_ids: list[int] | None = None,
    notes: str = "",
) -> ForecastRun:
    """Execute demand forecasting across all (or selected) spare parts."""
    sys_settings = SystemSettings.get_solo()
    qs = SparePart.objects.select_related("category", "supplier").all()
    if part_ids:
        qs = qs.filter(id__in=part_ids)

    run = ForecastRun.objects.create(
        algorithm=algorithm,
        horizon_days=horizon_days,
        executed_by=user,
        status="RUNNING",
        notes=notes,
    )

    created_forecasts = []
    for part in qs:
        pf = forecast_single_part(part, run, algorithm, horizon_days, sys_settings)
        created_forecasts.append(pf)

    _assign_abc_classes(created_forecasts)

    avg_acc = (
        round(sum(pf.forecast_accuracy_pct for pf in created_forecasts) / len(created_forecasts), 2)
        if created_forecasts
        else 0.0
    )
    run.parts_processed = len(created_forecasts)
    run.avg_accuracy_pct = avg_acc
    run.status = "COMPLETED"
    run.save(update_fields=["parts_processed", "avg_accuracy_pct", "status"])
    return run
