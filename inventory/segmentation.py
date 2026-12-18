"""ABC (value Pareto) and XYZ (demand variability) segmentation helpers."""
from __future__ import annotations
import math
from typing import Iterable


def classify_xyz(monthly_demands: Iterable[float]) -> str:
    """Classify demand stability using coefficient of variation (CV = std / mean)."""
    vals = [float(v) for v in monthly_demands]
    if not vals:
        return "Z"
    mean = sum(vals) / len(vals)
    if mean <= 0.0:
        return "Z"
    variance = sum((v - mean) ** 2 for v in vals) / len(vals)
    cv = math.sqrt(variance) / mean
    if cv <= 0.5:
        return "X"
    if cv <= 1.0:
        return "Y"
    return "Z"


def compute_pareto_abc(annual_values: dict[str, float]) -> dict[str, str]:
    """Assign A (<=80%), B (<=95%), C (>95%) classes from annual consumption values."""
    if not annual_values:
        return {}
    sorted_items = sorted(annual_values.items(), key=lambda kv: kv[1], reverse=True)
    total = sum(max(0.0, v) for _, v in sorted_items) or 1.0
    cum = 0.0
    result: dict[str, str] = {}
    for key, val in sorted_items:
        cum += max(0.0, val)
        share = cum / total
        if share <= 0.80:
            result[key] = "A"
        elif share <= 0.95:
            result[key] = "B"
        else:
            result[key] = "C"
    return result
