"""Tests for supplier SLA grading utility."""
import datetime
import pytest
from procurement.models import PurchaseOrder
from procurement.sla import grade_supplier_sla


@pytest.mark.django_db
def test_grade_supplier_sla(sample_catalog, manager_user):
    sup = sample_catalog["supplier"]
    assert grade_supplier_sla(sup)["grade"] == "A"

    PurchaseOrder.objects.create(
        supplier=sup,
        status=PurchaseOrder.Status.RECEIVED,
        order_date=datetime.date(2026, 2, 1),
        expected_delivery_date=datetime.date(2026, 2, 6),
        actual_delivery_date=datetime.date(2026, 2, 10),
        created_by=manager_user,
    )
    res = grade_supplier_sla(sup)
    assert res["grade"] == "D"
    assert res["lead_time_drift_days"] == 4.0


def test_procurement_sla_metrics_module_doc():
    """Verify helper module defines a module docstring."""
    import procurement.sla as mod
    assert mod.__doc__ is not None and len(mod.__doc__.strip()) > 10
