"""Tests for CSV catalog export and sample consumption template services."""
import pytest
from inventory.models import SparePart
from inventory.services import export_parts_csv, generate_sample_consumption_csv


@pytest.mark.django_db
def test_export_parts_csv_response(sample_catalog):
    qs = SparePart.objects.select_related("category", "warehouse", "supplier").all()
    resp = export_parts_csv(qs)
    assert resp.status_code == 200
    assert resp["Content-Type"] == "text/csv"
    assert "sparepartsiq_catalog.csv" in resp["Content-Disposition"]
    body = resp.content.decode("utf-8")
    assert "Part ID,Part Name,Part Number" in body
    assert sample_catalog["part"].part_id in body


@pytest.mark.django_db
def test_generate_sample_consumption_csv(sample_catalog):
    resp = generate_sample_consumption_csv()
    assert resp.status_code == 200
    body = resp.content.decode("utf-8")
    assert "part_id,consumption_date,quantity_consumed" in body
    assert sample_catalog["part"].part_id in body


def test_inventory_export_csv_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
