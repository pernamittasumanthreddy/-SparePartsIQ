"""CSV export views for Purchase Orders."""
import csv
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse

from accounts.decorators import role_required
from accounts.models import User
from .models import PurchaseOrder


@login_required
@role_required(User.Role.ADMIN, User.Role.MANAGER)
def po_export_csv_view(request):
    """Export purchase orders (optionally filtered by status) as CSV."""
    status_filter = request.GET.get("status", "")
    qs = PurchaseOrder.objects.select_related("supplier", "warehouse", "created_by").prefetch_related("items")
    if status_filter:
        qs = qs.filter(status=status_filter)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="sparepartsiq_purchase_orders.csv"'
    writer = csv.writer(response)
    writer.writerow([
        "PO Number",
        "Supplier",
        "Warehouse",
        "Order Date",
        "Expected Delivery",
        "Actual Delivery",
        "Total Amount",
        "Status",
        "Created By",
    ])
    for po in qs:
        writer.writerow([
            po.po_number,
            po.supplier.name,
            po.warehouse.name if po.warehouse else "",
            po.order_date.isoformat() if po.order_date else "",
            po.expected_delivery_date.isoformat() if po.expected_delivery_date else "",
            po.actual_delivery_date.isoformat() if po.actual_delivery_date else "",
            f"{po.total_amount:.2f}",
            po.get_status_display(),
            po.created_by.username if po.created_by else "system",
        ])
    return response
