"""Shared pytest fixtures for SparePartsIQ test suite."""
import datetime
from decimal import Decimal
import pytest
from django.utils import timezone

from accounts.models import SystemSettings, User
from inventory.models import Category, ConsumptionRecord, SparePart, Supplier, Warehouse


@pytest.fixture
def admin_user(db):
    user = User.objects.create_user(
        username="test_admin",
        password="Password@123",
        email="admin@test.local",
        role=User.Role.ADMIN,
        is_staff=True,
        is_superuser=True,
    )
    return user


@pytest.fixture
def manager_user(db):
    return User.objects.create_user(
        username="test_manager",
        password="Password@123",
        email="manager@test.local",
        role=User.Role.MANAGER,
    )


@pytest.fixture
def staff_user(db):
    return User.objects.create_user(
        username="test_staff",
        password="Password@123",
        email="staff@test.local",
        role=User.Role.STAFF,
        department="Machining",
    )


@pytest.fixture
def sample_catalog(db, staff_user):
    SystemSettings.get_solo()
    wh = Warehouse.objects.create(code="WH-T1", name="Test Central", location="Bay 1")
    cat = Category.objects.create(code="BRG", name="Bearings", description="Industrial bearings")
    sup = Supplier.objects.create(
        code="SUP-T1", name="SKF Test Supply", email="skf@test.local", avg_lead_time_days=5
    )
    part = SparePart.objects.create(
        part_id="PRT-TEST-01",
        part_name="SKF 6205 Bearing",
        part_number="6205-2RS-TEST",
        category=cat,
        manufacturer="SKF",
        compatible_machine="CNC-01",
        current_stock=12,
        minimum_stock=15,
        maximum_stock=80,
        unit_price=Decimal("25.00"),
        storage_location="A-01",
        warehouse=wh,
        supplier=sup,
        average_lead_time=5,
        criticality_level=SparePart.Criticality.HIGH,
    )

    # Seed 14 months of realistic consumption history
    today = timezone.localdate().replace(day=15)
    for m_back in range(14, 0, -1):
        dt = today - datetime.timedelta(days=30 * m_back)
        qty = 10 + (m_back % 4) * 3
        ConsumptionRecord.objects.create(
            spare_part=part,
            consumption_date=dt,
            quantity_consumed=qty,
            machine_id="CNC-01",
            department="Machining",
            maintenance_type=ConsumptionRecord.MaintenanceType.PREVENTIVE,
            recorded_by=staff_user,
        )

    return {"warehouse": wh, "category": cat, "supplier": sup, "part": part}
