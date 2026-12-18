"""Unit tests for DRF serializers and validation rules."""
import pytest
from api.serializers import (
    ConsumptionRecordSerializer,
    SparePartRequestSerializer,
    SparePartSerializer,
)


@pytest.mark.django_db
def test_spare_part_serializer_computed_fields(sample_catalog):
    part = sample_catalog["part"]
    data = SparePartSerializer(part).data
    assert data["stock_status"] == "LOW_STOCK"
    assert float(data["stock_value"]) == 300.0
    assert data["category_name"] == "Bearings"


@pytest.mark.django_db
def test_consumption_and_request_serializer_validation(sample_catalog):
    part = sample_catalog["part"]
    bad_cons = ConsumptionRecordSerializer(
        data={
            "spare_part": part.pk,
            "consumption_date": "2026-10-10",
            "quantity_consumed": 0,
            "machine_id": "M1",
            "department": "Maint",
        }
    )
    assert not bad_cons.is_valid()
    assert "quantity_consumed" in bad_cons.errors

    bad_req = SparePartRequestSerializer(
        data={
            "spare_part": part.pk,
            "quantity_requested": -1,
            "machine_id": "M1",
        }
    )
    assert not bad_req.is_valid()
    assert "quantity_requested" in bad_req.errors


def test_api_serializers_validation_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
