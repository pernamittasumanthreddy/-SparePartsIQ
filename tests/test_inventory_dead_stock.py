"""Tests for dead-stock detection helper."""
from decimal import Decimal
import pytest
from inventory.dead_stock import find_dead_stock_parts
from inventory.models import SparePart


@pytest.mark.django_db
def test_find_dead_stock_parts(sample_catalog):
    dead = SparePart.objects.create(
        part_id="PRT-DEAD-01",
        part_name="Legacy Relay",
        part_number="RLY-OLD-1",
        category=sample_catalog["category"],
        current_stock=10,
        unit_price=Decimal("15.00"),
    )
    found = find_dead_stock_parts(lookback_days=90)
    assert dead in found
    assert sample_catalog["part"] not in found
