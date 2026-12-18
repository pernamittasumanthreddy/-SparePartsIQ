"""Tests for monthly seasonality index calculation."""
import pandas as pd
from forecasting.seasonality import compute_monthly_seasonality_indices


def test_compute_monthly_seasonality_indices():
    idx = pd.date_range("2025-01-01", periods=12, freq="MS")
    vals = [10, 10, 10, 10, 10, 20, 20, 10, 10, 10, 10, 10]
    series = pd.Series(vals, index=idx, dtype=float)
    indices = compute_monthly_seasonality_indices(series)
    assert len(indices) == 12
    assert indices[6] > indices[1]


def test_forecasting_seasonality_index_module_doc():
    """Verify helper module defines a module docstring."""
    import forecasting.seasonality as mod
    assert mod.__doc__ is not None and len(mod.__doc__.strip()) > 10
