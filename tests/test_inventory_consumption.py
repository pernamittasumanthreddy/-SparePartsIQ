"""Tests for Spare Parts CRUD, safeguards, and CSV/Excel consumption imports."""
import io
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
import openpyxl

from inventory.models import ConsumptionRecord, SparePart
from inventory.services import import_consumption_file


@pytest.mark.django_db
def test_spare_part_crud_and_delete_safeguard(client, manager_user, sample_catalog):
    client.force_login(manager_user)
    part = sample_catalog["part"]

    # Search & filter
    resp = client.get(reverse("inventory:part_list"), {"q": "SKF", "status": "LOW_STOCK"})
    assert resp.status_code == 200
    assert part.part_id.encode() in resp.content

    # Safeguard blocks manager from deleting part with current_stock > 0
    resp_del = client.post(reverse("inventory:part_delete", args=[part.pk]))
    assert resp_del.status_code == 302
    assert SparePart.objects.filter(pk=part.pk).exists()


@pytest.mark.django_db
def test_csv_import_validation_and_duplicate_detection(staff_user, sample_catalog):
    csv_content = (
        "part_id,consumption_date,quantity_consumed,machine_id,department,maintenance_type\n"
        "PRT-TEST-01,2026-10-01,5,CNC-01,Machining,PREVENTIVE\n"
        "PRT-TEST-01,2026-10-01,5,CNC-01,Machining,PREVENTIVE\n"  # duplicate
        "PRT-TEST-01,2026-10-05,3,,,\n"  # missing optional fields -> filled by default strategy
        "UNKNOWN-99,2026-10-06,2,CNC-01,Machining,CORRECTIVE\n"  # invalid part
    ).encode("utf-8")

    uploaded = SimpleUploadedFile("test.csv", csv_content, content_type="text/csv")
    report = import_consumption_file(uploaded, user=staff_user, skip_duplicates=True, missing_value_strategy="default")

    assert report["total_rows"] == 4
    assert report["imported_count"] == 2
    assert report["duplicate_count"] == 1
    assert report["error_count"] == 1


@pytest.mark.django_db
def test_excel_import_and_template_download(client, manager_user, sample_catalog):
    client.force_login(manager_user)
    tpl_resp = client.get(reverse("inventory:consumption_template"))
    assert tpl_resp.status_code == 200
    assert "text/csv" in tpl_resp["Content-Type"]

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["part_id", "consumption_date", "quantity_consumed", "machine_id", "department", "maintenance_type"])
    ws.append(["PRT-TEST-01", "2026-11-02", 7, "CNC-02", "Machining", "BREAKDOWN"])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    excel_file = SimpleUploadedFile(
        "history.xlsx",
        buf.read(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    report = import_consumption_file(excel_file, user=manager_user)
    assert report["imported_count"] == 1
    assert ConsumptionRecord.objects.filter(machine_id="CNC-02").exists()
