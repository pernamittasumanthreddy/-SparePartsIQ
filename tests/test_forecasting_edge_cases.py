"""Edge-case tests for zero-demand, intermittent parts, stock statuses, and Excel export."""
import datetime
import io
import math
from decimal import Decimal

import openpyxl
import pytest
from django.urls import reverse
from django.utils import timezone

from forecasting.engine import build_monthly_series, evaluate_all_algorithms, run_batch_forecast
from forecasting.models import ForecastRun, PartForecast
from inventory.models import ConsumptionRecord, SparePart


@pytest.mark.django_db
def test_zero_consumption_part_forecasting_is_safe(admin_user, sample_catalog):
    zero_part = SparePart.objects.create(
        part_id="PRT-ZERO-01",
        part_name="Brand New Gasket Kit",
        part_number="GSK-0001",
        category=sample_catalog["category"],
        current_stock=10,
        minimum_stock=2,
        maximum_stock=20,
        unit_price=Decimal("15.00"),
        warehouse=sample_catalog["warehouse"],
        supplier=sample_catalog["supplier"],
        average_lead_time=5,
    )

    comparison = evaluate_all_algorithms(zero_part, horizon_days=30)
    assert len(comparison) == 5
    for row in comparison:
        assert not math.isnan(row["predicted_demand"])
        assert not math.isnan(row["rmse"])
        assert row["predicted_demand"] == 0.0

    run = run_batch_forecast(
        algorithm=ForecastRun.Algorithm.BEST_AUTO,
        horizon_days=30,
        user=admin_user,
        part_ids=[zero_part.id],
    )
    pf = PartForecast.objects.get(forecast_run=run, spare_part=zero_part)
    assert pf.movement_class == "NON_MOVING"
    assert pf.recommended_order_qty == 0


@pytest.mark.django_db
def test_intermittent_demand_preserves_zero_months(staff_user, sample_catalog):
    sparse_part = SparePart.objects.create(
        part_id="PRT-SPARSE-01",
        part_name="Backup Spindle Encoder",
        part_number="ENC-SP-99",
        category=sample_catalog["category"],
        current_stock=2,
        minimum_stock=2,
        maximum_stock=10,
        unit_price=Decimal("220.00"),
        warehouse=sample_catalog["warehouse"],
        supplier=sample_catalog["supplier"],
        average_lead_time=10,
    )
    today = timezone.localdate().replace(day=10)
    ConsumptionRecord.objects.create(
        spare_part=sparse_part,
        consumption_date=today - datetime.timedelta(days=210),
        quantity_consumed=3,
        machine_id="VMC-01",
        department="Machining",
        recorded_by=staff_user,
    )
    ConsumptionRecord.objects.create(
        spare_part=sparse_part,
        consumption_date=today - datetime.timedelta(days=30),
        quantity_consumed=2,
        machine_id="VMC-01",
        department="Machining",
        recorded_by=staff_user,
    )

    series = build_monthly_series(sparse_part)
    assert len(series) >= 6
    assert (series == 0.0).sum() >= 3

    results = evaluate_all_algorithms(sparse_part, horizon_days=30)
    assert len(results) == 5


@pytest.mark.django_db
def test_stock_status_and_excel_optimization_export(client, manager_user, sample_catalog):
    part = sample_catalog["part"]
    assert part.stock_status == "LOW_STOCK"  # 12 <= 15

    part.current_stock = 0
    assert part.stock_status == "OUT_OF_STOCK"

    part.current_stock = 40
    assert part.stock_status == "OPTIMAL"

    part.current_stock = 120
    assert part.stock_status == "OVERSTOCK"

    part.current_stock = 12
    part.save()

    run_batch_forecast(algorithm=ForecastRun.Algorithm.MOVING_AVG, horizon_days=30, user=manager_user)

    client.force_login(manager_user)
    resp = client.get(reverse("forecasting:optimization_list"), {"export": "xlsx"})
    assert resp.status_code == 200
    assert "spreadsheetml" in resp["Content-Type"]

    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    ws = wb.active
    headers = [cell.value for cell in ws[1]]
    assert "Part ID" in headers
    assert "Recommended Order Qty" in headers
    assert ws.max_row >= 2
