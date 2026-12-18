"""Unit tests for PurchaseOrder overdue detection."""
import datetime
import pytest
from django.utils import timezone
from procurement.models import PurchaseOrder


@pytest.mark.django_db
def test_po_is_overdue_by_status(sample_catalog, manager_user):
    sup = sample_catalog["supplier"]
    past_date = timezone.localdate() - datetime.timedelta(days=3)
    future_date = timezone.localdate() + datetime.timedelta(days=3)

    po_late = PurchaseOrder.objects.create(
        supplier=sup,
        status=PurchaseOrder.Status.ORDERED,
        expected_delivery_date=past_date,
        created_by=manager_user,
    )
    assert po_late.is_overdue is True

    po_late.status = PurchaseOrder.Status.RECEIVED
    assert po_late.is_overdue is False

    po_late.status = PurchaseOrder.Status.CANCELLED
    assert po_late.is_overdue is False

    po_on_time = PurchaseOrder.objects.create(
        supplier=sup,
        status=PurchaseOrder.Status.ORDERED,
        expected_delivery_date=future_date,
        created_by=manager_user,
    )
    assert po_on_time.is_overdue is False


def test_procurement_po_overdue_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
