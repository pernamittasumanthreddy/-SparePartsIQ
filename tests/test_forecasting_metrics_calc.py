"""Unit tests for forecasting error and accuracy metric calculations."""
import numpy as np
from forecasting.engine import _compute_metrics


def test_compute_metrics_perfect_and_zero_actuals():
    perfect = _compute_metrics(np.array([10.0, 20.0, 30.0]), np.array([10.0, 20.0, 30.0]))
    assert perfect["mae"] == 0.0
    assert perfect["rmse"] == 0.0
    assert perfect["mape"] == 0.0
    assert perfect["r2"] == 1.0
    assert perfect["accuracy"] == 99.5

    zeros = _compute_metrics(np.array([0.0, 0.0]), np.array([0.0, 0.0]))
    assert zeros["mae"] == 0.0
    assert zeros["accuracy"] == 99.5

    noisy = _compute_metrics(np.array([10.0, 20.0]), np.array([12.0, 18.0]))
    assert noisy["mae"] == 2.0
    assert noisy["rmse"] == 2.0
    assert 0.0 <= noisy["accuracy"] <= 100.0


def test_forecasting_metrics_calc_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
