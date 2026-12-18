"""Unit tests for custom User model role helpers and formatting."""
import pytest
from accounts.models import User


@pytest.mark.django_db
def test_user_role_properties_and_permissions():
    admin = User.objects.create_user(username="u_admin", password="Password@123", role=User.Role.ADMIN)
    manager = User.objects.create_user(username="u_mgr", password="Password@123", role=User.Role.MANAGER)
    staff = User.objects.create_user(username="u_staff", password="Password@123", role=User.Role.STAFF)
    superuser = User.objects.create_user(
        username="u_super", password="Password@123", role=User.Role.STAFF, is_superuser=True
    )

    assert admin.is_admin_role is True
    assert admin.can_manage_users is True
    assert admin.can_manage_inventory is True

    assert manager.is_manager_role is True
    assert manager.can_manage_inventory is True
    assert manager.can_manage_procurement is True
    assert manager.can_manage_users is False

    assert staff.is_staff_role is True
    assert staff.can_manage_inventory is False
    assert staff.can_manage_procurement is False
    assert staff.can_manage_users is False

    assert superuser.is_admin_role is True
    assert superuser.can_manage_users is True


@pytest.mark.django_db
def test_user_str_representation():
    user_no_name = User.objects.create_user(username="tech01", password="Password@123", role=User.Role.STAFF)
    assert "tech01" in str(user_no_name)
    assert "Maintenance Staff" in str(user_no_name)

    user_named = User.objects.create_user(
        username="tech02",
        password="Password@123",
        first_name="Asha",
        last_name="Verma",
        role=User.Role.MANAGER,
    )
    assert str(user_named) == "Asha Verma (Inventory Manager)"


def test_accounts_user_model_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
