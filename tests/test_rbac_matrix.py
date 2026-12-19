"""Permission matrix tests across Admin, Inventory Manager, and Maintenance Staff roles."""
import pytest
from django.urls import reverse
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_api_rbac_matrix(staff_user, manager_user, admin_user, sample_catalog):
    api = APIClient()

    # Staff: read parts & create requests/consumption, blocked from POs & part creation
    api.force_authenticate(user=staff_user)
    assert api.get("/api/v1/parts/").status_code == 200
    assert api.get("/api/v1/purchase-orders/").status_code == 403
    assert api.post("/api/v1/parts/", {}, format="json").status_code == 403
    req_resp = api.post(
        "/api/v1/requests/",
        {
            "spare_part": sample_catalog["part"].pk,
            "quantity_requested": 2,
            "machine_id": "CNC-01",
            "department": "Machining",
            "urgency": "NORMAL",
        },
        format="json",
    )
    assert req_resp.status_code == 201

    # Manager: can access POs & view all requests
    api.force_authenticate(user=manager_user)
    assert api.get("/api/v1/purchase-orders/").status_code == 200
    assert api.get("/api/v1/requests/").data["count"] == 1


@pytest.mark.django_db
def test_admin_only_master_data_web_routes(client, staff_user, manager_user, admin_user):
    admin_only_urls = [
        reverse("inventory:warehouse_create"),
        reverse("inventory:supplier_create"),
        reverse("accounts:user_create"),
    ]

    for user, expected in [(staff_user, 302), (manager_user, 302), (admin_user, 200)]:
        client.force_login(user)
        for url in admin_only_urls:
            assert client.get(url).status_code == expected
