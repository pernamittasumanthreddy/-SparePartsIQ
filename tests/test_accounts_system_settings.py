"""Unit tests for SystemSettings singleton behavior and defaults."""
from decimal import Decimal
import pytest
from accounts.models import SystemSettings


@pytest.mark.django_db
def test_system_settings_singleton_idempotent():
    s1 = SystemSettings.get_solo()
    s2 = SystemSettings.get_solo()
    assert s1.pk == 1
    assert s1.pk == s2.pk
    assert SystemSettings.objects.count() == 1


@pytest.mark.django_db
def test_system_settings_default_values_and_str():
    settings = SystemSettings.get_solo()
    assert settings.default_forecast_horizon_days == 30
    assert settings.default_service_level_z == 1.65
    assert settings.ordering_cost_per_po == Decimal("75.00")
    assert settings.annual_holding_cost_rate == 0.20
    assert settings.fast_moving_monthly_threshold == 15
    assert settings.slow_moving_monthly_threshold == 3
    assert settings.plant_code in str(settings)


def test_accounts_system_settings_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
