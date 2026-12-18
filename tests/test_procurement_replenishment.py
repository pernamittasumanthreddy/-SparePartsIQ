"""Tests for draft PO replenishment builder service."""
import pytest
from forecasting.models import ForecastRun, PartForecast
from procurement.models import PurchaseOrder
from procurement.replenishment import build_draft_pos_from_forecasts


@pytest.mark.django_db
def test_build_draft_pos_from_forecasts(sample_catalog, manager_user):
    run = ForecastRun.objects.create(algorithm=ForecastRun.Algorithm.MOVING_AVG, executed_by=manager_user)
    PartForecast.objects.create(
        forecast_run=run,
        spare_part=sample_catalog["part"],
        algorithm="MOVING_AVG",
        recommended_order_qty=25,
        is_active=True,
    )
    pos = build_draft_pos_from_forecasts(user=manager_user)
    assert len(pos) == 1
    assert pos[0].status == PurchaseOrder.Status.DRAFT
    assert pos[0].items.count() == 1
    assert pos[0].items.first().quantity_ordered == 25


def test_procurement_po_builder_module_doc():
    """Verify helper module defines a module docstring."""
    import procurement.replenishment as mod
    assert mod.__doc__ is not None and len(mod.__doc__.strip()) > 10
