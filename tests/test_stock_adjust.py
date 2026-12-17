"""Tests for quick cycle-count stock adjustment workflow and RBAC."""
import pytest
from django.urls import reverse

from inventory.models import StockMovement


@pytest.mark.django_db
def test_part_quick_adjust_rbac_and_validation(client, staff_user, manager_user, sample_catalog):
    part = sample_catalog["part"]
    url = reverse("inventory:part_adjust", args=[part.pk])

    # Staff cannot adjust stock
    client.force_login(staff_user)
    resp_staff = client.post(url, {"delta": 5, "reason": "Unauthorized"})
    assert resp_staff.status_code == 302
    part.refresh_from_db()
    assert part.current_stock == 12

    # Manager can adjust stock up
    client.force_login(manager_user)
    resp_ok = client.post(url, {"delta": 8, "reason": "Physical bin recount"})
    assert resp_ok.status_code == 302
    part.refresh_from_db()
    assert part.current_stock == 20
    assert StockMovement.objects.filter(spare_part=part, reference="CYCLE-COUNT", quantity_change=8).exists()

    # Negative adjustment below zero is rejected
    client.post(url, {"delta": -50, "reason": "Invalid negative"})
    part.refresh_from_db()
    assert part.current_stock == 20
