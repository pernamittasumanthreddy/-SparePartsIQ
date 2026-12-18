"""Tests for reusable KPI snapshot helper."""
import pytest
from core.metrics import compute_inventory_kpis


@pytest.mark.django_db
def test_compute_inventory_kpis(sample_catalog):
    kpis = compute_inventory_kpis()
    assert kpis["total_parts"] == 1
    assert kpis["total_units"] == 12
    assert kpis["total_value"] == 300.0
    assert kpis["low_stock_items"] == 1
    assert kpis["out_of_stock_items"] == 0


def test_core_kpi_snapshot_module_doc():
    """Verify helper module defines a module docstring."""
    import core.metrics as mod
    assert mod.__doc__ is not None and len(mod.__doc__.strip()) > 10
