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


def test_procurement_urgency_sla_module_doc():
    """Verify helper module defines a module docstring."""
    import procurement.urgency as mod
    assert mod.__doc__ is not None and len(mod.__doc__.strip()) > 10
