"""Unit tests for forecast diagnostic helpers."""
from forecasting.diagnostics import grade_forecast_accuracy, relative_interval_width


def test_grade_forecast_accuracy():
    assert grade_forecast_accuracy(93.5) == "EXCELLENT"
    assert grade_forecast_accuracy(80.0) == "GOOD"
    assert grade_forecast_accuracy(60.0) == "FAIR"
    assert grade_forecast_accuracy(40.0) == "POOR"


def test_relative_interval_width():
    assert relative_interval_width(100.0, 80.0, 120.0) == 0.4
    assert relative_interval_width(0.0, 0.0, 5.0) == 0.0


def test_forecasting_accuracy_grading_module_doc():
    """Verify helper module defines a module docstring."""
    import forecasting.diagnostics as mod
    assert mod.__doc__ is not None and len(mod.__doc__.strip()) > 10
