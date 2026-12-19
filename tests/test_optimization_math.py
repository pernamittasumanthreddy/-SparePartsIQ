"""Unit tests verifying Safety Stock, ROP, EOQ, and ABC Pareto calculations."""
from decimal import Decimal
import pandas as pd
import pytest

from accounts.models import SystemSettings
from forecasting.engine import compute_optimization_metrics, run_batch_forecast
from forecasting.models import ForecastRun, PartForecast
from inventory.models import SparePart


@pytest.mark.django_db
def test_safety_stock_scales_with_service_level_and_pending_po(sample_catalog):
    part = sample_catalog["part"]
    sys_settings = SystemSettings.get_solo()
    series = pd.Series([12.0, 15.0, 10.0, 18.0, 14.0, 16.0])

    sys_settings.default_service_level_z = 1.28  # 90%
    opt_90 = compute_optimization_metrics(part, series, 0.5, sys_settings, pending_po_qty=0)

    sys_settings.default_service_level_z = 2.33  # 99%
    opt_99 = compute_optimization_metrics(part, series, 0.5, sys_settings, pending_po_qty=0)

    assert opt_99["safety_stock"] > opt_90["safety_stock"]
    assert opt_99["reorder_point"] > opt_90["reorder_point"]
    assert opt_99["eoq"] > 0

    # When pending PO already covers above ROP, recommended_order_qty should drop to 0
    opt_covered = compute_optimization_metrics(part, series, 0.5, sys_settings, pending_po_qty=50)
    assert opt_covered["recommended_order_qty"] == 0


@pytest.mark.django_db
def test_abc_pareto_classification_across_multiple_parts(admin_user, sample_catalog):
    high_val_part = SparePart.objects.create(
        part_id="PRT-HIGHVAL-01",
        part_name="CNC Spindle Assembly",
        part_number="SPN-9000",
        category=sample_catalog["category"],
        current_stock=5,
        minimum_stock=2,
        maximum_stock=10,
        unit_price=Decimal("2500.00"),
        warehouse=sample_catalog["warehouse"],
        supplier=sample_catalog["supplier"],
        average_lead_time=10,
    )
    # Give high_val_part consumption equal to sample_part so annual value dominates
    from django.utils import timezone
    import datetime
    from inventory.models import ConsumptionRecord
    today = timezone.localdate().replace(day=15)
    for m_back in range(6, 0, -1):
        ConsumptionRecord.objects.create(
            spare_part=high_val_part,
            consumption_date=today - datetime.timedelta(days=30 * m_back),
            quantity_consumed=4,
            machine_id="CNC-01",
            department="Machining",
        )

    run = run_batch_forecast(algorithm=ForecastRun.Algorithm.MOVING_AVG, horizon_days=30, user=admin_user)
    pf_high = PartForecast.objects.get(forecast_run=run, spare_part=high_val_part)
    pf_low = PartForecast.objects.get(forecast_run=run, spare_part=sample_catalog["part"])
    assert pf_high.abc_class == "A"
    assert pf_low.abc_class in ("B", "C")
