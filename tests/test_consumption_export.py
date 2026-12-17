"""Tests for filtered Historical Consumption CSV export."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_consumption_csv_export_supports_filters(client, staff_user, sample_catalog):
    client.force_login(staff_user)

    resp = client.get(reverse("inventory:consumption_export"))
    assert resp.status_code == 200
    assert "text/csv" in resp["Content-Type"]
    body = resp.content.decode("utf-8")
    assert "Record ID,Part ID,Part Name,Consumption Date,Quantity Consumed" in body
    assert "PRT-TEST-01" in body

    filtered = client.get(
        reverse("inventory:consumption_export"),
        {"q": "NONEXISTENT-MACHINE"},
    )
    assert filtered.status_code == 200
    lines = [line for line in filtered.content.decode("utf-8").splitlines() if line.strip()]
    assert len(lines) == 1  # Header row only
