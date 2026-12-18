"""CSV cell sanitization helpers to prevent spreadsheet formula injection."""
from typing import Any

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_csv_cell(value: Any) -> Any:
    """Prefix string values starting with spreadsheet formula triggers using a leading apostrophe."""
    if isinstance(value, str) and value.startswith(FORMULA_PREFIXES):
        return f"'{value}"
    return value
