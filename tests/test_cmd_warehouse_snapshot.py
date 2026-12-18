"""Tests for warehouse_valuation_snapshot management command."""
import io
import json
import pytest
from django.core.management import call_command


@pytest.mark.django_db
def test_warehouse_valuation_snapshot_command(sample_catalog):
    out = io.StringIO()
    call_command("warehouse_valuation_snapshot", "--json", stdout=out)
    data = json.loads(out.getvalue())
    assert len(data["warehouses"]) == 1
    assert data["warehouses"][0]["units"] == 12
    assert data["warehouses"][0]["valuation"] == 300.0


def test_warehouse_valuation_snapshot_help_text():
    """Verify management command exposes non-empty help metadata."""
    from core.management.commands.warehouse_valuation_snapshot import Command
    assert len(Command.help.strip()) > 10
