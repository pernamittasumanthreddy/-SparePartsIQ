"""Unit tests for CSV/Excel consumption import edge cases."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from inventory.services import import_consumption_file


@pytest.mark.django_db
def test_import_part_number_lookup_and_strict_missing_values(staff_user, sample_catalog):
    csv_bytes = (
        "part_number,consumption_date,quantity_consumed,machine_id,department,maintenance_type\n"
        "6205-2RS-TEST,2026-09-12,4,CNC-09,Machining,UNKNOWN_TYPE\n"
        "6205-2RS-TEST,2026-09-14,2,,,\n"
    ).encode("utf-8")

    uploaded = SimpleUploadedFile("partnum.csv", csv_bytes, content_type="text/csv")
    report = import_consumption_file(
        uploaded, user=staff_user, skip_duplicates=True, missing_value_strategy="strict"
    )
    assert report["imported_count"] == 1
    assert report["error_count"] == 1
    assert len(report["warnings"]) == 1


@pytest.mark.django_db
def test_import_rejects_unsupported_extension(staff_user):
    bad_file = SimpleUploadedFile("notes.txt", b"hello", content_type="text/plain")
    with pytest.raises(ValueError, match="Unsupported file format"):
        import_consumption_file(bad_file, user=staff_user)
