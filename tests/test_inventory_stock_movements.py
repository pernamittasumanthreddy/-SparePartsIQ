"""Unit tests for StockMovement ledger entries."""
import pytest
from inventory.models import StockMovement


@pytest.mark.django_db
def test_stock_movement_formatting_and_ordering(sample_catalog, staff_user):
    part = sample_catalog["part"]
    m1 = StockMovement.objects.create(
        spare_part=part,
        movement_type=StockMovement.MovementType.INITIAL,
        quantity_change=12,
        balance_after=12,
        created_by=staff_user,
    )
    m2 = StockMovement.objects.create(
        spare_part=part,
        movement_type=StockMovement.MovementType.CONSUMPTION,
        quantity_change=-3,
        balance_after=9,
        created_by=staff_user,
    )

    assert "+12" in str(m1)
    assert "-3" in str(m2)
    ordered = list(StockMovement.objects.filter(spare_part=part))
    assert ordered[0].pk == m2.pk
    assert ordered[1].pk == m1.pk


def test_inventory_stock_movements_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
