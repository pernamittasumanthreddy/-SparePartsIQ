"""CSV export views for executive analytics and supplier delivery scorecards."""
import csv
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse

from accounts.decorators import role_required
from accounts.models import User
from inventory.models import Supplier


@login_required
@role_required(User.Role.ADMIN, User.Role.MANAGER)
def supplier_scorecard_csv_view(request):
    """Export supplier lead-time and on-time delivery SLA scorecard as CSV."""
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="sparepartsiq_supplier_scorecard.csv"'
    writer = csv.writer(response)
    writer.writerow([
        "Supplier Code",
        "Supplier Name",
        "Quoted Lead Time (Days)",
        "Actual Avg Lead Time (Days)",
        "Received POs",
        "On-Time POs",
        "On-Time SLA (%)",
        "Rating",
        "Active",
    ])
    for sup in Supplier.objects.all().order_by("name"):
        stats = sup.delivery_stats
        writer.writerow([
            sup.code,
            sup.name,
            sup.avg_lead_time_days,
            stats["actual_avg_lead_time"],
            stats["total_received"],
            stats["on_time_count"],
            stats["on_time_rate"],
            sup.rating,
            "Yes" if sup.is_active else "No",
        ])
    return response
