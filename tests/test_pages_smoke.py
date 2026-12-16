"""Smoke tests verifying all major HTML views render cleanly with HTTP 200."""
import pytest
from django.urls import reverse

from forecasting.engine import run_batch_forecast
from forecasting.models import ForecastRun


@pytest.mark.django_db
def test_all_major_views_render(client, admin_user, sample_catalog):
    part = sample_catalog["part"]
    run_batch_forecast(algorithm=ForecastRun.Algorithm.MOVING_AVG, horizon_days=30, user=admin_user)

    client.force_login(admin_user)
    urls = [
        reverse("core:dashboard"),
        reverse("core:analytics"),
        reverse("inventory:part_list"),
        reverse("inventory:part_detail", args=[part.pk]),
        reverse("inventory:consumption_list"),
        reverse("inventory:consumption_import"),
        reverse("inventory:warehouse_list"),
        reverse("inventory:supplier_list"),
        reverse("inventory:category_list"),
        reverse("forecasting:forecast_center"),
        reverse("forecasting:part_forecast_detail", args=[part.pk]),
        reverse("forecasting:optimization_list"),
        reverse("procurement:po_list"),
        reverse("procurement:po_create"),
        reverse("procurement:request_list"),
        reverse("procurement:request_create"),
        reverse("accounts:profile"),
        reverse("accounts:user_list"),
        reverse("accounts:system_settings"),
    ]
    for url in urls:
        resp = client.get(url)
        assert resp.status_code == 200, f"Expected 200 for {url}, got {resp.status_code}"
