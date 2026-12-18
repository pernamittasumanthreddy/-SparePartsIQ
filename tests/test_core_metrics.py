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
