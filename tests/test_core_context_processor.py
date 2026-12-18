"""Unit tests for global_industrial_context template context processor."""
import pytest
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory
from core.context_processors import global_industrial_context
from procurement.models import SparePartRequest


@pytest.mark.django_db
def test_global_industrial_context_anon_and_auth(staff_user, sample_catalog):
    factory = RequestFactory()

    anon_req = factory.get("/")
    anon_req.user = AnonymousUser()
    anon_ctx = global_industrial_context(anon_req)
    assert "sys_settings" in anon_ctx
    assert "alert_low_stock_count" not in anon_ctx

    SparePartRequest.objects.create(
        spare_part=sample_catalog["part"],
        quantity_requested=1,
        machine_id="CNC-01",
        requested_by=staff_user,
    )
    auth_req = factory.get("/")
    auth_req.user = staff_user
    auth_ctx = global_industrial_context(auth_req)
    assert auth_ctx["alert_low_stock_count"] == 1
    assert auth_ctx["alert_out_stock_count"] == 0
    assert auth_ctx["alert_total_stock_issues"] == 1
    assert auth_ctx["alert_pending_requests"] == 1


def test_core_context_processor_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
