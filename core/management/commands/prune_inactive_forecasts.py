"""Management command to prune historical inactive PartForecast records."""
from django.core.management.base import BaseCommand
from forecasting.models import PartForecast


class Command(BaseCommand):
    help = "Delete inactive PartForecast records while preserving active forecasts."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Count rows without deleting.")

    def handle(self, *args, **options):
        qs = PartForecast.objects.filter(is_active=False)
        count = qs.count()
        if options["dry_run"]:
            self.stdout.write(f"DRY RUN: {count} inactive forecast(s) would be pruned.")
            return
        deleted, _ = qs.delete()
        self.stdout.write(f"Pruned {deleted} inactive forecast record(s).")
