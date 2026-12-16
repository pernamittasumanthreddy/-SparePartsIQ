"""CSV and Excel import/export services with validation, duplicate detection, and missing-value handling."""
from __future__ import annotations

import csv
import io
from typing import Any

import openpyxl
import pandas as pd
from django.db import transaction
from django.http import HttpResponse

from .models import ConsumptionRecord, SparePart

VALID_MAINTENANCE_TYPES = {c[0] for c in ConsumptionRecord.MaintenanceType.choices}


def generate_sample_consumption_csv() -> HttpResponse:
    """Return a downloadable CSV template with realistic sample rows."""
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="sparepartsiq_consumption_template.csv"'
    writer = csv.writer(response)
    writer.writerow([
        "part_id",
        "consumption_date",
        "quantity_consumed",
        "machine_id",
        "department",
        "maintenance_type",
        "notes",
    ])
    sample_part = SparePart.objects.order_by("part_id").first()
    pid = sample_part.part_id if sample_part else "PRT-1001"
    writer.writerow([pid, "2026-10-15", 4, "CNC-MILL-01", "Machining", "PREVENTIVE", "Scheduled quarterly bearing replacement"])
    writer.writerow([pid, "2026-11-08", 2, "CNC-MILL-02", "Machining", "CORRECTIVE", "Vibration threshold alert"])
    return response


def import_consumption_file(
    uploaded_file,
    user=None,
    skip_duplicates: bool = True,
    missing_value_strategy: str = "default",
) -> dict[str, Any]:
    """Parse and validate CSV or Excel (.xlsx) consumption datasets."""
    filename = uploaded_file.name.lower()
    if filename.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    elif filename.endswith((".xlsx", ".xls")):
        df = pd.read_excel(uploaded_file, engine="openpyxl")
    else:
        raise ValueError("Unsupported file format. Please upload a .csv or .xlsx file.")

    # Normalize column headers
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    required_cols = {"consumption_date", "quantity_consumed"}
    if not required_cols.issubset(set(df.columns)):
        raise ValueError(
            "Dataset must include 'consumption_date' and 'quantity_consumed' columns, plus 'part_id' or 'part_number'."
        )
    if "part_id" not in df.columns and "part_number" not in df.columns:
        raise ValueError("Dataset must include either 'part_id' or 'part_number' column.")

    parts_by_id = {p.part_id.upper(): p for p in SparePart.objects.all()}
    parts_by_num = {p.part_number.upper(): p for p in SparePart.objects.all()}

    existing_keys = set(
        ConsumptionRecord.objects.values_list(
            "spare_part_id", "consumption_date", "quantity_consumed", "machine_id", "maintenance_type"
        )
    )

    imported_count = 0
    duplicate_count = 0
    errors: list[str] = []
    warnings: list[str] = []
    records_to_create: list[ConsumptionRecord] = []
    seen_in_file: set[tuple] = set()

    for idx, row in df.iterrows():
        row_num = idx + 2  # 1-indexed + header row

        # Lookup spare part
        raw_pid = str(row.get("part_id", "")).strip() if pd.notna(row.get("part_id")) else ""
        raw_pnum = str(row.get("part_number", "")).strip() if pd.notna(row.get("part_number")) else ""
        part = parts_by_id.get(raw_pid.upper()) or parts_by_num.get(raw_pnum.upper())
        if not part:
            errors.append(f"Row {row_num}: Spare part '{raw_pid or raw_pnum}' not found in catalog.")
            continue

        # Parse consumption_date
        raw_date = row.get("consumption_date")
        if pd.isna(raw_date):
            errors.append(f"Row {row_num}: Missing consumption_date.")
            continue
        try:
            parsed_date = pd.to_datetime(raw_date).date()
        except Exception:
            errors.append(f"Row {row_num}: Invalid date '{raw_date}'.")
            continue

        # Parse quantity_consumed
        raw_qty = row.get("quantity_consumed")
        if pd.isna(raw_qty):
            if missing_value_strategy == "strict":
                errors.append(f"Row {row_num}: Missing quantity_consumed.")
                continue
            errors.append(f"Row {row_num}: Missing quantity_consumed (cannot impute critical quantity).")
            continue
        try:
            qty = int(float(raw_qty))
            if qty <= 0:
                raise ValueError
        except Exception:
            errors.append(f"Row {row_num}: Invalid quantity '{raw_qty}' (must be positive integer).")
            continue

        # Optional fields with missing-value handling
        raw_machine = row.get("machine_id")
        raw_dept = row.get("department")
        raw_mtype = row.get("maintenance_type")
        raw_notes = row.get("notes")

        if missing_value_strategy == "strict" and (
            pd.isna(raw_machine) or pd.isna(raw_dept) or pd.isna(raw_mtype)
        ):
            errors.append(f"Row {row_num}: Missing machine_id, department, or maintenance_type (strict mode).")
            continue

        machine_id = str(raw_machine).strip() if pd.notna(raw_machine) and str(raw_machine).strip() else "GENERAL-ASSET"
        department = str(raw_dept).strip() if pd.notna(raw_dept) and str(raw_dept).strip() else "Maintenance"
        mtype = str(raw_mtype).strip().upper() if pd.notna(raw_mtype) and str(raw_mtype).strip() else "PREVENTIVE"
        if mtype not in VALID_MAINTENANCE_TYPES:
            warnings.append(f"Row {row_num}: Unknown maintenance_type '{mtype}', defaulted to PREVENTIVE.")
            mtype = ConsumptionRecord.MaintenanceType.PREVENTIVE
        notes = str(raw_notes).strip()[:255] if pd.notna(raw_notes) else ""

        dedup_key = (part.id, parsed_date, qty, machine_id, mtype)
        if skip_duplicates and (dedup_key in existing_keys or dedup_key in seen_in_file):
            duplicate_count += 1
            continue

        seen_in_file.add(dedup_key)
        records_to_create.append(
            ConsumptionRecord(
                spare_part=part,
                consumption_date=parsed_date,
                quantity_consumed=qty,
                machine_id=machine_id,
                department=department,
                maintenance_type=mtype,
                recorded_by=user,
                notes=notes,
            )
        )

    if records_to_create:
        with transaction.atomic():
            for rec in records_to_create:
                rec.save()
                imported_count += 1

    return {
        "total_rows": len(df),
        "imported_count": imported_count,
        "duplicate_count": duplicate_count,
        "error_count": len(errors),
        "errors": errors[:25],
        "warnings": warnings[:15],
    }


