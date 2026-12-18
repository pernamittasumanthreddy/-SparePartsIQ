"""Tests for list_pending_requests management command."""
import io
import json
import pytest
from django.core.management import call_command
from procurement.models import SparePartRequest


@pytest.mark.django_db
def test_list_pending_requests_command(sample_catalog, staff_user):
    SparePartRequest.objects.create(
        spare_part=sample_catalog["part"],
        quantity_requested=2,
        machine_id="CNC-01",
        urgency=SparePartRequest.Urgency.URGENT,
        requested_by=staff_user,
    )
    out = io.StringIO()
    call_command("list_pending_requests", "--urgency", "URGENT", "--json", stdout=out)
    data = json.loads(out.getvalue())
    assert data["count"] == 1
    assert data["requests"][0]["urgency"] == "URGENT"


def test_list_pending_requests_help_text():
    """Verify management command exposes non-empty help metadata."""
    from core.management.commands.list_pending_requests import Command
    assert len(Command.help.strip()) > 10
