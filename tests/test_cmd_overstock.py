"""Tests for audit_overstock management command."""
import io
import json
import pytest
from django.core.management import call_command


@pytest.mark.django_db
def test_audit_overstock_command(sample_catalog):
    part = sample_catalog["part"]
    part.current_stock = 100
    part.maximum_stock = 80
    part.save()

    out = io.StringIO()
    call_command("audit_overstock", "--json", stdout=out)
    data = json.loads(out.getvalue())
    assert data["count"] == 1
    assert data["items"][0]["excess_units"] == 20
    assert data["total_excess_value"] == 500.0


def test_audit_overstock_help_text():
    """Verify management command exposes non-empty help metadata."""
    from core.management.commands.audit_overstock import Command
    assert len(Command.help.strip()) > 10
