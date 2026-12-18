"""Tests for declarative user role capability matrix."""
import pytest
from accounts.capabilities import user_has_capability


@pytest.mark.django_db
def test_user_has_capability(admin_user, manager_user, staff_user):
    assert user_has_capability(admin_user, "manage_users") is True
    assert user_has_capability(manager_user, "manage_users") is False
    assert user_has_capability(manager_user, "run_forecast") is True
    assert user_has_capability(staff_user, "run_forecast") is False
    assert user_has_capability(staff_user, "request_part") is True


def test_accounts_password_policy_module_doc():
    """Verify helper module defines a module docstring."""
    import accounts.capabilities as mod
    assert mod.__doc__ is not None and len(mod.__doc__.strip()) > 10
