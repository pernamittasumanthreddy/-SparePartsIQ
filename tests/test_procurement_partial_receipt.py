"""Tests for PO receiving stock increment and StockMovement audit entries."""
from decimal import Decimal
import pytest
from django.urls import reverse
from inventory.models import StockMovement
from procurement.models import PurchaseOrder, PurchaseOrderItem


@pytest.mark.django_db
def test_po_receive_remaining_quantity(client, sample_catalog, manager_user):
    part = sample_catalog["part"]
    starting_stock = part.current_stock
    po = PurchaseOrder.objects.create(
        supplier=sample_catalog["supplier"],
        status=PurchaseOrder.Status.PARTIALLY_RECEIVED,
        created_by=manager_user,
    )
    item = PurchaseOrderItem.objects.create(
        purchase_order=po,
        spare_part=part,
        quantity_ordered=10,
        quantity_received=4,
        unit_cost=Decimal("25.00"),
    )

    client.force_login(manager_user)
    resp = client.post(reverse("procurement:po_detail", args=[po.pk]), {"action": "receive"})
    assert resp.status_code == 302

    part.refresh_from_db()
    item.refresh_from_db()
    po.refresh_from_db()
    assert po.status == PurchaseOrder.Status.RECEIVED
    assert item.quantity_received == 10
    assert part.current_stock == starting_stock + 6
    assert StockMovement.objects.filter(
        spare_part=part, movement_type=StockMovement.MovementType.PO_RECEIPT, quantity_change=6
    ).exists()


def test_procurement_partial_receipt_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
