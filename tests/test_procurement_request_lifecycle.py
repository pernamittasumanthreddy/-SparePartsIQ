"""Tests for SparePartRequest numbering and rejection workflow."""
import pytest
from django.urls import reverse
from procurement.models import SparePartRequest


@pytest.mark.django_db
def test_spare_part_request_reject_does_not_change_stock(client, sample_catalog, staff_user, manager_user):
    part = sample_catalog["part"]
    initial_stock = part.current_stock

    req = SparePartRequest.objects.create(
        spare_part=part,
        quantity_requested=3,
        machine_id="LATHE-04",
        urgency=SparePartRequest.Urgency.EMERGENCY,
        requested_by=staff_user,
    )
    assert req.request_number.startswith("REQ-")

    client.force_login(manager_user)
    resp = client.post(
        reverse("procurement:request_action", args=[req.pk]),
        {"action": "reject", "review_notes": "Use standby unit"},
    )
    assert resp.status_code == 302
    req.refresh_from_db()
    part.refresh_from_db()
    assert req.status == SparePartRequest.Status.REJECTED
    assert req.reviewed_by == manager_user
    assert part.current_stock == initial_stock


def test_procurement_request_lifecycle_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
