"""Tests for /dashboard/metrics.json KPI endpoint."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_dashboard_metrics_json_endpoint(client, staff_user, sample_catalog):
    url = reverse("core:dashboard_metrics_json")
    assert client.get(url).status_code == 302  # Auth required

    client.force_login(staff_user)
    resp = client.get(url)
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["total_parts"] == 1
    assert payload["available_stock_units"] == 12
    assert payload["low_stock_items"] == 1
    assert "forecast_accuracy_pct" in payload
