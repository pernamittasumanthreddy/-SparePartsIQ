"""Per-part inventory turnover and days-on-hand helpers."""
import datetime
from django.db.models import Sum
from django.utils import timezone
from inventory.models import ConsumptionRecord, SparePart


def compute_part_turnover(part: SparePart, days: int = 365) -> dict[str, float]:
    """Compute turnover ratio = consumed_units_in_window / current_stock."""
    cutoff = timezone.localdate() - datetime.timedelta(days=max(1, days))
    consumed = (
        ConsumptionRecord.objects.filter(spare_part=part, consumption_date__gte=cutoff).aggregate(
            total=Sum("quantity_consumed")
        )["total"]
        or 0
    )
    if part.current_stock <= 0:
        return {"consumed_units": float(consumed), "turnover_ratio": 0.0, "days_on_hand": 0.0}
    ratio = round(consumed / part.current_stock, 2)
    doh = round(days / ratio, 1) if ratio > 0 else 999.0
    return {"consumed_units": float(consumed), "turnover_ratio": ratio, "days_on_hand": doh}
