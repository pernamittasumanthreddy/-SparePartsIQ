"""Management command reporting stock units and valuation per warehouse."""
import json
from decimal import Decimal
from django.core.management.base import BaseCommand
from inventory.models import Warehouse


class Command(BaseCommand):
    help = "Compute stock units, valuation, and capacity utilization per warehouse."

    def add_arguments(self, parser):
        parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")

    def handle(self, *args, **options):
        rows = []
        for wh in Warehouse.objects.prefetch_related("spare_parts").all():
            parts = list(wh.spare_parts.all())
            units = sum(p.current_stock for p in parts)
            val = sum((p.stock_value for p in parts), Decimal("0.00"))
            util = round((units / wh.capacity_units) * 100.0, 2) if wh.capacity_units else 0.0
            rows.append({
                "code": wh.code,
                "name": wh.name,
                "units": units,
                "valuation": float(val),
                "utilization_pct": util,
            })
        if options["as_json"]:
            self.stdout.write(json.dumps({"warehouses": rows}))
            return
        self.stdout.write(f"Warehouses reported: {len(rows)}")
