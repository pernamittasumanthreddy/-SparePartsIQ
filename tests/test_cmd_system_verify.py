"""Tests for verify_system_integrity management command."""
import io
import json
import pytest
from django.core.management import call_command


@pytest.mark.django_db
def test_verify_system_integrity_command(sample_catalog):
    out = io.StringIO()
    call_command("verify_system_integrity", stdout=out)
    data = json.loads(out.getvalue())
    assert data["settings_initialized"] is True
    assert data["parts_without_warehouse"] == 0
    assert data["parts_without_supplier"] == 0


def test_verify_system_integrity_help_text():
    """Verify management command exposes non-empty help metadata."""
    from core.management.commands.verify_system_integrity import Command
    assert len(Command.help.strip()) > 10
