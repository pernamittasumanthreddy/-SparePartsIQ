# SparePartsIQ Architecture & ML Forecasting Pipeline

## System Overview

SparePartsIQ is organized into six decoupled Django applications:

| App | Responsibility |
| --- | --- |
| `accounts` | Custom `User` roles (`ADMIN`, `MANAGER`, `STAFF`), RBAC decorators/permissions, `SystemSettings`, `AuditLog` |
| `inventory` | `Warehouse`, `Category`, `Supplier`, `SparePart`, `StockMovement`, `ConsumptionRecord`, CSV/Excel import/export |
| `forecasting` | Local ML forecasting engine (`engine.py`), `ForecastRun`, `PartForecast`, Joblib model artifacts, Celery tasks |
| `procurement` | `PurchaseOrder`, `PurchaseOrderItem`, `SparePartRequest`, automatic stock replenishment & deduction |
| `api` | Django REST Framework ViewSets, filtering, JWT/session auth, forecast trigger & algorithm benchmark endpoints |
| `core` | 10-KPI Industrial Dashboard, 6 Chart.js datasets, ABC Pareto & Supplier SLA Analytics, `seed_data` command |

---

## Local Machine Learning Pipeline (`forecasting/engine.py`)

All models train and run 100% locally in Python—zero external AI APIs are used.

### 1. Time-Series Construction
- `build_monthly_series(spare_part)` aggregates `ConsumptionRecord` quantities by calendar month (`MS` frequency) and fills zero-consumption gaps so intermittent demand is modeled accurately.

### 2. Feature Engineering (for Tree Models)
- **Cyclical seasonality**: `month_sin`, `month_cos`, `quarter`, `month_num`
- **Autoregressive lags**: `lag_1`, `lag_2`, `lag_3`, `lag_6`, `lag_12`
- **Rolling statistics**: `rolling_mean_3`, `rolling_std_3`, `rolling_mean_6`, `trend_idx`

### 3. Supported Forecasting Algorithms
1. **Moving Average (`MOVING_AVG`)**: Weighted moving average over trailing 4 months blended with linear trend slope.
2. **Exponential Smoothing (`EXP_SMOOTHING`)**: `statsmodels` Holt-Winters additive damped trend/seasonality (with SciPy `L-BFGS-B` damped Holt optimizer fallback).
3. **Random Forest Regressor (`RANDOM_FOREST`)**: `sklearn.ensemble.RandomForestRegressor` with recursive multi-step forecasting and `joblib` artifact persistence.
4. **XGBoost Regressor (`XGBOOST`)**: `xgboost.XGBRegressor` (`reg:squarederror`) with recursive multi-step forecasting and `joblib` artifact persistence.
5. **Seasonal Baseline (`SEASONAL_BASELINE`)**: Month-of-year seasonal index scaled by recent 6-month level momentum.

### 4. Walk-Forward Evaluation & Auto-Selection (`BEST_AUTO`)
- Holds out the trailing validation window ($h_{val} \in [2, 4]$ months) and computes **MAE**, **RMSE**, **MAPE**, **R²**, and **Forecast Accuracy %**.
- `BEST_AUTO` ranks all 5 models on the validation split and selects the lowest-RMSE model, then retrains on 100% of historical months.

---

## Inventory Optimization Formulas

- **Safety Stock**: $SS = Z \times \sigma_d \times \sqrt{L}$ (with minimum protection buffer for `CRITICAL` line-stop parts)
- **Reorder Point**: $ROP = (\bar{d} \times L) + SS$
- **Economic Order Quantity**: $EOQ = \sqrt{\frac{2 \cdot D_{annual} \cdot S}{H}}$
- **ABC Pareto Classification**: Cumulative annual consumption value ranked descending (`A`: top 80%, `B`: next 15%, `C`: remaining 5%).
