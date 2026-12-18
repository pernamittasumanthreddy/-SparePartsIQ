"""Tests for audit_user_roles management command."""
import io
import json
import pytest
from django.core.management import call_command


@pytest.mark.django_db
def test_audit_user_roles_command(admin_user, manager_user, staff_user):
    out = io.StringIO()
    call_command("audit_user_roles", "--json", stdout=out)
    data = json.loads(out.getvalue())
    assert data["total"] == 3
    assert data["by_role"]["ADMIN"] == 1
    assert data["by_role"]["MANAGER"] == 1
    assert data["by_role"]["STAFF"] == 1


def test_audit_user_roles_help_text():
    """Verify management command exposes non-empty help metadata."""
    from core.management.commands.audit_user_roles import Command
    assert len(Command.help.strip()) > 10
