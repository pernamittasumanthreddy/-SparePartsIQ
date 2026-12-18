"""Tests for Celery background forecast task wrapper."""
import pytest
from forecasting.models import ForecastRun
from forecasting.tasks import async_run_batch_forecast


@pytest.mark.django_db
def test_async_run_batch_forecast_moving_average(admin_user, sample_catalog):
    result = async_run_batch_forecast(
        algorithm=ForecastRun.Algorithm.MOVING_AVG,
        horizon_days=30,
        user_id=admin_user.pk,
    )
    assert result["parts_processed"] == 1
    assert "run_id" in result
    assert 0.0 <= result["avg_accuracy"] <= 100.0


def test_forecasting_celery_task_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
