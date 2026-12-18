"""Management command to inspect low-stock and out-of-stock spare parts."""
import json
from django.core.management.base import BaseCommand
from django.db.models import F
from inventory.models import SparePart


class Command(BaseCommand):
    help = "List spare parts currently at or below minimum stock thresholds."

    def add_arguments(self, parser):
        parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")
        parser.add_argument("--critical-only", action="store_true", help="Filter to CRITICAL parts only.")

    def handle(self, *args, **options):
        qs = SparePart.objects.filter(current_stock__lte=F("minimum_stock")).order_by("current_stock", "part_id")
        if options["critical_only"]:
            qs = qs.filter(criticality_level=SparePart.Criticality.CRITICAL)

        rows = [
            {
                "part_id": p.part_id,
                "part_name": p.part_name,
                "current_stock": p.current_stock,
                "minimum_stock": p.minimum_stock,
                "status": p.stock_status,
                "criticality": p.criticality_level,
            }
            for p in qs
        ]
        if options["as_json"]:
            self.stdout.write(json.dumps({"count": len(rows), "items": rows}, indent=2))
            return

        if not rows:
            self.stdout.write("All spare parts are above minimum stock levels.")
            return
        for row in rows:
            self.stdout.write(
                f"{row['part_id']} | {row['part_name']} | stock={row['current_stock']}/{row['minimum_stock']} ({row['status']})"
            )