def export_parts_csv(queryset) -> HttpResponse:
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="sparepartsiq_catalog.csv"'
    writer = csv.writer(response)
    writer.writerow([
        "Part ID", "Part Name", "Part Number", "Category", "Manufacturer",
        "Compatible Machine", "Current Stock", "Min Stock", "Max Stock",
        "Unit Price", "Stock Value", "Status", "Storage Location",
        "Warehouse", "Supplier", "Lead Time (Days)", "Criticality",
    ])
    for p in queryset:
        writer.writerow([
            p.part_id, p.part_name, p.part_number, p.category.name,
            p.manufacturer, p.compatible_machine, p.current_stock,
            p.minimum_stock, p.maximum_stock, p.unit_price, p.stock_value,
            p.stock_status_label, p.storage_location,
            p.warehouse.name if p.warehouse else "",
            p.supplier.name if p.supplier else "",
            p.average_lead_time, p.get_criticality_level_display(),
        ])
    return response


def export_optimization_excel(forecasts) -> HttpResponse:
    """Export inventory optimization & reorder recommendations to a formatted Excel workbook."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Reorder & ML Optimization"
    headers = [
        "Part ID", "Part Name", "Part Number", "Current Stock",
        "Algorithm", "Predicted Demand", "Accuracy %", "Safety Stock",
        "Reorder Point", "EOQ", "Recommended Order Qty",
        "Days of Supply", "Shortage Risk", "Movement Class", "ABC Class",
        "Estimated Order Cost",
    ]
    ws.append(headers)
    for pf in forecasts:
        est_cost = round(float(pf.recommended_order_qty) * float(pf.spare_part.unit_price), 2)
        ws.append([
            pf.spare_part.part_id,
            pf.spare_part.part_name,
            pf.spare_part.part_number,
            pf.spare_part.current_stock,
            pf.get_algorithm_display(),
            round(pf.predicted_demand, 2),
            round(pf.forecast_accuracy_pct, 2),
            round(pf.safety_stock, 1),
            round(pf.reorder_point, 1),
            round(pf.eoq, 1),
            pf.recommended_order_qty,
            round(pf.days_of_supply, 1),
            pf.shortage_risk,
            pf.movement_class,
            pf.abc_class,
            est_cost,
        ])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    response = HttpResponse(
        buf.read(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="sparepartsiq_optimization_report.xlsx"'
    return response
