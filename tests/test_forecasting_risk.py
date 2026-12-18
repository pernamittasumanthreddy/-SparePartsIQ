"""Tests for lead-time stockout probability estimator."""
from forecasting.risk import estimate_stockout_probability


def test_estimate_stockout_probability():
    low_risk = estimate_stockout_probability(current_stock=100, daily_demand=2.0, daily_std=0.5, lead_time_days=5)
    high_risk = estimate_stockout_probability(current_stock=2, daily_demand=2.0, daily_std=0.5, lead_time_days=5)
    assert low_risk < 0.01
    assert high_risk > 0.90
