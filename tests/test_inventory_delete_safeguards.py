"""Tests for SparePart delete safeguard protections."""
from decimal import Decimal
import pytest
from procurement.models import PurchaseOrder, PurchaseOrderItem, SparePartRequest


@pytest.mark.django_db
def test_delete_safeguard_reasons(sample_catalog, staff_user, manager_user):
    part = sample_catalog["part"]
    sup = sample_catalog["supplier"]

    # Initially has stock = 12
    assert len(part.delete_safeguard_reasons()) == 1

    # Add pending request + active PO
    req = SparePartRequest.objects.create(
        spare_part=part,
        quantity_requested=2,
        machine_id="CNC-01",
        requested_by=staff_user,
    )
    po = PurchaseOrder.objects.create(supplier=sup, created_by=manager_user)
    PurchaseOrderItem.objects.create(
        purchase_order=po, spare_part=part, quantity_ordered=5, unit_cost=Decimal("25.00")
    )

    reasons = part.delete_safeguard_reasons()
    assert len(reasons) == 3

    # Clear all blockers
    part.current_stock = 0
    part.save()
    req.status = SparePartRequest.Status.REJECTED
    req.save()
    po.status = PurchaseOrder.Status.CANCELLED
    po.save()

    assert part.delete_safeguard_reasons() == []


def test_inventory_delete_safeguards_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
