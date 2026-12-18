"""Tests for structured audit logging helper."""
import pytest
from django.test import RequestFactory
from accounts.audit import extract_client_ip, record_audit_event


@pytest.mark.django_db
def test_record_audit_event_with_forwarded_ip(staff_user):
    rf = RequestFactory()
    req = rf.get("/", HTTP_X_FORWARDED_FOR="10.20.30.40, 127.0.0.1")
    assert extract_client_ip(req) == "10.20.30.40"

    entry = record_audit_event(
        user=staff_user,
        action="TEST_EVT",
        module="Inventory",
        object_repr="PRT-TEST-01",
        request=req,
    )
    assert entry.ip_address == "10.20.30.40"
