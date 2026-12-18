"""Tests for export_audit_digest management command."""
import io
import json
import pytest
from django.core.management import call_command
from accounts.models import AuditLog


@pytest.mark.django_db
def test_export_audit_digest_command(staff_user):
    AuditLog.objects.create(user=staff_user, action="LOGIN", module="Auth", object_repr="test_staff")
    out = io.StringIO()
    call_command("export_audit_digest", "--limit", "5", stdout=out)
    data = json.loads(out.getvalue())
    assert data["count"] == 1
    assert data["entries"][0]["action"] == "LOGIN"


def test_export_audit_digest_help_text():
    """Verify management command exposes non-empty help metadata."""
    from core.management.commands.export_audit_digest import Command
    assert len(Command.help.strip()) > 10
