"""Unit tests for deterministic ML feature engineering."""
import math
import pandas as pd
from forecasting.engine import _create_feature_row


def test_create_feature_row_lags_and_cyclical_months():
    history = [2.0, 4.0, 6.0, 8.0, 10.0, 12.0]
    row = _create_feature_row(history, pd.Timestamp("2026-06-01"), step_idx=6)

    assert row["month_num"] == 6.0
    assert row["quarter"] == 2.0
    assert math.isclose(row["month_sin"], math.sin(2.0 * math.pi * 6.0 / 12.0), abs_tol=1e-9)
    assert math.isclose(row["month_cos"], math.cos(2.0 * math.pi * 6.0 / 12.0), abs_tol=1e-9)
    assert row["lag_1"] == 12.0
    assert row["lag_2"] == 10.0
    assert row["lag_3"] == 8.0
    assert row["rolling_mean_3"] == 10.0
    assert row["rolling_mean_6"] == 7.0
    assert row["trend_idx"] == 6.0


def test_forecasting_feature_rows_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
