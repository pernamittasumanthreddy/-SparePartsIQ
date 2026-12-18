"""Management command to export recent AuditLog entries."""
import json
from django.core.management.base import BaseCommand
from accounts.models import AuditLog


class Command(BaseCommand):
    help = "Export the latest AuditLog entries as JSON."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=25, help="Maximum entries to emit.")

    def handle(self, *args, **options):
        limit = max(1, options["limit"])
        logs = AuditLog.objects.select_related("user")[:limit]
        payload = [
            {
                "module": log.module,
                "action": log.action,
                "object_repr": log.object_repr,
                "user": log.user.username if log.user else "system",
            }
            for log in logs
        ]
        self.stdout.write(json.dumps({"count": len(payload), "entries": payload}))
