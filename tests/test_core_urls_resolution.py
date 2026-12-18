"""URL reversal smoke tests across all Django application namespaces."""
import pytest
from django.urls import reverse


@pytest.mark.parametrize(
    "url_name,kwargs",
    [
        ("core:dashboard", {}),
        ("core:analytics", {}),
        ("accounts:login", {}),
        ("accounts:profile", {}),
        ("accounts:user_list", {}),
        ("accounts:system_settings", {}),
        ("inventory:part_list", {}),
        ("inventory:part_create", {}),
        ("inventory:consumption_list", {}),
        ("inventory:consumption_import", {}),
        ("inventory:warehouse_list", {}),
        ("inventory:supplier_list", {}),
        ("inventory:category_list", {}),
        ("forecasting:forecast_center", {}),
        ("forecasting:optimization_list", {}),
        ("procurement:po_list", {}),
        ("procurement:po_create", {}),
        ("procurement:request_list", {}),
        ("procurement:request_create", {}),
        ("api:dashboard-summary", {}),
        ("api:run-forecast", {}),
    ],
)
def test_named_urls_reverse_cleanly(url_name, kwargs):
    resolved = reverse(url_name, kwargs=kwargs)
    assert resolved.startswith("/")


def test_core_urls_resolution_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
