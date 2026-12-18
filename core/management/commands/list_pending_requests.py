"""Management command to inspect pending maintenance spare part requests."""
import json
from django.core.management.base import BaseCommand
from procurement.models import SparePartRequest


class Command(BaseCommand):
    help = "List pending SparePartRequest items awaiting review."

    def add_arguments(self, parser):
        parser.add_argument("--urgency", type=str, default="", help="Filter by urgency level.")
        parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")

    def handle(self, *args, **options):
        qs = SparePartRequest.objects.filter(status=SparePartRequest.Status.PENDING).select_related("spare_part")
        if options["urgency"]:
            qs = qs.filter(urgency=options["urgency"].upper())
        rows = [
            {
                "request_number": r.request_number,
                "part_id": r.spare_part.part_id,
                "quantity": r.quantity_requested,
                "urgency": r.urgency,
                "machine_id": r.machine_id,
            }
            for r in qs
        ]
        if options["as_json"]:
            self.stdout.write(json.dumps({"count": len(rows), "requests": rows}))
            return
        self.stdout.write(f"Pending maintenance requests: {len(rows)}")
