"""Tests for the local ML Demand Forecasting Engine & Inventory Optimization math."""
from pathlib import Path
import pytest

from forecasting.engine import ALGORITHMS, evaluate_all_algorithms, run_batch_forecast
from forecasting.models import ForecastRun, PartForecast


@pytest.mark.django_db
def test_all_five_algorithms_run_and_evaluate(sample_catalog):
    part = sample_catalog["part"]
    results = evaluate_all_algorithms(part, horizon_days=30)

    assert len(results) == 5
    returned_algos = {r["algorithm"] for r in results}
    assert returned_algos == set(ALGORITHMS)

    for row in results:
        assert row["predicted_demand"] >= 0.0
        assert row["mae"] >= 0.0
        assert row["rmse"] >= 0.0
        assert 0.0 <= row["accuracy"] <= 100.0


@pytest.mark.django_db
def test_batch_forecast_and_joblib_persistence(admin_user, sample_catalog):
    part = sample_catalog["part"]

    # Force Random Forest run to verify .joblib artifact creation
    run_rf = run_batch_forecast(
        algorithm=ForecastRun.Algorithm.RANDOM_FOREST,
        horizon_days=30,
        user=admin_user,
    )
    assert run_rf.parts_processed == 1
    pf = PartForecast.objects.get(forecast_run=run_rf, spare_part=part)
    assert pf.is_active is True
    assert pf.safety_stock > 0
    assert pf.reorder_point > pf.safety_stock
    assert pf.eoq > 0
    assert Path(pf.model_artifact_path).exists()

    # Run BEST_AUTO and ensure older forecast is deactivated
    run_auto = run_batch_forecast(
        algorithm=ForecastRun.Algorithm.BEST_AUTO,
        horizon_days=60,
        user=admin_user,
    )
    pf.refresh_from_db()
    assert pf.is_active is False
    assert PartForecast.objects.filter(spare_part=part, is_active=True, forecast_run=run_auto).count() == 1
