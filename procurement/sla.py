"""Supplier SLA grading and lead-time variance utilities."""
from inventory.models import Supplier


def grade_supplier_sla(supplier: Supplier) -> dict:
    """Return letter grade and lead-time variance compared to quoted avg_lead_time_days."""
    stats = supplier.delivery_stats
    rate = stats["on_time_rate"]
    if rate >= 95.0:
        grade = "A"
    elif rate >= 85.0:
        grade = "B"
    elif rate >= 70.0:
        grade = "C"
    else:
        grade = "D"
    drift = round(stats["actual_avg_lead_time"] - float(supplier.avg_lead_time_days), 1)
    return {
        "supplier_code": supplier.code,
        "grade": grade,
        "on_time_rate": rate,
        "lead_time_drift_days": drift,
    }
