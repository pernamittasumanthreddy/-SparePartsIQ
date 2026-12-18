"""Tests for maintenance request SLA deadline helper."""
import datetime
import pytest
from procurement.models import SparePartRequest
from procurement.urgency import get_request_sla_deadline


@pytest.mark.django_db
def test_get_request_sla_deadline(sample_catalog, staff_user):
    req = SparePartRequest.objects.create(
        spare_part=sample_catalog["part"],
        quantity_requested=1,
        machine_id="CNC-01",
        urgency=SparePartRequest.Urgency.EMERGENCY,
        requested_by=staff_user,
    )
    deadline = get_request_sla_deadline(req)
    assert deadline - req.created_at == datetime.timedelta(hours=2)
