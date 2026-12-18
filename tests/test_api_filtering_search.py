"""Integration tests for DRF search and django-filter query parameters."""
import pytest
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_api_parts_and_consumption_search_filters(staff_user, sample_catalog):
    client = APIClient()
    client.force_authenticate(user=staff_user)

    resp_match = client.get("/api/v1/parts/?search=6205")
    assert resp_match.status_code == 200
    assert resp_match.data["count"] == 1

    resp_miss = client.get("/api/v1/parts/?criticality_level=LOW")
    assert resp_miss.status_code == 200
    assert resp_miss.data["count"] == 0

    resp_cons = client.get("/api/v1/consumption/?maintenance_type=PREVENTIVE")
    assert resp_cons.status_code == 200
    assert resp_cons.data["count"] == 14
