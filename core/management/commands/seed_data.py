"""Management command to populate SparePartsIQ with realistic industrial data & ML forecasts."""
import datetime
import math
import random
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import SystemSettings, User
from forecasting.engine import run_batch_forecast
from forecasting.models import ForecastRun
from inventory.models import Category, ConsumptionRecord, SparePart, StockMovement, Supplier, Warehouse
from procurement.models import PurchaseOrder, PurchaseOrderItem, SparePartRequest


class Command(BaseCommand):
    help = "Seed realistic industrial spare parts, 18-month consumption history, POs, and ML forecasts."

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write("Seeding SparePartsIQ industrial dataset...")
        rng = random.Random(42)

        SystemSettings.get_solo()

        # 1. Users (3 Roles)
        admin_user, _ = User.objects.get_or_create(
            username="admin",
            defaults={
                "first_name": "Arjun",
                "last_name": "Mehta",
                "email": "admin@sparepartsiq.local",
                "role": User.Role.ADMIN,
                "employee_id": "EMP-1001",
                "department": "Plant Engineering",
                "job_title": "Chief Plant Administrator",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        admin_user.set_password("Admin@123")
        admin_user.save()

        manager_user, _ = User.objects.get_or_create(
            username="manager",
            defaults={
                "first_name": "Priya",
                "last_name": "Nair",
                "email": "manager@sparepartsiq.local",
                "role": User.Role.MANAGER,
                "employee_id": "EMP-1042",
                "department": "MRO Inventory & Procurement",
                "job_title": "Senior Inventory Manager",
            },
        )
        manager_user.set_password("Manager@123")
        manager_user.save()

        staff_user, _ = User.objects.get_or_create(
            username="staff",
            defaults={
                "first_name": "Rohan",
                "last_name": "Kulkarni",
                "email": "staff@sparepartsiq.local",
                "role": User.Role.STAFF,
                "employee_id": "EMP-2018",
                "department": "CNC Machining Maintenance",
                "job_title": "Lead Maintenance Technician",
            },
        )
        staff_user.set_password("Staff@123")
        staff_user.save()

        # 2. Warehouses
        wh_specs = [
            ("WH-MAIN", "Main Plant Central Stores", "Building A, Industrial Estate Phase II", "Priya Nair", 25000),
            ("WH-AUTO", "Automotive Service Bay Depot", "Bay 4, Service Wing", "Vikram Rao", 8000),
            ("WH-HVY", "Heavy Press & Foundry Crib", "Hall C, South Yard", "Suresh Patel", 12000),
        ]
        warehouses = {}
        for code, name, loc, mgr, cap in wh_specs:
            wh, _ = Warehouse.objects.get_or_create(
                code=code, defaults={"name": name, "location": loc, "manager_name": mgr, "capacity_units": cap}
            )
            warehouses[code] = wh

        # 3. Categories
        cat_specs = [
            ("BRG", "Bearings & Bushings", "Deep groove, angular contact, spherical roller & thrust bearings"),
            ("HYD", "Hydraulic & Pneumatic", "Solenoid valves, actuators, high-pressure seals & cylinders"),
            ("ELC", "Electrical & Sensors", "Inductive proximity sensors, PLC relays, contactors & encoders"),
            ("BLT", "Belts & Couplings", "Timing belts, V-belts, jaw couplings & chain sprockets"),
            ("FLT", "Filters & Lubricants", "Hydraulic return filters, air cartridges & synthetic grease"),
            ("CNC", "CNC & Spindle Components", "Tool holders, drawbar springs, ball screws & coolant pumps"),
        ]
        categories = {}
        for code, name, desc in cat_specs:
            cat, _ = Category.objects.get_or_create(code=code, defaults={"name": name, "description": desc})
            categories[code] = cat

        # 4. Suppliers
        sup_specs = [
            ("SUP-SKF", "SKF Industrial Distribution", "Anita Sharma", "orders@skf-dist.local", "+1-555-0141", 5, 4.8),
            ("SUP-BOSCH", "Bosch Rexroth Motion Systems", "Karan Verma", "supply@rexroth-ind.local", "+1-555-0182", 10, 4.6),
            ("SUP-SIEM", "Siemens Automation Spares", "Neha Gupta", "spares@siemens-ind.local", "+1-555-0194", 7, 4.7),
            ("SUP-GATES", "Gates Power Transmission Co.", "David Chen", "sales@gates-pt.local", "+1-555-0211", 4, 4.5),
            ("SUP-DON", "Donaldson Filtration Corp.", "Rajesh Iyer", "fulfillment@donaldson.local", "+1-555-0244", 6, 4.4),
            ("SUP-FESTO", "Festo Pneumatic Solutions", "Elena Rostova", "b2b@festo-spares.local", "+1-555-0299", 12, 4.2),
        ]
        suppliers = {}
        for code, name, contact, email, phone, lead, rating in sup_specs:
            sup, _ = Supplier.objects.get_or_create(
                code=code,
                defaults={
                    "name": name,
                    "contact_person": contact,
                    "email": email,
                    "phone": phone,
                    "avg_lead_time_days": lead,
                    "rating": rating,
                },
            )
            suppliers[code] = sup

        # 5. Spare Parts (20 realistic SKUs with varied velocity & stock conditions)
        # Tuple: (part_id, name, oem_num, cat, sup, wh, mfg, machine, cur_stock, min_s, max_s, price, bin, lead, crit, base_monthly, seasonal_amp, trend)
        part_specs = [
            ("PRT-1001", "SKF Deep Groove Ball Bearing 6205-2RS", "6205-2RSH/C3", "BRG", "SUP-SKF", "WH-MAIN", "SKF", "CNC-MILL-01..06", 18, 25, 140, "14.50", "A-01-R2", 5, "HIGH", 28, 6, 0.3),
            ("PRT-1002", "NSK Angular Contact Spindle Bearing 7008C", "7008CTYNDBLP4", "BRG", "SUP-SKF", "WH-MAIN", "NSK", "VMC-SPINDLE-01..03", 4, 6, 30, "148.00", "A-01-R4", 9, "CRITICAL", 5, 2, 0.1),
            ("PRT-1003", "Timken Tapered Roller Bearing Set 30208", "30208-90012", "BRG", "SUP-SKF", "WH-HVY", "Timken", "HYD-PRESS-01..02", 42, 12, 80, "34.20", "C-04-B1", 6, "MEDIUM", 9, 3, 0.05),
            ("PRT-1004", "Bosch Rexroth 4/3 Directional Solenoid Valve", "4WE6D6X/EG24N9K4", "HYD", "SUP-BOSCH", "WH-HVY", "Bosch Rexroth", "INJ-MOLD-01..04", 2, 5, 20, "285.00", "C-02-S1", 12, "CRITICAL", 4, 1.5, 0.1),
            ("PRT-1005", "Parker Hydraulic Piston Seal Kit 63mm", "PK-SEAL-63-VIT", "HYD", "SUP-BOSCH", "WH-HVY", "Parker", "HYD-PRESS-01..04", 35, 15, 90, "42.00", "C-02-S4", 8, "HIGH", 14, 4, 0.2),
            ("PRT-1006", "Festo Double-Acting Pneumatic Cylinder 50x100", "DSBC-50-100-PPVA", "HYD", "SUP-FESTO", "WH-MAIN", "Festo", "PACK-LINE-01..03", 0, 4, 18, "165.00", "B-03-P2", 12, "CRITICAL", 3.5, 1, 0.05),
            ("PRT-1007", "Siemens Inductive Proximity Sensor M12 PNP", "3RG4012-3AG01", "ELC", "SUP-SIEM", "WH-MAIN", "Siemens", "CONVEYOR-A1..A8", 22, 20, 120, "38.50", "B-01-E1", 7, "HIGH", 24, 5, 0.4),
            ("PRT-1008", "Schneider Electric Power Contactor 32A 24V", "LC1D32BD", "ELC", "SUP-SIEM", "WH-MAIN", "Schneider", "MCC-PANEL-01..05", 16, 8, 45, "54.00", "B-01-E5", 7, "HIGH", 7, 2, 0.1),
            ("PRT-1009", "Omron Rotary Incremental Encoder 1000PPR", "E6B2-CWZ6C", "ELC", "SUP-SIEM", "WH-AUTO", "Omron", "CNC-LATHE-01..04", 9, 4, 20, "112.00", "D-02-E2", 9, "CRITICAL", 2.2, 0.8, 0.02),
            ("PRT-1010", "Gates PowerGrip HTD Timing Belt 8M-1120", "1120-8M-30", "BLT", "SUP-GATES", "WH-MAIN", "Gates", "CONVEYOR-A1..A4", 12, 18, 95, "29.75", "A-04-B3", 4, "MEDIUM", 22, 7, 0.25),
            ("PRT-1011", "Gates Heavy-Duty V-Belt B68 Hi-Power II", "B68-9003-2068", "BLT", "SUP-GATES", "WH-AUTO", "Gates", "COMPRESSOR-01..03", 58, 15, 70, "19.80", "D-01-B1", 4, "LOW", 11, 4, 0.05),
            ("PRT-1012", "Lovejoy Elastomer Jaw Coupling Spider L110", "L110-SOX-68514", "BLT", "SUP-GATES", "WH-HVY", "Lovejoy", "PUMP-SKID-01..06", 28, 10, 60, "16.40", "C-03-C2", 5, "MEDIUM", 8, 2, 0.1),
            ("PRT-1013", "Donaldson Hydraulic Return Line Filter Element", "P171555-HYD", "FLT", "SUP-DON", "WH-HVY", "Donaldson", "HYD-POWER-01..05", 15, 20, 100, "46.00", "C-01-F1", 6, "HIGH", 20, 5, 0.2),
            ("PRT-1014", "Mann-Hummel Compressor Air Intake Cartridge", "C20500-AIR", "FLT", "SUP-DON", "WH-AUTO", "Mann-Hummel", "AIR-COMP-01..03", 44, 10, 55, "32.50", "D-03-F2", 6, "MEDIUM", 6, 3, 0.05),
            ("PRT-1015", "SKF LGMT 2 Synthetic Lithium Grease 400g", "LGMT2/0.4", "FLT", "SUP-SKF", "WH-MAIN", "SKF", "ALL-ROTATING-ASSETS", 85, 30, 180, "11.25", "A-05-L1", 3, "LOW", 36, 8, 0.35),
            ("PRT-1016", "BT40 Precision Collet Chuck Tool Holder", "BT40-ER32-100", "CNC", "SUP-SIEM", "WH-MAIN", "Kennametal", "CNC-MILL-01..06", 14, 5, 25, "135.00", "A-02-T1", 10, "HIGH", 2.0, 0.5, 0.0),
            ("PRT-1017", "High-Pressure Coolant Pump Impeller Seal", "GRUN-CRK-SEAL", "CNC", "SUP-BOSCH", "WH-MAIN", "Grundfos", "CNC-COOLANT-01..04", 3, 8, 36, "68.00", "A-02-T4", 8, "HIGH", 9, 2.5, 0.15),
            ("PRT-1018", "Spindle Drawbar Belleville Spring Stack (10pc)", "DB-BEL-40-SET", "CNC", "SUP-SKF", "WH-MAIN", "Mubea", "VMC-SPINDLE-01..03", 11, 4, 24, "89.00", "A-02-T6", 11, "CRITICAL", 1.8, 0.6, 0.0),
            ("PRT-1019", "Automotive Brake Caliper Guide Pin Boot Kit", "TRW-ST1160", "HYD", "SUP-BOSCH", "WH-AUTO", "TRW", "FLEET-SVC-BAY-01..04", 65, 15, 60, "18.90", "D-04-A1", 5, "LOW", 13, 3.5, 0.1),
            ("PRT-1020", "Heavy Duty 24V Starter Solenoid Relay", "BOSCH-0331402002", "ELC", "SUP-SIEM", "WH-AUTO", "Bosch", "FLEET-TRUCKS-01..10", 7, 10, 45, "74.00", "D-02-E5", 7, "HIGH", 10, 3, 0.2),
        ]

        parts = []
        part_profiles = {}
        for spec in part_specs:
            (pid, name, oem, cat_c, sup_c, wh_c, mfg, mach, cur_s, min_s, max_s, price, bin_loc, lead, crit, base_m, amp, trend) = spec
            part, created = SparePart.objects.get_or_create(
                part_id=pid,
                defaults={
                    "part_name": name,
                    "part_number": oem,
                    "category": categories[cat_c],
                    "description": f"Industrial OEM spare part for {mach}. Stored at {bin_loc}.",
                    "manufacturer": mfg,
                    "compatible_machine": mach,
                    "current_stock": cur_s,
                    "minimum_stock": min_s,
                    "maximum_stock": max_s,
                    "unit_price": Decimal(price),
                    "storage_location": bin_loc,
                    "warehouse": warehouses[wh_c],
                    "supplier": suppliers[sup_c],
                    "average_lead_time": lead,
                    "criticality_level": crit,
                },
            )
            parts.append(part)
            part_profiles[part.id] = (base_m, amp, trend)
            if created and cur_s > 0:
                StockMovement.objects.create(
                    spare_part=part,
                    movement_type=StockMovement.MovementType.INITIAL,
                    quantity_change=cur_s,
                    balance_after=cur_s,
                    reference="SEED-INIT",
                    notes="Initial warehouse stock audit",
                    created_by=admin_user,
                )

        # 6. 18 Months of Realistic Historical Consumption Records (only seed if empty)
        if ConsumptionRecord.objects.count() == 0:
            today = timezone.localdate().replace(day=1)
            depts = ["CNC Machining", "Hydraulic Press Line", "Assembly & Packaging", "Fleet Maintenance"]
            mtypes = [
                ConsumptionRecord.MaintenanceType.PREVENTIVE,
                ConsumptionRecord.MaintenanceType.PREVENTIVE,
                ConsumptionRecord.MaintenanceType.CORRECTIVE,
                ConsumptionRecord.MaintenanceType.BREAKDOWN,
                ConsumptionRecord.MaintenanceType.OVERHAUL,
            ]
            records = []
            rec_counter = 1
            for m_offset in range(18, 0, -1):
                y = today.year
                m = today.month - m_offset
                while m <= 0:
                    m += 12
                    y -= 1
                month_start = datetime.date(y, m, 1)
                seasonal_phase = math.sin(2.0 * math.pi * (month_start.month - 2) / 12.0)

                for part in parts:
                    base_m, amp, trend = part_profiles[part.id]
                    expected_month_qty = max(
                        0.0,
                        base_m + (amp * seasonal_phase) + (trend * (18 - m_offset)) + rng.gauss(0, max(0.5, base_m * 0.12)),
                    )
                    month_qty = int(round(expected_month_qty))
                    if month_qty <= 0:
                        continue

                    # Split monthly demand into 1..4 realistic maintenance work order events
                    n_events = 1 if month_qty <= 3 else min(4, max(2, month_qty // 5))
                    remaining = month_qty
                    for ev in range(n_events):
                        if ev == n_events - 1:
                            q = remaining
                        else:
                            q = max(1, min(remaining - (n_events - ev - 1), rng.randint(1, max(1, remaining // 2))))
                        remaining -= q
                        day = rng.randint(1, 27)
                        c_date = datetime.date(y, m, day)
                        machines = [x.strip() for x in part.compatible_machine.split("..")]
                        mach_id = machines[0]
                        records.append(
                            ConsumptionRecord(
                                record_id=f"CSM-{rec_counter:06d}",
                                spare_part=part,
                                consumption_date=c_date,
                                quantity_consumed=q,
                                machine_id=mach_id,
                                department=rng.choice(depts),
                                maintenance_type=rng.choice(mtypes),
                                recorded_by=staff_user,
                                notes="Plant maintenance work order log",
                            )
                        )
                        rec_counter += 1
            ConsumptionRecord.objects.bulk_create(records, batch_size=500)
            self.stdout.write(f"  Created {len(records)} historical consumption records across 18 months.")

        # 7. Purchase Orders (historical received + active open)
        if PurchaseOrder.objects.count() == 0:
            base_date = timezone.localdate()
            # 8 historical completed POs for real Supplier Delivery Performance
            for idx in range(1, 9):
                part = parts[idx % len(parts)]
                sup = part.supplier
                o_date = base_date - datetime.timedelta(days=25 * idx)
                exp_date = o_date + datetime.timedelta(days=sup.avg_lead_time_days)
                # 6 on-time, 2 slightly delayed for realistic ~75-88% SLA
                delay = -1 if idx not in (3, 7) else 3
                act_date = exp_date + datetime.timedelta(days=delay)
                po = PurchaseOrder.objects.create(
                    po_number=f"PO-2026-{idx:04d}",
                    supplier=sup,
                    warehouse=part.warehouse,
                    status=PurchaseOrder.Status.RECEIVED,
                    order_date=o_date,
                    expected_delivery_date=exp_date,
                    actual_delivery_date=act_date,
                    created_by=manager_user,
                    approved_by=admin_user,
                    notes="Scheduled stock replenishment",
                )
                PurchaseOrderItem.objects.create(
                    purchase_order=po,
                    spare_part=part,
                    quantity_ordered=20,
                    quantity_received=20,
                    unit_cost=part.unit_price,
                )

            # 2 active open POs
            for idx, part in [(9, parts[0]), (10, parts[5])]:
                o_date = base_date - datetime.timedelta(days=3)
                po = PurchaseOrder.objects.create(
                    po_number=f"PO-2026-{idx:04d}",
                    supplier=part.supplier,
                    warehouse=part.warehouse,
                    status=PurchaseOrder.Status.ORDERED if idx == 9 else PurchaseOrder.Status.PENDING,
                    order_date=o_date,
                    expected_delivery_date=o_date + datetime.timedelta(days=part.supplier.avg_lead_time_days),
                    created_by=manager_user,
                    notes="Urgent replenishment based on ML forecast",
                )
                PurchaseOrderItem.objects.create(
                    purchase_order=po,
                    spare_part=part,
                    quantity_ordered=25 if idx == 9 else 10,
                    quantity_received=0,
                    unit_cost=part.unit_price,
                )

        # 8. Maintenance Spare Part Requests
        if SparePartRequest.objects.count() == 0:
            SparePartRequest.objects.create(
                request_number="REQ-2026-0001",
                spare_part=parts[0],
                quantity_requested=4,
                machine_id="CNC-MILL-02",
                department="CNC Machining",
                maintenance_type="PREVENTIVE",
                urgency=SparePartRequest.Urgency.NORMAL,
                reason="Quarterly spindle housing bearing service",
                status=SparePartRequest.Status.PENDING,
                requested_by=staff_user,
            )
            SparePartRequest.objects.create(
                request_number="REQ-2026-0002",
                spare_part=parts[3],
                quantity_requested=1,
                machine_id="INJ-MOLD-02",
                department="Hydraulic Press Line",
                maintenance_type="BREAKDOWN",
                urgency=SparePartRequest.Urgency.EMERGENCY,
                reason="Solenoid coil burnout halting press cycle",
                status=SparePartRequest.Status.PENDING,
                requested_by=staff_user,
            )
            SparePartRequest.objects.create(
                request_number="REQ-2026-0003",
                spare_part=parts[6],
                quantity_requested=3,
                machine_id="CONVEYOR-A3",
                department="Assembly & Packaging",
                maintenance_type="CORRECTIVE",
                urgency=SparePartRequest.Urgency.URGENT,
                reason="Intermittent sensor false triggers on palletizer",
                status=SparePartRequest.Status.APPROVED,
                requested_by=staff_user,
                reviewed_by=manager_user,
                reviewed_at=timezone.now(),
            )

        # 9. Initial ML Batch Forecast Run
        if ForecastRun.objects.count() == 0:
            run = run_batch_forecast(
                algorithm=ForecastRun.Algorithm.BEST_AUTO,
                horizon_days=30,
                user=admin_user,
                notes="Initial baseline ML forecasting & optimization run",
            )
            self.stdout.write(
                f"  Completed ML Forecast Run #{run.id}: {run.parts_processed} parts, avg accuracy {run.avg_accuracy_pct}%."
            )

        self.stdout.write(self.style.SUCCESS("SparePartsIQ seed_data completed successfully!"))
