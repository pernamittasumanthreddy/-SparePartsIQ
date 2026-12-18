"""Tests for prune_inactive_forecasts management command."""
import io
import pytest
from django.core.management import call_command
from forecasting.models import ForecastRun, PartForecast


@pytest.mark.django_db
def test_prune_inactive_forecasts_dry_run_and_execute(sample_catalog, admin_user):
    run = ForecastRun.objects.create(algorithm=ForecastRun.Algorithm.MOVING_AVG, executed_by=admin_user)
    PartForecast.objects.create(
        forecast_run=run, spare_part=sample_catalog["part"], algorithm="MOVING_AVG", is_active=False
    )
    PartForecast.objects.create(
        forecast_run=run, spare_part=sample_catalog["part"], algorithm="MOVING_AVG", is_active=True
    )

    dry = io.StringIO()
    call_command("prune_inactive_forecasts", "--dry-run", stdout=dry)
    assert "1 inactive" in dry.getvalue()
    assert PartForecast.objects.count() == 2

    real = io.StringIO()
    call_command("prune_inactive_forecasts", stdout=real)
    assert PartForecast.objects.filter(is_active=True).count() == 1
    assert PartForecast.objects.filter(is_active=False).count() == 0


def test_prune_inactive_forecasts_help_text():
    """Verify management command exposes non-empty help metadata."""
    from core.management.commands.prune_inactive_forecasts import Command
    assert len(Command.help.strip()) > 10
