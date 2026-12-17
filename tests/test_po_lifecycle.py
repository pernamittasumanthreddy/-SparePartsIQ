"""Unit tests for Purchase Order status transitions, overdue checks, and supplier SLA metrics."""
import datetime
import pytest
from django.urls import reverse
from django.utils import timezone

from procurement.models import PurchaseOrder, PurchaseOrderItem


@pytest.mark.django_db
def test_po_lifecycle_overdue_and_supplier_sla(client, admin_user, manager_user, sample_catalog):
    part = sample_catalog["part"]
    supplier = sample_catalog["supplier"]
    today = timezone.localdate()

    # Create overdue PO
    po = PurchaseOrder.objects.create(
        po_number="PO-LIFE-01",
        supplier=supplier,
        warehouse=sample_catalog["warehouse"],
        status=PurchaseOrder.Status.PENDING,
        order_date=today - datetime.timedelta(days=15),
        expected_delivery_date=today - datetime.timedelta(days=5),
        created_by=manager_user,
    )
    PurchaseOrderItem.objects.create(
        purchase_order=po, spare_part=part, quantity_ordered=15, unit_cost=part.unit_price
    )
    assert po.is_overdue is True

    client.force_login(admin_user)
    detail_url = reverse("procurement:po_detail", args=[po.pk])
    client.post(detail_url, {"action": "approve"})
    po.refresh_from_db()
    assert po.status == PurchaseOrder.Status.APPROVED
    assert po.approved_by == admin_user

    client.post(detail_url, {"action": "order"})
    po.refresh_from_db()
    assert po.status == PurchaseOrder.Status.ORDERED

    client.post(detail_url, {"action": "receive"})
    po.refresh_from_db()
    assert po.status == PurchaseOrder.Status.RECEIVED
    assert po.is_overdue is False

    # Received late -> 0% on-time across 1 received PO
    stats = supplier.delivery_stats
    assert stats["total_received"] == 1
    assert stats["on_time_count"] == 0
    assert stats["on_time_rate"] == 0.0
