"""Management command to list overdue open Purchase Orders."""
import json
from django.core.management.base import BaseCommand
from procurement.models import PurchaseOrder


class Command(BaseCommand):
    help = "Detect open Purchase Orders past their expected delivery date."

    def add_arguments(self, parser):
        parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")

    def handle(self, *args, **options):
        open_pos = PurchaseOrder.objects.exclude(
            status__in=[PurchaseOrder.Status.RECEIVED, PurchaseOrder.Status.CANCELLED]
        ).select_related("supplier")
        overdue = [
            {
                "po_number": po.po_number,
                "supplier": po.supplier.name,
                "status": po.status,
                "expected_delivery_date": po.expected_delivery_date.isoformat() if po.expected_delivery_date else None,
            }
            for po in open_pos
            if po.is_overdue
        ]
        if options["as_json"]:
            self.stdout.write(json.dumps({"overdue_count": len(overdue), "orders": overdue}))
            return
        self.stdout.write(f"Overdue purchase orders: {len(overdue)}")
