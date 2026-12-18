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
