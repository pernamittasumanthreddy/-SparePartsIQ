"""JSON alert feeds for low-stock and out-of-stock spare parts."""
from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.http import JsonResponse

from .models import SparePart


@login_required
def low_stock_json_feed_view(request):
    """Return active low-stock and out-of-stock spare parts ordered by severity."""
    parts = (
        SparePart.objects.filter(current_stock__lte=F("minimum_stock"))
        .select_related("category", "supplier", "warehouse")
        .order_by("current_stock", "part_id")
    )
    items = [
        {
            "part_id": p.part_id,
            "part_name": p.part_name,
            "part_number": p.part_number,
            "category": p.category.name,
            "current_stock": p.current_stock,
            "minimum_stock": p.minimum_stock,
            "status": p.stock_status,
            "criticality": p.criticality_level,
            "supplier": p.supplier.name if p.supplier else None,
            "lead_time_days": p.average_lead_time,
        }
        for p in parts
    ]
    return JsonResponse({"count": len(items), "alerts": items})
