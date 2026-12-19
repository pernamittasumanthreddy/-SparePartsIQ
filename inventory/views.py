"""Views for Spare Parts CRUD, Warehouses, Suppliers, Categories, and Historical Consumption."""
import csv
import json
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F, Q, Sum
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import role_required
from accounts.models import AuditLog, User
from .forms import (
    CategoryForm,
    ConsumptionImportForm,
    ConsumptionRecordForm,
    SparePartForm,
    SupplierForm,
    WarehouseForm,
)
from .models import Category, ConsumptionRecord, SparePart, StockMovement, Supplier, Warehouse
from .services import export_parts_csv, generate_sample_consumption_csv, import_consumption_file


@login_required
def part_list_view(request):
    q = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "")
    status_filter = request.GET.get("status", "")
    criticality = request.GET.get("criticality", "")

    qs = SparePart.objects.select_related("category", "supplier", "warehouse").all()
    if q:
        qs = qs.filter(
            Q(part_name__icontains=q)
            | Q(part_number__icontains=q)
            | Q(part_id__icontains=q)
            | Q(compatible_machine__icontains=q)
            | Q(manufacturer__icontains=q)
        )
    if category_id:
        qs = qs.filter(category_id=category_id)
    if criticality:
        qs = qs.filter(criticality_level=criticality)
    if status_filter == "OUT_OF_STOCK":
        qs = qs.filter(current_stock__lte=0)
    elif status_filter == "LOW_STOCK":
        qs = qs.filter(current_stock__gt=0, current_stock__lte=F("minimum_stock"))
    elif status_filter == "OVERSTOCK":
        qs = qs.filter(current_stock__gt=F("maximum_stock"))
    elif status_filter == "OPTIMAL":
        qs = qs.filter(current_stock__gt=F("minimum_stock"), current_stock__lte=F("maximum_stock"))

    if request.GET.get("export") == "csv":
        return export_parts_csv(qs)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "inventory/part_list.html",
        {
            "page_obj": page_obj,
            "categories": Category.objects.all(),
            "q": q,
            "category_id": category_id,
            "status_filter": status_filter,
            "criticality": criticality,
            "criticality_choices": SparePart.Criticality.choices,
        },
    )


@login_required
def part_detail_view(request, pk):
    part = get_object_or_404(
        SparePart.objects.select_related("category", "supplier", "warehouse"), pk=pk
    )
    if request.GET.get("export") == "movements_csv":
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="{part.part_id}_stock_movements.csv"'
        writer = csv.writer(response)
        writer.writerow(["Timestamp", "Part ID", "Movement Type", "Qty Change", "Balance After", "Reference", "Notes", "User"])
        for m in part.stock_movements.select_related("created_by").all():
            writer.writerow([
                m.created_at.isoformat(),
                part.part_id,
                m.get_movement_type_display(),
                m.quantity_change,
                m.balance_after,
                m.reference,
                m.notes,
                m.created_by.username if m.created_by else "system",
            ])
        return response

    movements = part.stock_movements.select_related("created_by")[:30]
    consumptions = part.consumption_records.select_related("recorded_by")[:25]
    active_forecast = part.active_forecast

    # Monthly consumption history for Chart.js
    monthly_qs = (
        part.consumption_records.annotate(month=TruncMonth("consumption_date"))
        .values("month")
        .annotate(total=Sum("quantity_consumed"))
        .order_by("month")
    )
    chart_labels = [row["month"].strftime("%b %Y") for row in monthly_qs]
    chart_values = [int(row["total"]) for row in monthly_qs]

    return render(
        request,
        "inventory/part_detail.html",
        {
            "part": part,
            "movements": movements,
            "consumptions": consumptions,
            "active_forecast": active_forecast,
            "chart_labels_json": json.dumps(chart_labels),
            "chart_values_json": json.dumps(chart_values),
        },
    )


@login_required
@role_required(User.Role.ADMIN, User.Role.MANAGER)
def part_create_view(request):
    if request.method == "POST":
        form = SparePartForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                part = form.save()
                if part.current_stock > 0:
                    StockMovement.objects.create(
                        spare_part=part,
                        movement_type=StockMovement.MovementType.INITIAL,
                        quantity_change=part.current_stock,
                        balance_after=part.current_stock,
                        reference="INIT",
                        notes="Initial catalog stock entry",
                        created_by=request.user,
                    )
                AuditLog.objects.create(
                    user=request.user,
                    action="PART_CREATED",
                    module="Inventory",
                    object_repr=f"{part.part_id} ({part.part_name})",
                )
            messages.success(request, f"Spare part '{part.part_name}' added to catalog.")
            return redirect("inventory:part_detail", pk=part.pk)
    else:
        form = SparePartForm()
    return render(request, "inventory/part_form.html", {"form": form, "is_edit": False})


