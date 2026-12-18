"""Integration tests for spare part catalog search and filter parameters."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_part_list_filters_and_csv_export(client, staff_user, sample_catalog):
    client.force_login(staff_user)
    url = reverse("inventory:part_list")
    part = sample_catalog["part"]

    r_search = client.get(url, {"q": "6205"})
    assert r_search.status_code == 200
    assert part in r_search.context["page_obj"].object_list

    r_low = client.get(url, {"status": "LOW_STOCK"})
    assert r_low.status_code == 200
    assert part in r_low.context["page_obj"].object_list

    r_out = client.get(url, {"status": "OUT_OF_STOCK"})
    assert r_out.status_code == 200
    assert part not in r_out.context["page_obj"].object_list

    r_csv = client.get(url, {"export": "csv"})
    assert r_csv.status_code == 200
    assert r_csv["Content-Type"] == "text/csv"


def test_inventory_part_filters_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
