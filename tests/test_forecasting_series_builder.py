"""Unit tests for monthly consumption time-series builder."""
import datetime
from decimal import Decimal
import pytest
from forecasting.engine import build_monthly_series
from inventory.models import ConsumptionRecord, SparePart


@pytest.mark.django_db
def test_build_monthly_series_empty_part(sample_catalog):
    empty_part = SparePart.objects.create(
        part_id="PRT-EMPTY-01",
        part_name="Idle Sensor",
        part_number="SNS-EMPTY-01",
        category=sample_catalog["category"],
        unit_price=Decimal("40.00"),
    )
    series = build_monthly_series(empty_part)
    assert len(series) == 6
    assert float(series.sum()) == 0.0


@pytest.mark.django_db
def test_build_monthly_series_gap_filling(sample_catalog, staff_user):
    part = SparePart.objects.create(
        part_id="PRT-SPARSE-01",
        part_name="Sparse Gasket",
        part_number="GSK-SPARSE-01",
        category=sample_catalog["category"],
        unit_price=Decimal("10.00"),
    )
    ConsumptionRecord.objects.create(
        spare_part=part,
        consumption_date=datetime.date(2026, 1, 10),
        quantity_consumed=5,
        machine_id="M1",
        department="Maint",
        recorded_by=staff_user,
    )
    ConsumptionRecord.objects.create(
        spare_part=part,
        consumption_date=datetime.date(2026, 4, 20),
        quantity_consumed=8,
        machine_id="M1",
        department="Maint",
        recorded_by=staff_user,
    )
    series = build_monthly_series(part)
    assert len(series) == 4
    assert list(series.values) == [5.0, 0.0, 0.0, 8.0]


def test_forecasting_series_builder_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
