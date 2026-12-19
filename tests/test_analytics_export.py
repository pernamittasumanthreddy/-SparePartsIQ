"""Tests for Supplier SLA Scorecard CSV export and RBAC."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_supplier_scorecard_csv_export_rbac(client, staff_user, manager_user, sample_catalog):
    url = reverse("core:supplier_scorecard_export")

    client.force_login(staff_user)
    assert client.get(url).status_code == 302  # Staff redirected

    client.force_login(manager_user)
    resp = client.get(url)
    assert resp.status_code == 200
    assert "text/csv" in resp["Content-Type"]
    body = resp.content.decode("utf-8")
    assert "Supplier Code,Supplier Name,Quoted Lead Time (Days)" in body
    assert "SUP-T1" in body
