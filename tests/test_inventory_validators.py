"""Unit tests for inventory SKU normalization and stock bound validators."""
import pytest
from django.core.exceptions import ValidationError
from inventory.validators import normalize_part_code, validate_stock_bounds


def test_normalize_part_code():
    assert normalize_part_code("  prt 1001 ") == "PRT-1001"
    with pytest.raises(ValidationError):
        normalize_part_code("   ")
    with pytest.raises(ValidationError):
        normalize_part_code("BAD/CODE")


def test_validate_stock_bounds():
    validate_stock_bounds(5, 50)
    validate_stock_bounds(10, 0)
    with pytest.raises(ValidationError):
        validate_stock_bounds(60, 50)
    with pytest.raises(ValidationError):
        validate_stock_bounds(-1, 10)


def test_inventory_sku_validators_module_doc():
    """Verify helper module defines a module docstring."""
    import inventory.validators as mod
    assert mod.__doc__ is not None and len(mod.__doc__.strip()) > 10
