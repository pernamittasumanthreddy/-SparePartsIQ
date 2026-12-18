"""Tests for per-part inventory turnover helper."""
import pytest
from inventory.turnover import compute_part_turnover


@pytest.mark.django_db
def test_compute_part_turnover(sample_catalog):
    part = sample_catalog["part"]
    res = compute_part_turnover(part, days=365)
    assert res["consumed_units"] > 0
    assert res["turnover_ratio"] > 0
    assert res["days_on_hand"] > 0
