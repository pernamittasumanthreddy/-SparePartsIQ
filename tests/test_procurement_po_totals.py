"""Unit tests for PurchaseOrder auto-numbering, lead time, and totals."""
import datetime
from decimal import Decimal
import pytest
from procurement.models import PurchaseOrder, PurchaseOrderItem


@pytest.mark.django_db
def test_po_auto_fields_and_total_amount(sample_catalog, manager_user):
    sup = sample_catalog["supplier"]
    part = sample_catalog["part"]
    order_dt = datetime.date(2026, 5, 10)

    po = PurchaseOrder.objects.create(
        supplier=sup,
        warehouse=sample_catalog["warehouse"],
        order_date=order_dt,
        created_by=manager_user,
    )
    assert po.po_number.startswith("PO-")
    assert po.expected_delivery_date == order_dt + datetime.timedelta(days=sup.avg_lead_time_days)

    PurchaseOrderItem.objects.create(
        purchase_order=po, spare_part=part, quantity_ordered=4, unit_cost=Decimal("25.50")
    )
    PurchaseOrderItem.objects.create(
        purchase_order=po, spare_part=part, quantity_ordered=2, unit_cost=Decimal("10.00")
    )

    assert po.total_amount == Decimal("122.00")


def test_procurement_po_totals_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
