"""Management command checking core database invariants for SparePartsIQ."""
import json
from django.core.management.base import BaseCommand
from accounts.models import SystemSettings
from inventory.models import SparePart


class Command(BaseCommand):
    help = "Run non-destructive data integrity checks across SparePartsIQ models."

    def handle(self, *args, **options):
        SystemSettings.get_solo()
        unassigned_wh = SparePart.objects.filter(warehouse__isnull=True).count()
        unassigned_sup = SparePart.objects.filter(supplier__isnull=True).count()
        zero_stock = SparePart.objects.filter(current_stock=0).count()
        report = {
            "settings_initialized": SystemSettings.objects.filter(pk=1).exists(),
            "parts_without_warehouse": unassigned_wh,
            "parts_without_supplier": unassigned_sup,
            "zero_stock_parts": zero_stock,
        }
        self.stdout.write(json.dumps(report))
