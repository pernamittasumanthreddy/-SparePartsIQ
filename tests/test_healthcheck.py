"""Tests for the /healthz/ service and database readiness endpoint."""
import pytest


@pytest.mark.django_db
def test_healthz_returns_ok_json(client):
    resp = client.get("/healthz/")
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["service"] == "SparePartsIQ"
    assert payload["status"] == "ok"
    assert payload["database"] == "ok"
