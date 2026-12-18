"""Unit tests for Supplier delivery SLA statistics."""
import datetime
import pytest
from inventory.models import Supplier
from procurement.models import PurchaseOrder


@pytest.mark.django_db
def test_supplier_delivery_stats_without_and_with_history(manager_user):
    sup_high = Supplier.objects.create(code="SUP-HI", name="High Rated", avg_lead_time_days=4, rating=4.8)
    sup_low = Supplier.objects.create(code="SUP-LO", name="Low Rated", avg_lead_time_days=6, rating=3.2)

    assert sup_high.delivery_stats["has_history"] is False
    assert sup_high.delivery_stats["on_time_rate"] == 100.0
    assert sup_low.delivery_stats["on_time_rate"] == 85.0

    # Add 1 on-time and 1 late PO
    PurchaseOrder.objects.create(
        supplier=sup_high,
        status=PurchaseOrder.Status.RECEIVED,
        order_date=datetime.date(2026, 1, 1),
        expected_delivery_date=datetime.date(2026, 1, 5),
        actual_delivery_date=datetime.date(2026, 1, 4),
        created_by=manager_user,
    )
    PurchaseOrder.objects.create(
        supplier=sup_high,
        status=PurchaseOrder.Status.RECEIVED,
        order_date=datetime.date(2026, 1, 10),
        expected_delivery_date=datetime.date(2026, 1, 14),
        actual_delivery_date=datetime.date(2026, 1, 17),
        created_by=manager_user,
    )

    stats = sup_high.delivery_stats
    assert stats["has_history"] is True
    assert stats["total_received"] == 2
    assert stats["on_time_count"] == 1
    assert stats["on_time_rate"] == 50.0
    assert stats["actual_avg_lead_time"] == 5.0


def test_inventory_supplier_stats_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
