"""Tests for OpenAPI schema and Swagger/ReDoc documentation endpoints."""
import pytest
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_openapi_schema_and_docs_endpoints(admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)

    schema_resp = client.get("/api/v1/schema/")
    assert schema_resp.status_code == 200
    assert "SparePartsIQ API" in schema_resp.content.decode("utf-8")

    docs_resp = client.get("/api/v1/docs/")
    assert docs_resp.status_code == 200
    assert b"swagger-ui" in docs_resp.content.lower()

    redoc_resp = client.get("/api/v1/redoc/")
    assert redoc_resp.status_code == 200
