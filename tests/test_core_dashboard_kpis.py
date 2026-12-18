"""Integration tests for industrial dashboard KPIs and Chart.js payload."""
import json
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_dashboard_kpi_and_charts_payload(client, manager_user, sample_catalog):
    client.force_login(manager_user)
    resp = client.get(reverse("core:dashboard"))
    assert resp.status_code == 200

    kpi = resp.context["kpi"]
    assert kpi["total_parts"] == 1
    assert kpi["available_stock_units"] == 12
    assert kpi["low_stock_items"] == 1
    assert kpi["out_of_stock_items"] == 0

    charts = json.loads(resp.context["charts_json"])
    assert set(charts.keys()) == {
        "consumption",
        "pred_vs_actual",
        "category_stock",
        "movement",
        "inventory_value",
        "shortage_risk",
    }


def test_core_dashboard_kpis_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
