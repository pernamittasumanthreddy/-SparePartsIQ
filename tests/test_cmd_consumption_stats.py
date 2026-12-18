"""Tests for consumption_summary management command."""
import io
import json
import pytest
from django.core.management import call_command


@pytest.mark.django_db
def test_consumption_summary_command(sample_catalog):
    out = io.StringIO()
    call_command("consumption_summary", "--json", stdout=out)
    data = json.loads(out.getvalue())
    assert len(data["breakdown"]) == 1
    assert data["breakdown"][0]["maintenance_type"] == "PREVENTIVE"
    assert data["breakdown"][0]["records"] == 14
