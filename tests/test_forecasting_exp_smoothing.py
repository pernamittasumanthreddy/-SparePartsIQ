"""Unit tests for Exponential Smoothing and SciPy Holt-Winters fallback."""
import numpy as np
import pandas as pd
from forecasting.engine import _forecast_exponential_smoothing, _holt_winters_fallback


def test_holt_winters_fallback_and_exp_smoothing():
    short = _holt_winters_fallback(np.array([5.0, 7.0]), steps=2)
    assert len(short) == 2
    assert np.allclose(short, 6.0)

    idx = pd.date_range("2025-01-01", periods=10, freq="MS")
    series = pd.Series([8, 9, 10, 11, 12, 13, 14, 15, 16, 17], index=idx, dtype=float)
    preds, meta = _forecast_exponential_smoothing(series, steps=4)
    assert len(preds) == 4
    assert all(v >= 0.0 for v in preds)
    assert "engine" in meta or "method" in meta


def test_forecasting_exp_smoothing_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
