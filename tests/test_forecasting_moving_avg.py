"""Unit tests for Moving Average and Seasonal Baseline forecasters."""
import pandas as pd
from forecasting.engine import _forecast_moving_average, _forecast_seasonal_baseline


def test_moving_average_and_seasonal_baseline():
    idx = pd.date_range("2025-01-01", periods=14, freq="MS")
    series = pd.Series([10, 12, 15, 11, 9, 13, 14, 16, 12, 10, 11, 15, 13, 14], index=idx, dtype=float)

    ma_preds, ma_meta = _forecast_moving_average(series, steps=3)
    assert len(ma_preds) == 3
    assert all(v >= 0.0 for v in ma_preds)
    assert "wma_base" in ma_meta

    sb_preds, sb_meta = _forecast_seasonal_baseline(series, steps=3)
    assert len(sb_preds) == 3
    assert all(v >= 0.0 for v in sb_preds)
    assert "recent_level" in sb_meta


def test_forecasting_moving_avg_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