@login_required
@role_required(User.Role.ADMIN, User.Role.MANAGER)
def part_edit_view(request, pk):
    part = get_object_or_404(SparePart, pk=pk)
    old_stock = part.current_stock
    if request.method == "POST":
        form = SparePartForm(request.POST, instance=part)
        if form.is_valid():
            with transaction.atomic():
                updated = form.save()
                diff = updated.current_stock - old_stock
                if diff != 0:
                    StockMovement.objects.create(
                        spare_part=updated,
                        movement_type=StockMovement.MovementType.ADJUSTMENT,
                        quantity_change=diff,
                        balance_after=updated.current_stock,
                        reference="MANUAL-EDIT",
                        notes="Stock adjusted via catalog edit",
                        created_by=request.user,
                    )
                AuditLog.objects.create(
                    user=request.user,
                    action="PART_UPDATED",
                    module="Inventory",
                    object_repr=f"{updated.part_id} ({updated.part_name})",
                )
            messages.success(request, f"Spare part '{updated.part_name}' updated.")
            return redirect("inventory:part_detail", pk=updated.pk)
    else:
        form = SparePartForm(instance=part)
    return render(
        request, "inventory/part_form.html", {"form": form, "is_edit": True, "part": part}
    )


@login_required
@role_required(User.Role.ADMIN, User.Role.MANAGER)
def part_delete_view(request, pk):
    part = get_object_or_404(SparePart, pk=pk)
    safeguard_reasons = part.delete_safeguard_reasons()
    if request.method == "POST":
        force_confirm = request.POST.get("force_confirm") == "yes"
        if safeguard_reasons and not (force_confirm and request.user.is_admin_role):
            messages.error(
                request,
                "Deletion blocked by inventory safeguards. Resolve active orders/stock first.",
            )
            return redirect("inventory:part_detail", pk=part.pk)
        part_label = f"{part.part_id} ({part.part_name})"
        part.delete()
        AuditLog.objects.create(
            user=request.user,
            action="PART_DELETED",
            module="Inventory",
            object_repr=part_label,
        )
        messages.success(request, f"Spare part '{part_label}' deleted.")
        return redirect("inventory:part_list")

    return render(
        request,
        "inventory/part_confirm_delete.html",
        {"part": part, "safeguard_reasons": safeguard_reasons},
    )


# --- MODULE 3: HISTORICAL CONSUMPTION MANAGEMENT ---


@login_required
def consumption_list_view(request):
    q = request.GET.get("q", "").strip()
    mtype = request.GET.get("maintenance_type", "")
    qs = ConsumptionRecord.objects.select_related("spare_part", "recorded_by").all()
    if q:
        qs = qs.filter(
            Q(spare_part__part_id__icontains=q)
            | Q(spare_part__part_name__icontains=q)
            | Q(machine_id__icontains=q)
            | Q(department__icontains=q)
        )
    if mtype:
        qs = qs.filter(maintenance_type=mtype)

    # Monthly plant-wide consumption trend for Chart.js
    monthly_qs = (
        qs.annotate(month=TruncMonth("consumption_date"))
        .values("month")
        .annotate(total=Sum("quantity_consumed"))
        .order_by("month")
    )
    trend_labels = [r["month"].strftime("%b %Y") for r in monthly_qs][-18:]
    trend_values = [int(r["total"]) for r in monthly_qs][-18:]

    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "inventory/consumption_list.html",
        {
            "page_obj": page_obj,
            "q": q,
            "mtype": mtype,
            "maintenance_choices": ConsumptionRecord.MaintenanceType.choices,
            "trend_labels_json": json.dumps(trend_labels),
            "trend_values_json": json.dumps(trend_values),
        },
    )


@login_required
def consumption_create_view(request):
    """Any authenticated role (including Maintenance Staff) can report consumption."""
    initial = {}
    if request.GET.get("part"):
        initial["spare_part"] = request.GET.get("part")
    if request.method == "POST":
        form = ConsumptionRecordForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                rec = form.save(commit=False)
                rec.recorded_by = request.user
                rec.save()
                if form.cleaned_data.get("deduct_stock"):
                    part = rec.spare_part
                    new_stock = max(0, part.current_stock - rec.quantity_consumed)
                    actual_deduct = part.current_stock - new_stock
                    part.current_stock = new_stock
                    part.save(update_fields=["current_stock", "updated_at"])
                    if actual_deduct > 0:
                        StockMovement.objects.create(
                            spare_part=part,
                            movement_type=StockMovement.MovementType.CONSUMPTION,
                            quantity_change=-actual_deduct,
                            balance_after=new_stock,
                            reference=rec.record_id,
                            notes=f"{rec.machine_id} ({rec.get_maintenance_type_display()})",
                            created_by=request.user,
                        )
            messages.success(request, f"Consumption record {rec.record_id} logged successfully.")
            return redirect("inventory:consumption_list")
    else:
        form = ConsumptionRecordForm(initial=initial)
    return render(request, "inventory/consumption_form.html", {"form": form})


