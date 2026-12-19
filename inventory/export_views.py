"""CSV export views for historical spare-part consumption logs."""
import csv
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponse

from .models import ConsumptionRecord


@login_required
def consumption_export_csv_view(request):
    """Export filtered historical consumption records as CSV."""
    q = request.GET.get("q", "").strip()
    mtype = request.GET.get("maintenance_type", "")

    qs = ConsumptionRecord.objects.select_related("spare_part", "recorded_by").all()
    if q:
        qs = qs.filter(
            Q(spare_part__part_id__icontains=q)
            | Q(spare_part__part_name__icontains=q)
            | Q(machine_id__icontains=q)
            | Q(department__icontains=q)
        )
    if mtype:
        qs = qs.filter(maintenance_type=mtype)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="sparepartsiq_consumption_history.csv"'
    writer = csv.writer(response)
    writer.writerow([
        "Record ID",
        "Part ID",
        "Part Name",
        "Consumption Date",
        "Quantity Consumed",
        "Machine ID",
        "Department",
        "Maintenance Type",
        "Recorded By",
        "Notes",
    ])
    for rec in qs:
        writer.writerow([
            rec.record_id,
            rec.spare_part.part_id,
            rec.spare_part.part_name,
            rec.consumption_date.isoformat(),
            rec.quantity_consumed,
            rec.machine_id,
            rec.department,
            rec.get_maintenance_type_display(),
            rec.recorded_by.username if rec.recorded_by else "system",
            rec.notes,
        ])
    return response
