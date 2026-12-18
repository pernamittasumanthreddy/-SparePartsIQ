"""Tests for supplier_sla_report management command."""
import io
import json
import pytest
from django.core.management import call_command


@pytest.mark.django_db
def test_supplier_sla_report_command(sample_catalog):
    out = io.StringIO()
    call_command("supplier_sla_report", "--json", stdout=out)
    data = json.loads(out.getvalue())
    assert len(data["suppliers"]) == 1
    assert data["suppliers"][0]["code"] == sample_catalog["supplier"].code


def test_supplier_sla_report_help_text():
    """Verify management command exposes non-empty help metadata."""
    from core.management.commands.supplier_sla_report import Command
    assert len(Command.help.strip()) > 10
