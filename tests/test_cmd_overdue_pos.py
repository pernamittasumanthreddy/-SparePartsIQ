"""Tests for check_overdue_pos management command."""
import datetime
import io
import json
import pytest
from django.core.management import call_command
from django.utils import timezone
from procurement.models import PurchaseOrder


@pytest.mark.django_db
def test_check_overdue_pos_command(sample_catalog, manager_user):
    PurchaseOrder.objects.create(
        supplier=sample_catalog["supplier"],
        status=PurchaseOrder.Status.ORDERED,
        expected_delivery_date=timezone.localdate() - datetime.timedelta(days=2),
        created_by=manager_user,
    )
    out = io.StringIO()
    call_command("check_overdue_pos", "--json", stdout=out)
    data = json.loads(out.getvalue())
    assert data["overdue_count"] == 1
