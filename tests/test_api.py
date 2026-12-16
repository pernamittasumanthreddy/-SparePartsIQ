"""Tests for Django REST Framework API endpoints and permissions."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_api_parts_and_ml_endpoints(staff_user, manager_user, sample_catalog):
    api_client = APIClient()
    part = sample_catalog["part"]

    # Unauthenticated blocked
    assert api_client.get("/api/v1/parts/").status_code in (401, 403)

    # Staff can read parts & compare algorithms, cannot run batch forecast
    api_client.force_authenticate(user=staff_user)
    parts_resp = api_client.get("/api/v1/parts/")
    assert parts_resp.status_code == 200
    assert parts_resp.data["count"] == 1

    cmp_resp = api_client.get(f"/api/v1/forecasts/compare/{part.pk}/")
    assert cmp_resp.status_code == 200
    assert len(cmp_resp.data["results"]) == 5

    run_forbidden = api_client.post("/api/v1/forecasts/run/", {"algorithm": "XGBOOST", "horizon_days": 30})
    assert run_forbidden.status_code == 403

    # Manager can trigger ML forecast run & check dashboard summary
    api_client.force_authenticate(user=manager_user)
    run_resp = api_client.post("/api/v1/forecasts/run/", {"algorithm": "XGBOOST", "horizon_days": 30}, format="json")
    assert run_resp.status_code == 201
    assert run_resp.data["parts_processed"] == 1

    summary_resp = api_client.get("/api/v1/dashboard-summary/")
    assert summary_resp.status_code == 200
    assert summary_resp.data["total_parts"] == 1