@login_required
@role_required(User.Role.ADMIN, User.Role.MANAGER)
def consumption_import_view(request):
    report = None
    if request.method == "POST":
        form = ConsumptionImportForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                report = import_consumption_file(
                    form.cleaned_data["file"],
                    user=request.user,
                    skip_duplicates=form.cleaned_data["skip_duplicates"],
                    missing_value_strategy=form.cleaned_data["missing_value_strategy"],
                )
                AuditLog.objects.create(
                    user=request.user,
                    action="CONSUMPTION_IMPORTED",
                    module="Consumption",
                    object_repr=form.cleaned_data["file"].name,
                    details=f"Imported={report['imported_count']}, Duplicates={report['duplicate_count']}, Errors={report['error_count']}",
                )
                messages.success(
                    request,
                    f"Import finished: {report['imported_count']} records imported, "
                    f"{report['duplicate_count']} duplicates skipped, {report['error_count']} errors.",
                )
            except Exception as exc:
                messages.error(request, f"Import failed: {exc}")
    else:
        form = ConsumptionImportForm()
    return render(request, "inventory/consumption_import.html", {"form": form, "report": report})


@login_required
def download_consumption_template_view(request):
    return generate_sample_consumption_csv()


# --- WAREHOUSES, SUPPLIERS, CATEGORIES ---


@login_required
def warehouse_list_view(request):
    warehouses = Warehouse.objects.all()
    return render(request, "inventory/warehouse_list.html", {"warehouses": warehouses})


@login_required
@role_required(User.Role.ADMIN)
def warehouse_create_view(request):
    if request.method == "POST":
        form = WarehouseForm(request.POST)
        if form.is_valid():
            wh = form.save()
            messages.success(request, f"Warehouse '{wh.name}' created.")
            return redirect("inventory:warehouse_list")
    else:
        form = WarehouseForm()
    return render(request, "inventory/warehouse_form.html", {"form": form, "is_edit": False})


@login_required
@role_required(User.Role.ADMIN)
def warehouse_edit_view(request, pk):
    wh = get_object_or_404(Warehouse, pk=pk)
    if request.method == "POST":
        form = WarehouseForm(request.POST, instance=wh)
        if form.is_valid():
            form.save()
            messages.success(request, f"Warehouse '{wh.name}' updated.")
            return redirect("inventory:warehouse_list")
    else:
        form = WarehouseForm(instance=wh)
    return render(request, "inventory/warehouse_form.html", {"form": form, "is_edit": True})


@login_required
def supplier_list_view(request):
    suppliers = Supplier.objects.all()
    supplier_rows = [
        {"supplier": s, "stats": s.delivery_stats, "part_count": s.spare_parts.count()}
        for s in suppliers
    ]
    return render(request, "inventory/supplier_list.html", {"supplier_rows": supplier_rows})


@login_required
@role_required(User.Role.ADMIN)
def supplier_create_view(request):
    if request.method == "POST":
        form = SupplierForm(request.POST)
        if form.is_valid():
            sup = form.save()
            messages.success(request, f"Supplier '{sup.name}' added.")
            return redirect("inventory:supplier_list")
    else:
        form = SupplierForm()
    return render(request, "inventory/supplier_form.html", {"form": form, "is_edit": False})


@login_required
@role_required(User.Role.ADMIN)
def supplier_edit_view(request, pk):
    sup = get_object_or_404(Supplier, pk=pk)
    if request.method == "POST":
        form = SupplierForm(request.POST, instance=sup)
        if form.is_valid():
            form.save()
            messages.success(request, f"Supplier '{sup.name}' updated.")
            return redirect("inventory:supplier_list")
    else:
        form = SupplierForm(instance=sup)
    return render(request, "inventory/supplier_form.html", {"form": form, "is_edit": True})


@login_required
@role_required(User.Role.ADMIN, User.Role.MANAGER)
def category_list_view(request):
    if request.method == "POST" and request.user.is_admin_role:
        form = CategoryForm(request.POST)
        if form.is_valid():
            cat = form.save()
            messages.success(request, f"Category '{cat.name}' created.")
            return redirect("inventory:category_list")
    else:
        form = CategoryForm()
    categories = Category.objects.all()
    return render(request, "inventory/category_list.html", {"categories": categories, "form": form})
