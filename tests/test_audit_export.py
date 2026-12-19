"""Tests for System Audit Log and Stock Movement CSV export endpoints."""
import pytest
from django.urls import reverse

from accounts.models import AuditLog
from inventory.models import StockMovement


@pytest.mark.django_db
def test_system_audit_log_csv_export(client, admin_user, staff_user):
    AuditLog.objects.create(
        user=admin_user,
        action="SETTINGS_CHECK",
        module="Admin",
        object_repr="PLANT-IND-01",
    )

    client.force_login(staff_user)
    forbidden = client.get(reverse("accounts:system_settings"), {"export": "audit_csv"})
    assert forbidden.status_code == 302  # Non-admin redirected

    client.force_login(admin_user)
    resp = client.get(reverse("accounts:system_settings"), {"export": "audit_csv"})
    assert resp.status_code == 200
    assert "text/csv" in resp["Content-Type"]
    body = resp.content.decode("utf-8")
    assert "Timestamp,User,Module,Action,Object,Details,IP Address" in body
    assert "SETTINGS_CHECK" in body


@pytest.mark.django_db
def test_stock_movements_csv_export(client, manager_user, sample_catalog):
    part = sample_catalog["part"]
    StockMovement.objects.create(
        spare_part=part,
        movement_type=StockMovement.MovementType.INITIAL,
        quantity_change=part.current_stock,
        balance_after=part.current_stock,
        reference="INIT-CSV-TEST",
        created_by=manager_user,
    )

    client.force_login(manager_user)
    resp = client.get(reverse("inventory:part_detail", args=[part.pk]), {"export": "movements_csv"})
    assert resp.status_code == 200
    assert "text/csv" in resp["Content-Type"]
    body = resp.content.decode("utf-8")
    assert "Timestamp,Part ID,Movement Type,Qty Change,Balance After,Reference,Notes,User" in body
    assert "INIT-CSV-TEST" in body
