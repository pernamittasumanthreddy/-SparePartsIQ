"""Tests for forecast_risk_summary management command."""
import io
import json
import pytest
from django.core.management import call_command
from forecasting.models import ForecastRun, PartForecast


@pytest.mark.django_db
def test_forecast_risk_summary_command(sample_catalog, admin_user):
    run = ForecastRun.objects.create(algorithm=ForecastRun.Algorithm.MOVING_AVG, executed_by=admin_user)
    PartForecast.objects.create(
        forecast_run=run,
        spare_part=sample_catalog["part"],
        algorithm="MOVING_AVG",
        shortage_risk="HIGH",
        is_active=True,
    )
    out = io.StringIO()
    call_command("forecast_risk_summary", "--json", stdout=out)
    data = json.loads(out.getvalue())
    assert data["HIGH"] == 1
    assert data["CRITICAL"] == 0


def test_forecast_risk_summary_help_text():
    """Verify management command exposes non-empty help metadata."""
    from core.management.commands.forecast_risk_summary import Command
    assert len(Command.help.strip()) > 10
