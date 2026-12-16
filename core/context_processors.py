"""Global template context processor for system settings and alert badges."""
from django.db.models import F
from accounts.models import SystemSettings
from inventory.models import SparePart
from procurement.models import SparePartRequest


def global_industrial_context(request):
    if not request.user.is_authenticated:
        return {"sys_settings": SystemSettings.get_solo()}

    low_count = SparePart.objects.filter(current_stock__gt=0, current_stock__lte=F("minimum_stock")).count()
    out_count = SparePart.objects.filter(current_stock__lte=0).count()
    pending_reqs = SparePartRequest.objects.filter(status=SparePartRequest.Status.PENDING).count()

    return {
        "sys_settings": SystemSettings.get_solo(),
        "alert_low_stock_count": low_count,
        "alert_out_stock_count": out_count,
        "alert_total_stock_issues": low_count + out_count,
        "alert_pending_requests": pending_reqs,
    }
