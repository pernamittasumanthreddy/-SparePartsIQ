"""Tests for Purchase Order receipt & Maintenance Request stock workflows."""
import pytest
from django.urls import reverse

from inventory.models import ConsumptionRecord, StockMovement
from procurement.models import PurchaseOrder, PurchaseOrderItem, SparePartRequest


@pytest.mark.django_db
def test_purchase_order_receive_replenishes_stock(client, manager_user, sample_catalog):
    client.force_login(manager_user)
    part = sample_catalog["part"]
    initial_stock = part.current_stock

    po = PurchaseOrder.objects.create(
        supplier=sample_catalog["supplier"],
        warehouse=sample_catalog["warehouse"],
        status=PurchaseOrder.Status.ORDERED,
        created_by=manager_user,
    )
    PurchaseOrderItem.objects.create(
        purchase_order=po,
        spare_part=part,
        quantity_ordered=20,
        unit_cost=part.unit_price,
    )

    resp = client.post(reverse("procurement:po_detail", args=[po.pk]), {"action": "receive"})
    assert resp.status_code == 302

    part.refresh_from_db()
    po.refresh_from_db()
    assert po.status == PurchaseOrder.Status.RECEIVED
    assert part.current_stock == initial_stock + 20
    assert StockMovement.objects.filter(spare_part=part, reference=po.po_number).exists()


@pytest.mark.django_db
def test_maintenance_request_issue_deducts_stock_and_logs_consumption(
    client, staff_user, manager_user, sample_catalog
):
    part = sample_catalog["part"]
    initial_stock = part.current_stock

    req = SparePartRequest.objects.create(
        spare_part=part,
        quantity_requested=4,
        machine_id="CNC-01",
        department="Machining",
        urgency=SparePartRequest.Urgency.URGENT,
        requested_by=staff_user,
    )

    client.force_login(manager_user)
    resp = client.post(reverse("procurement:request_action", args=[req.pk]), {"action": "issue"})
    assert resp.status_code == 302

    part.refresh_from_db()
    req.refresh_from_db()
    assert req.status == SparePartRequest.Status.ISSUED
    assert part.current_stock == initial_stock - 4
    assert ConsumptionRecord.objects.filter(notes__icontains=req.request_number).exists()
