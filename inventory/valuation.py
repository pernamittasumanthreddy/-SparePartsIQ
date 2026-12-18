"""Aggregation helpers for inventory valuation by category and warehouse."""
from collections import defaultdict
from decimal import Decimal
from inventory.models import SparePart


def valuation_by_category() -> list[dict]:
    """Return sorted list of category valuations and total stock units."""
    totals: dict[str, dict] = defaultdict(lambda: {"units": 0, "value": Decimal("0.00"), "part_count": 0})
    for part in SparePart.objects.select_related("category").all():
        entry = totals[part.category.name]
        entry["units"] += part.current_stock
        entry["value"] += part.stock_value
        entry["part_count"] += 1
    rows = [{"category": k, **v} for k, v in totals.items()]
    rows.sort(key=lambda r: r["value"], reverse=True)
    return rows
