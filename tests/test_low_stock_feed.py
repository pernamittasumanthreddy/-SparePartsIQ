"""Tests for the low-stock and out-of-stock JSON alert feed."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_low_stock_json_feed_returns_alert_items(client, staff_user, sample_catalog):
    client.force_login(staff_user)
    resp = client.get(reverse("inventory:low_stock_json"))
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == 1
    assert data["alerts"][0]["part_id"] == "PRT-TEST-01"
    assert data["alerts"][0]["status"] == "LOW_STOCK"
