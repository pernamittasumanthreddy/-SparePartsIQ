"""Tests for CSV formula-injection sanitizer."""
from core.csv_utils import sanitize_csv_cell


def test_sanitize_csv_cell():
    assert sanitize_csv_cell("=CMD()") == "'=CMD()"
    assert sanitize_csv_cell("+123") == "'+123"
    assert sanitize_csv_cell("-SUM(A1)") == "'-SUM(A1)"
    assert sanitize_csv_cell("@evil") == "'@evil"
    assert sanitize_csv_cell("SKF-6205") == "SKF-6205"
    assert sanitize_csv_cell(42) == 42
