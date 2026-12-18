"""Integration tests for profile, user management, and system settings views."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_profile_and_admin_only_account_views(client, staff_user, manager_user, admin_user):
    client.force_login(staff_user)
    assert client.get(reverse("accounts:profile")).status_code == 200
    assert client.get(reverse("accounts:user_list")).status_code == 302
    assert client.get(reverse("accounts:system_settings")).status_code == 302

    client.force_login(manager_user)
    assert client.get(reverse("accounts:user_list")).status_code == 302

    client.force_login(admin_user)
    assert client.get(reverse("accounts:user_list")).status_code == 200
    assert client.get(reverse("accounts:user_create")).status_code == 200
    assert client.get(reverse("accounts:system_settings")).status_code == 200


def test_accounts_profile_views_module_docstring():
    """Ensure test module includes a descriptive docstring."""
    assert __doc__ is not None and len(__doc__.strip()) > 10
