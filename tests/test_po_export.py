"""Tests for Purchase Orders CSV export and RBAC."""
import pytest
from django.urls import reverse

from procurement.models import PurchaseOrder, PurchaseOrderItem


@pytest.mark.django_db
def test_po_csv_export_rbac_and_contents(client, staff_user, manager_user, sample_catalog):
    part = sample_catalog["part"]
    po = PurchaseOrder.objects.create(
        po_number="PO-EXPORT-01",
        supplier=sample_catalog["supplier"],
        warehouse=sample_catalog["warehouse"],
        status=PurchaseOrder.Status.ORDERED,
        created_by=manager_user,
    )
    PurchaseOrderItem.objects.create(
        purchase_order=po,
        spare_part=part,
        quantity_ordered=10,
        unit_cost=part.unit_price,
    )

    url = reverse("procurement:po_export")
    client.force_login(staff_user)
    assert client.get(url).status_code == 302

    client.force_login(manager_user)
    resp = client.get(url)
    assert resp.status_code == 200
    assert "text/csv" in resp["Content-Type"]
    body = resp.content.decode("utf-8")
    assert "PO-EXPORT-01" in body
    assert "250.00" in body
