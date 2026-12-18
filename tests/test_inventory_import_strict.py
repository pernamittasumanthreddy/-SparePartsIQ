"""Tests for strict validation and duplicate handling in consumption CSV imports."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from inventory.services import import_consumption_file


@pytest.mark.django_db
def test_import_strict_rejects_missing_optional_fields(sample_catalog, manager_user):
    part = sample_catalog["part"]
    csv_bytes = (
        "part_id,consumption_date,quantity_consumed,machine_id,department,maintenance_type\n"
        f"{part.part_id},2026-10-01,3,,,\n"
    ).encode("utf-8")
    f = SimpleUploadedFile("strict.csv", csv_bytes, content_type="text/csv")

    res = import_consumption_file(f, user=manager_user, missing_value_strategy="strict")
    assert res["imported_count"] == 0
    assert res["error_count"] == 1


@pytest.mark.django_db
def test_import_default_imputes_and_skips_duplicates(sample_catalog, manager_user):
    part = sample_catalog["part"]
    csv_bytes = (
        "part_id,consumption_date,quantity_consumed,machine_id,department,maintenance_type\n"
        f"{part.part_id},2026-10-02,5,,,UNKNOWN_TYPE\n"
        f"{part.part_id},2026-10-02,5,GENERAL-ASSET,Maintenance,PREVENTIVE\n"
    ).encode("utf-8")
    f = SimpleUploadedFile("dup.csv", csv_bytes, content_type="text/csv")

    res = import_consumption_file(f, user=manager_user, skip_duplicates=True, missing_value_strategy="default")
    assert res["imported_count"] == 1
    assert res["duplicate_count"] == 1
    assert len(res["warnings"]) == 1


def test_inventory_import_strict_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
