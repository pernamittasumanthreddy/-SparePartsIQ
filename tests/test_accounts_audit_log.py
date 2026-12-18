"""Unit tests for AuditLog ordering and formatting."""
import datetime
import pytest
from django.utils import timezone
from accounts.models import AuditLog


@pytest.mark.django_db
def test_audit_log_ordering_and_system_user_fallback(staff_user):
    first = AuditLog.objects.create(
        user=None,
        action="BATCH_FORECAST",
        module="Forecasting",
        object_repr="Run #1",
    )
    AuditLog.objects.filter(pk=first.pk).update(
        created_at=timezone.now() - datetime.timedelta(minutes=1)
    )
    second = AuditLog.objects.create(
        user=staff_user,
        action="PART_VIEW",
        module="Inventory",
        object_repr="PRT-TEST-01",
    )

    assert str(first) == "[Forecasting] BATCH_FORECAST by system"
    assert staff_user.username in str(second)

    logs = list(AuditLog.objects.all())
    assert logs[0].pk == second.pk
    assert logs[1].pk == first.pk


def test_accounts_audit_log_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
