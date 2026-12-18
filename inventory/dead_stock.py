"""Dead-stock identification utility for slow-turning spare parts."""
import datetime
from django.utils import timezone
from inventory.models import ConsumptionRecord, SparePart


def find_dead_stock_parts(lookback_days: int = 180) -> list[SparePart]:
    """Return parts with positive stock and no consumption within `lookback_days`."""
    cutoff = timezone.localdate() - datetime.timedelta(days=max(1, lookback_days))
    active_ids = set(
        ConsumptionRecord.objects.filter(consumption_date__gte=cutoff).values_list("spare_part_id", flat=True)
    )
    return list(
        SparePart.objects.filter(current_stock__gt=0).exclude(id__in=active_ids).order_by("-current_stock")
    )
