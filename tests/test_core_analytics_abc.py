"""Integration tests for core analytics view."""
import json
import pytest
from django.urls import reverse
from forecasting.engine import run_batch_forecast
from forecasting.models import ForecastRun


@pytest.mark.django_db
def test_analytics_view_context(client, manager_user, sample_catalog):
    run_batch_forecast(algorithm=ForecastRun.Algorithm.MOVING_AVG, horizon_days=30, user=manager_user)

    client.force_login(manager_user)
    resp = client.get(reverse("core:analytics"))
    assert resp.status_code == 200
    abc = resp.context["abc_summary"]
    assert abc["A"]["count"] + abc["B"]["count"] + abc["C"]["count"] == 1

    dept_chart = json.loads(resp.context["dept_chart_json"])
    assert "Machining" in dept_chart["labels"]


def test_core_analytics_abc_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
