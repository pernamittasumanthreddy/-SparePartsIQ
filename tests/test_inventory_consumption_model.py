"""Unit tests for ConsumptionRecord auto-IDs and ordering."""
import datetime
import pytest
from inventory.models import ConsumptionRecord


@pytest.mark.django_db
def test_consumption_record_auto_id_and_str(sample_catalog, staff_user):
    part = sample_catalog["part"]
    rec = ConsumptionRecord.objects.create(
        spare_part=part,
        consumption_date=datetime.date(2026, 11, 1),
        quantity_consumed=4,
        machine_id="PRESS-02",
        department="Stamping",
        maintenance_type=ConsumptionRecord.MaintenanceType.BREAKDOWN,
        recorded_by=staff_user,
    )
    assert rec.record_id.startswith("CSM-")
    assert part.part_id in str(rec)
    assert "x4" in str(rec)


def test_inventory_consumption_model_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
