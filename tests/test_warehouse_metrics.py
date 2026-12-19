"""Tests for warehouse capacity utilization summary."""
import pytest
from django.urls import reverse

from inventory.warehouse_metrics import compute_warehouse_summary


@pytest.mark.django_db
def test_warehouse_utilization_summary_and_json_endpoint(client, staff_user, sample_catalog):
    rows = compute_warehouse_summary()
    assert len(rows) == 1
    assert rows[0]["code"] == "WH-T1"
    assert rows[0]["stored_units"] == 12
    assert rows[0]["stock_value"] == 300.0

    client.force_login(staff_user)
    resp = client.get(reverse("inventory:warehouse_summary_json"))
    assert resp.status_code == 200
    assert resp.json()["warehouses"][0]["sku_count"] == 1
