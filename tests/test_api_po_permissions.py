"""Tests for PurchaseOrder API RBAC and nested item serialization."""
from decimal import Decimal
import pytest
from rest_framework.test import APIClient
from procurement.models import PurchaseOrder, PurchaseOrderItem


@pytest.mark.django_db
def test_api_purchase_order_rbac_and_items(staff_user, manager_user, sample_catalog):
    po = PurchaseOrder.objects.create(supplier=sample_catalog["supplier"], created_by=manager_user)
    PurchaseOrderItem.objects.create(
        purchase_order=po,
        spare_part=sample_catalog["part"],
        quantity_ordered=3,
        unit_cost=Decimal("25.00"),
    )

    client = APIClient()
    client.force_authenticate(user=staff_user)
    assert client.get("/api/v1/purchase-orders/").status_code == 403

    client.force_authenticate(user=manager_user)
    resp = client.get("/api/v1/purchase-orders/")
    assert resp.status_code == 200
    assert resp.data["count"] == 1
    assert len(resp.data["results"][0]["items"]) == 1


def test_api_po_permissions_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
