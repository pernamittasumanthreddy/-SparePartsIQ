"""Tests for check_low_stock management command."""
import io
import json
import pytest
from django.core.management import call_command


@pytest.mark.django_db
def test_check_low_stock_json_and_text(sample_catalog):
    out_json = io.StringIO()
    call_command("check_low_stock", "--json", stdout=out_json)
    payload = json.loads(out_json.getvalue())
    assert payload["count"] == 1
    assert payload["items"][0]["part_id"] == sample_catalog["part"].part_id

    out_txt = io.StringIO()
    call_command("check_low_stock", stdout=out_txt)
    assert sample_catalog["part"].part_id in out_txt.getvalue()


def test_check_low_stock_help_text():
    """Verify management command exposes non-empty help metadata."""
    from core.management.commands.check_low_stock import Command
    assert len(Command.help.strip()) > 10
