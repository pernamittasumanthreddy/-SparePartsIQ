"""Management command summarizing active ML forecasts by shortage risk."""
import json
from collections import Counter
from django.core.management.base import BaseCommand
from forecasting.models import PartForecast


class Command(BaseCommand):
    help = "Summarize active PartForecast counts by shortage_risk tier."

    def add_arguments(self, parser):
        parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")

    def handle(self, *args, **options):
        counts = Counter(
            PartForecast.objects.filter(is_active=True).values_list("shortage_risk", flat=True)
        )
        summary = {
            "CRITICAL": counts.get("CRITICAL", 0),
            "HIGH": counts.get("HIGH", 0),
            "MODERATE": counts.get("MODERATE", 0),
            "LOW": counts.get("LOW", 0),
        }
        if options["as_json"]:
            self.stdout.write(json.dumps(summary))
            return
        self.stdout.write(" ".join(f"{k}={v}" for k, v in summary.items()))
