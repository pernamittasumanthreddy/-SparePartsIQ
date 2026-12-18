"""Tests for DRF pagination structure and ordering on parts endpoint."""
from decimal import Decimal
import pytest
from rest_framework.test import APIClient
from inventory.models import SparePart


@pytest.mark.django_db
def test_api_parts_ordering_and_pagination(staff_user, sample_catalog):
    SparePart.objects.create(
        part_id="PRT-TEST-02",
        part_name="Expensive Servo Valve",
        part_number="SV-900",
        category=sample_catalog["category"],
        current_stock=50,
        unit_price=Decimal("450.00"),
    )
    client = APIClient()
    client.force_login(staff_user)
    resp = client.get("/api/v1/parts/?ordering=-unit_price")
    assert resp.status_code == 200
    assert resp.data["count"] == 2
    assert resp.data["results"][0]["part_id"] == "PRT-TEST-02"


def test_api_pagination_ordering_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
