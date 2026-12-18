"""Unit tests for Warehouse and Category models."""
import pytest
from django.db import IntegrityError
from inventory.models import Category, Warehouse


@pytest.mark.django_db
def test_warehouse_ordering_and_uniqueness():
    w2 = Warehouse.objects.create(code="WH-B", name="Beta Store", location="Zone B")
    w1 = Warehouse.objects.create(code="WH-A", name="Alpha Store", location="Zone A")
    assert str(w1) == "WH-A — Alpha Store"
    assert [w.code for w in Warehouse.objects.all()] == ["WH-A", "WH-B"]

    with pytest.raises(IntegrityError):
        Warehouse.objects.create(code="WH-A", name="Duplicate", location="Zone C")


@pytest.mark.django_db
def test_category_ordering_and_str():
    Category.objects.create(code="VLV", name="Valves")
    c_brg = Category.objects.create(code="BRG", name="Bearings")
    assert str(c_brg) == "Bearings"
    assert [c.name for c in Category.objects.all()] == ["Bearings", "Valves"]


def test_inventory_warehouse_model_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
