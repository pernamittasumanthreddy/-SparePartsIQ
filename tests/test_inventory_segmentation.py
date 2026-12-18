"""Unit tests for ABC and XYZ segmentation utilities."""
from inventory.segmentation import classify_xyz, compute_pareto_abc


def test_classify_xyz():
    assert classify_xyz([10, 10, 11, 9]) == "X"
    assert classify_xyz([2, 18, 4, 16]) == "Y"
    assert classify_xyz([0, 0, 0, 20]) == "Z"
    assert classify_xyz([]) == "Z"


def test_compute_pareto_abc():
    classes = compute_pareto_abc({"P1": 750.0, "P2": 150.0, "P3": 100.0})
    assert classes["P1"] == "A"
    assert classes["P2"] == "B"
    assert classes["P3"] == "C"
    assert compute_pareto_abc({}) == {}


def test_inventory_abc_helper_module_doc():
    """Verify helper module defines a module docstring."""
    import inventory.segmentation as mod
    assert mod.__doc__ is not None and len(mod.__doc__.strip()) > 10
