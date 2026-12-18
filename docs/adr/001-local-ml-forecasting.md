# ADR-001: Local ML Forecasting Engine vs External APIs

## Status
Accepted

## Context
Industrial plants frequently operate in air-gapped or restricted networks and require deterministic, auditable demand forecasts without per-token API costs.

## Decision
Implement all five forecasting models locally using NumPy, SciPy, Statsmodels, Scikit-learn, and XGBoost, persisting trained models as `.joblib` artifacts in `ML_ARTIFACTS_DIR`.

---
*Maintained as part of SparePartsIQ documentation.*
