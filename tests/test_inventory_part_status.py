"""Unit tests for SparePart stock status thresholds and valuation."""
from decimal import Decimal
import pytest
from inventory.models import SparePart


@pytest.mark.django_db
@pytest.mark.parametrize(
    "current,minimum,maximum,expected_status,expected_label",
    [
        (0, 5, 50, "OUT_OF_STOCK", "Out of Stock"),
        (5, 5, 50, "LOW_STOCK", "Low Stock"),
        (20, 5, 50, "OPTIMAL", "In Stock"),
        (60, 5, 50, "OVERSTOCK", "Overstock"),
    ],
)
def test_spare_part_stock_status_and_label(
    sample_catalog, current, minimum, maximum, expected_status, expected_label
):
    part: SparePart = sample_catalog["part"]
    part.current_stock = current
    part.minimum_stock = minimum
    part.maximum_stock = maximum
    part.unit_price = Decimal("12.50")
    part.save()

    assert part.stock_status == expected_status
    assert part.stock_status_label == expected_label
    assert part.stock_value == Decimal(current) * Decimal("12.50")


def test_inventory_part_status_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
