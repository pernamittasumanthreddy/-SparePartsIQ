# Local ML Demand Forecasting Algorithms

All models in `forecasting/engine.py` execute locally with zero external AI API calls:

1. **Moving Average (`MOVING_AVG`)**: Weighted moving average over trailing 4 months with linear momentum adjustment.
2. **Exponential Smoothing (`EXP_SMOOTHING`)**: Statsmodels Holt-Winters with SciPy Holt linear-trend fallback.
3. **Random Forest Regressor (`RANDOM_FOREST`)**: Recursive multi-step predictor using cyclical month encodings, lags (`1, 2, 3, 6, 12`), and rolling statistics, persisted via `joblib`.
4. **XGBoost Regressor (`XGBOOST`)**: Gradient-boosted trees trained on the same deterministic feature matrix, persisted via `joblib`.
5. **Seasonal Forecasting Baseline (`SEASONAL_BASELINE`)**: Calendar-month seasonal index blended with recent baseline trend.

## Validation Metrics
Walk-forward holdout validation reports **MAE**, **RMSE**, **MAPE**, **R²**, and bounded **Forecast Accuracy %**. `BEST_AUTO` selects the candidate with lowest validation RMSE.

---
*Maintained as part of SparePartsIQ documentation.*
