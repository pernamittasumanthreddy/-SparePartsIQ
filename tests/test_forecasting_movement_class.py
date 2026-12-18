"""Unit tests for FAST/MEDIUM/SLOW/NON_MOVING demand classification."""
import pandas as pd
import pytest
from accounts.models import SystemSettings
from forecasting.engine import compute_optimization_metrics


@pytest.mark.django_db
@pytest.mark.parametrize(
    "monthly_vals,expected_class",
    [
        ([0.0, 0.0, 0.0, 0.0, 0.0, 0.0], "NON_MOVING"),
        ([1.0, 2.0, 1.0, 2.0, 1.0, 2.0], "SLOW"),
        ([6.0, 8.0, 7.0, 9.0, 8.0, 10.0], "MEDIUM"),
        ([18.0, 20.0, 16.0, 22.0, 19.0, 25.0], "FAST"),
    ],
)
def test_movement_classification(sample_catalog, monthly_vals, expected_class):
    sys_settings = SystemSettings.get_solo()
    idx = pd.date_range("2026-01-01", periods=len(monthly_vals), freq="MS")
    series = pd.Series(monthly_vals, index=idx)
    daily = float(series.mean()) / 30.0
    opt = compute_optimization_metrics(sample_catalog["part"], series, daily, sys_settings)
    assert opt["movement_class"] == expected_class


def test_forecasting_movement_class_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
