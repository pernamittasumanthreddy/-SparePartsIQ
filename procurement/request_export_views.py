"""CSV export views for Maintenance Spare Part Requests."""
import csv
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse

from .models import SparePartRequest


@login_required
def request_export_csv_view(request):
    """Export spare part requests (scoped by user role) as CSV."""
    qs = SparePartRequest.objects.select_related("spare_part", "requested_by", "reviewed_by")
    if request.user.is_staff_role and not request.user.can_manage_inventory:
        qs = qs.filter(requested_by=request.user)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="sparepartsiq_part_requests.csv"'
    writer = csv.writer(response)
    writer.writerow([
        "Request Number",
        "Part ID",
        "Part Name",
        "Quantity Requested",
        "Machine ID",
        "Department",
        "Urgency",
        "Status",
        "Requested By",
        "Created At",
    ])
    for req in qs:
        writer.writerow([
            req.request_number,
            req.spare_part.part_id,
            req.spare_part.part_name,
            req.quantity_requested,
            req.machine_id,
            req.department,
            req.get_urgency_display(),
            req.get_status_display(),
            req.requested_by.username,
            req.created_at.isoformat(),
        ])
    return response
