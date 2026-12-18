"""Management command to generate a supplier delivery SLA report."""
import json
from django.core.management.base import BaseCommand
from inventory.models import Supplier


class Command(BaseCommand):
    help = "Report supplier on-time delivery rates and average lead times."

    def add_arguments(self, parser):
        parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")

    def handle(self, *args, **options):
        rows = [
            {"code": s.code, "name": s.name, **s.delivery_stats}
            for s in Supplier.objects.filter(is_active=True).order_by("code")
        ]
        if options["as_json"]:
            self.stdout.write(json.dumps({"suppliers": rows}))
            return
        for r in rows:
            self.stdout.write(f"{r['code']} | {r['name']} | on_time={r['on_time_rate']}%")
