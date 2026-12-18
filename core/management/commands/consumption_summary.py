"""Management command aggregating historical consumption by maintenance type."""
import json
from django.core.management.base import BaseCommand
from django.db.models import Count, Sum
from inventory.models import ConsumptionRecord


class Command(BaseCommand):
    help = "Aggregate spare part consumption quantities by maintenance type."

    def add_arguments(self, parser):
        parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")

    def handle(self, *args, **options):
        rows = list(
            ConsumptionRecord.objects.values("maintenance_type")
            .annotate(records=Count("id"), total_qty=Sum("quantity_consumed"))
            .order_by("maintenance_type")
        )
        if options["as_json"]:
            self.stdout.write(json.dumps({"breakdown": rows}))
            return
        self.stdout.write(f"Maintenance types logged: {len(rows)}")
