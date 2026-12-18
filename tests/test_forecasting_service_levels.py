"""Tests for safety stock sensitivity across service levels."""
from forecasting.service_levels import safety_stock_sensitivity


def test_safety_stock_sensitivity_monotonic():
    table = safety_stock_sensitivity(daily_std=1.5, lead_time_days=9)
    assert table["90%"] < table["95%"] < table["97.5%"] < table["99%"]


def test_forecasting_service_level_module_doc():
    """Verify helper module defines a module docstring."""
    import forecasting.service_levels as mod
    assert mod.__doc__ is not None and len(mod.__doc__.strip()) > 10
