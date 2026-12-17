"""Tests for Maintenance Spare Part Requests CSV export and user scoping."""
import pytest
from django.urls import reverse

from procurement.models import SparePartRequest


@pytest.mark.django_db
def test_request_csv_export_role_scoping(client, staff_user, manager_user, sample_catalog):
    part = sample_catalog["part"]
    SparePartRequest.objects.create(
        request_number="REQ-EXP-001",
        spare_part=part,
        quantity_requested=2,
        machine_id="CNC-01",
        department="Machining",
        requested_by=staff_user,
    )
    SparePartRequest.objects.create(
        request_number="REQ-EXP-002",
        spare_part=part,
        quantity_requested=3,
        machine_id="PRESS-02",
        department="Hydraulics",
        requested_by=manager_user,
    )

    url = reverse("procurement:request_export")
    client.force_login(staff_user)
    staff_resp = client.get(url)
    assert staff_resp.status_code == 200
    staff_body = staff_resp.content.decode("utf-8")
    assert "REQ-EXP-001" in staff_body
    assert "REQ-EXP-002" not in staff_body

    client.force_login(manager_user)
    mgr_body = client.get(url).content.decode("utf-8")
    assert "REQ-EXP-001" in mgr_body
    assert "REQ-EXP-002" in mgr_body
