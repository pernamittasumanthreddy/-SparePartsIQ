"""Tests for category inventory valuation aggregation helper."""
from decimal import Decimal
import pytest
from inventory.valuation import valuation_by_category


@pytest.mark.django_db
def test_valuation_by_category(sample_catalog):
    rows = valuation_by_category()
    assert len(rows) == 1
    assert rows[0]["category"] == "Bearings"
    assert rows[0]["units"] == 12
    assert rows[0]["value"] == Decimal("300.00")


def test_inventory_valuation_report_module_doc():
    """Verify helper module defines a module docstring."""
    import inventory.valuation as mod
    assert mod.__doc__ is not None and len(mod.__doc__.strip()) > 10
