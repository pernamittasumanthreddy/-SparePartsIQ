"""Management command to audit overstocked spare parts and excess holding value."""
import json
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db.models import F
from inventory.models import SparePart


class Command(BaseCommand):
    help = "Report spare parts whose current_stock exceeds maximum_stock."

    def add_arguments(self, parser):
        parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")

    def handle(self, *args, **options):
        qs = SparePart.objects.filter(maximum_stock__gt=0, current_stock__gt=F("maximum_stock")).order_by("part_id")
        items = []
        total_excess_value = Decimal("0.00")
        for p in qs:
            excess_units = p.current_stock - p.maximum_stock
            excess_val = Decimal(excess_units) * p.unit_price
            total_excess_value += excess_val
            items.append({
                "part_id": p.part_id,
                "excess_units": excess_units,
                "excess_value": float(excess_val),
            })

        if options["as_json"]:
            self.stdout.write(json.dumps({"count": len(items), "total_excess_value": float(total_excess_value), "items": items}))
            return
        self.stdout.write(f"Overstocked parts: {len(items)} | Excess capital: {total_excess_value:.2f}")
