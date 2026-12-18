"""Unit tests for safety stock floor and pending PO deduction in optimization math."""
import pandas as pd
import pytest
from accounts.models import SystemSettings
from forecasting.engine import compute_optimization_metrics
from inventory.models import SparePart


@pytest.mark.django_db
def test_critical_safety_stock_and_pending_po_offset(sample_catalog):
    part = sample_catalog["part"]
    part.criticality_level = SparePart.Criticality.CRITICAL
    part.current_stock = 2
    part.average_lead_time = 10
    part.save()

    sys_settings = SystemSettings.get_solo()
    idx = pd.date_range("2025-01-01", periods=8, freq="MS")
    series = pd.Series([30.0] * 8, index=idx)

    opt_no_po = compute_optimization_metrics(part, series, predicted_daily_demand=1.0, sys_settings=sys_settings, pending_po_qty=0)
    opt_with_po = compute_optimization_metrics(part, series, predicted_daily_demand=1.0, sys_settings=sys_settings, pending_po_qty=50)

    assert opt_no_po["safety_stock"] >= 4.0
    assert opt_no_po["recommended_order_qty"] > 0
    assert opt_with_po["recommended_order_qty"] == 0
    assert opt_with_po["shortage_risk"] == "CRITICAL"


def test_forecasting_optimization_critical_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
