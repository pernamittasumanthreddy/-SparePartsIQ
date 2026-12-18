"""Management command to audit user counts across industrial roles."""
import json
from django.core.management.base import BaseCommand
from accounts.models import User


class Command(BaseCommand):
    help = "Summarize user counts by RBAC role and active status."

    def add_arguments(self, parser):
        parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")

    def handle(self, *args, **options):
        summary = {
            "total": User.objects.count(),
            "active": User.objects.filter(is_active=True).count(),
            "by_role": {
                role: User.objects.filter(role=role).count()
                for role, _ in User.Role.choices
            },
        }
        if options["as_json"]:
            self.stdout.write(json.dumps(summary))
            return
        self.stdout.write(f"Users total={summary['total']} active={summary['active']}")
