"""Tests for role-based queryset scoping on /api/v1/requests/."""
import pytest
from rest_framework.test import APIClient
from accounts.models import User
from procurement.models import SparePartRequest


@pytest.mark.django_db
def test_api_request_scoping_by_role(staff_user, manager_user, sample_catalog):
    other_staff = User.objects.create_user(
        username="other_tech", password="Password@123", role=User.Role.STAFF
    )
    part = sample_catalog["part"]
    SparePartRequest.objects.create(
        spare_part=part, quantity_requested=1, machine_id="M1", requested_by=staff_user
    )
    SparePartRequest.objects.create(
        spare_part=part, quantity_requested=2, machine_id="M2", requested_by=other_staff
    )

    client = APIClient()
    client.force_authenticate(user=staff_user)
    staff_resp = client.get("/api/v1/requests/")
    assert staff_resp.status_code == 200
    assert staff_resp.data["count"] == 1

    client.force_authenticate(user=manager_user)
    mgr_resp = client.get("/api/v1/requests/")
    assert mgr_resp.status_code == 200
    assert mgr_resp.data["count"] == 2


def test_api_request_scoping_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
