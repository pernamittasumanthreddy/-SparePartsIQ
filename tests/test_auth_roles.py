"""Tests for authentication, password workflows, and role-based access control."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_login_and_dashboard_access(client, admin_user, sample_catalog):
    resp = client.get(reverse("core:dashboard"))
    assert resp.status_code == 302  # Redirects to login when unauthenticated

    logged_in = client.login(username="test_admin", password="Password@123")
    assert logged_in is True
    resp = client.get(reverse("core:dashboard"))
    assert resp.status_code == 200
    assert b"SparePartsIQ" in resp.content


@pytest.mark.django_db
def test_role_based_access_control(client, staff_user, manager_user, admin_user):
    # Staff cannot access Admin User Management or ML Forecasting Center
    client.force_login(staff_user)
    assert client.get(reverse("accounts:user_list")).status_code == 302
    assert client.get(reverse("forecasting:forecast_center")).status_code == 302
    assert client.get(reverse("inventory:part_create")).status_code == 302
    assert client.get(reverse("procurement:request_create")).status_code == 200

    # Manager can access ML Forecasting & Part Create, but NOT Admin User Management
    client.force_login(manager_user)
    assert client.get(reverse("forecasting:forecast_center")).status_code == 200
    assert client.get(reverse("inventory:part_create")).status_code == 200
    assert client.get(reverse("accounts:user_list")).status_code == 302

    # Admin can access User Management and System Settings
    client.force_login(admin_user)
    assert client.get(reverse("accounts:user_list")).status_code == 200
    assert client.get(reverse("accounts:system_settings")).status_code == 200
