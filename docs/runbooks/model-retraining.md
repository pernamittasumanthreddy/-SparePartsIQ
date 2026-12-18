# Runbook: ML Model Retraining & Artifact Maintenance

1. Import updated monthly consumption records via **Consumption -> Import**.
2. Trigger `BEST_AUTO` batch forecasting from the Forecast Center or `POST /api/v1/forecasts/run/`.
3. Verify `.joblib` artifacts in `ML_ARTIFACTS_DIR` (`ml_artifacts/`).

---
*Maintained as part of SparePartsIQ documentation.*
