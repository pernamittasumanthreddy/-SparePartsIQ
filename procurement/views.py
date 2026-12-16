"""Views for Purchase Orders and Maintenance Spare Part Requests."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import role_required
from accounts.models import AuditLog, User
from inventory.models import ConsumptionRecord, SparePart, StockMovement
from .forms import PurchaseOrderCreateForm, SparePartRequestForm
from .models import PurchaseOrder, PurchaseOrderItem, SparePartRequest


@login_required
@role_required(User.Role.ADMIN, User.Role.MANAGER)
def po_list_view(request):
    status_filter = request.GET.get("status", "")
    pos = PurchaseOrder.objects.select_related("supplier", "warehouse", "created_by").prefetch_related("items__spare_part")
    if status_filter:
        pos = pos.filter(status=status_filter)
    return render(
        request,
        "procurement/po_list.html",
        {
            "purchase_orders": pos,
            "status_filter": status_filter,
            "status_choices": PurchaseOrder.Status.choices,
        },
    )


@login_required
@role_required(User.Role.ADMIN, User.Role.MANAGER)
def po_create_view(request):
    initial = {}
    part_pk = request.GET.get("part")
    qty = request.GET.get("qty")
    if part_pk:
        part = SparePart.objects.filter(pk=part_pk).first()
        if part:
            initial["spare_part"] = part.pk
            if part.supplier_id:
                initial["supplier"] = part.supplier_id
            if part.warehouse_id:
                initial["warehouse"] = part.warehouse_id
            initial["unit_cost"] = part.unit_price
    if qty:
        try:
            initial["quantity_ordered"] = max(1, int(qty))
        except ValueError:
            pass

    if request.method == "POST":
        form = PurchaseOrderCreateForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                po = form.save(commit=False)
                po.created_by = request.user
                po.status = PurchaseOrder.Status.PENDING
                po.save()
                part = form.cleaned_data["spare_part"]
                unit_cost = form.cleaned_data.get("unit_cost") or part.unit_price
                PurchaseOrderItem.objects.create(
                    purchase_order=po,
                    spare_part=part,
                    quantity_ordered=form.cleaned_data["quantity_ordered"],
                    unit_cost=unit_cost,
                )
                AuditLog.objects.create(
                    user=request.user,
                    action="PO_CREATED",
                    module="Procurement",
                    object_repr=po.po_number,
                    details=f"Part={part.part_id}, Qty={form.cleaned_data['quantity_ordered']}",
                )
            messages.success(request, f"Purchase Order {po.po_number} created.")
            return redirect("procurement:po_detail", pk=po.pk)
    else:
        form = PurchaseOrderCreateForm(initial=initial)

    return render(request, "procurement/po_form.html", {"form": form})


@login_required
@role_required(User.Role.ADMIN, User.Role.MANAGER)
def po_detail_view(request, pk):
    po = get_object_or_404(
        PurchaseOrder.objects.select_related("supplier", "warehouse", "created_by", "approved_by")
        .prefetch_related("items__spare_part"),
        pk=pk,
    )
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "approve" and po.status in [PurchaseOrder.Status.DRAFT, PurchaseOrder.Status.PENDING]:
            po.status = PurchaseOrder.Status.APPROVED
            po.approved_by = request.user
            po.save(update_fields=["status", "approved_by", "updated_at"])
            messages.success(request, f"{po.po_number} approved.")
        elif action == "order" and po.status in [PurchaseOrder.Status.PENDING, PurchaseOrder.Status.APPROVED]:
            po.status = PurchaseOrder.Status.ORDERED
            po.save(update_fields=["status", "updated_at"])
            messages.success(request, f"{po.po_number} marked as Ordered / In Transit.")
        elif action == "receive" and po.status not in [PurchaseOrder.Status.RECEIVED, PurchaseOrder.Status.CANCELLED]:
            with transaction.atomic():
                po.status = PurchaseOrder.Status.RECEIVED
                po.actual_delivery_date = timezone.localdate()
                po.save(update_fields=["status", "actual_delivery_date", "updated_at"])
                for item in po.items.select_related("spare_part"):
                    qty_to_add = max(0, item.quantity_ordered - item.quantity_received)
                    if qty_to_add > 0:
                        item.quantity_received = item.quantity_ordered
                        item.save(update_fields=["quantity_received"])
                        part = item.spare_part
                        part.current_stock += qty_to_add
                        part.save(update_fields=["current_stock", "updated_at"])
                        StockMovement.objects.create(
                            spare_part=part,
                            movement_type=StockMovement.MovementType.PO_RECEIPT,
                            quantity_change=qty_to_add,
                            balance_after=part.current_stock,
                            reference=po.po_number,
                            notes=f"Received from {po.supplier.name}",
                            created_by=request.user,
                        )
                AuditLog.objects.create(
                    user=request.user,
                    action="PO_RECEIVED",
                    module="Procurement",
                    object_repr=po.po_number,
                    details=f"Stock replenished from {po.supplier.name}",
                )
            messages.success(request, f"{po.po_number} received and warehouse stock updated!")
        elif action == "cancel" and po.status not in [PurchaseOrder.Status.RECEIVED, PurchaseOrder.Status.CANCELLED]:
            po.status = PurchaseOrder.Status.CANCELLED
            po.save(update_fields=["status", "updated_at"])
            messages.warning(request, f"{po.po_number} cancelled.")
        return redirect("procurement:po_detail", pk=po.pk)

    return render(request, "procurement/po_detail.html", {"po": po})


# --- MAINTENANCE SPARE PART REQUESTS ---


@login_required
def request_list_view(request):
    status_filter = request.GET.get("status", "")
    qs = SparePartRequest.objects.select_related("spare_part", "requested_by", "reviewed_by")
    if request.user.is_staff_role and not request.user.can_manage_inventory:
        qs = qs.filter(requested_by=request.user)
    if status_filter:
        qs = qs.filter(status=status_filter)
    return render(
        request,
        "procurement/request_list.html",
        {
            "requests": qs,
            "status_filter": status_filter,
            "status_choices": SparePartRequest.Status.choices,
        },
    )


@login_required
def request_create_view(request):
    initial = {}
    if request.GET.get("part"):
        initial["spare_part"] = request.GET.get("part")
    if request.user.department:
        initial["department"] = request.user.department

    if request.method == "POST":
        form = SparePartRequestForm(request.POST)
        if form.is_valid():
            req = form.save(commit=False)
            req.requested_by = request.user
            req.save()
            AuditLog.objects.create(
                user=request.user,
                action="PART_REQUEST_SUBMITTED",
                module="Maintenance",
                object_repr=req.request_number,
                details=f"{req.spare_part.part_id} x{req.quantity_requested} ({req.urgency})",
            )
            messages.success(request, f"Spare part request {req.request_number} submitted.")
            return redirect("procurement:request_list")
    else:
        form = SparePartRequestForm(initial=initial)
    return render(request, "procurement/request_form.html", {"form": form})


@login_required
@role_required(User.Role.ADMIN, User.Role.MANAGER)
def request_action_view(request, pk):
    part_req = get_object_or_404(SparePartRequest.objects.select_related("spare_part"), pk=pk)
    if request.method == "POST":
        action = request.POST.get("action")
        notes = request.POST.get("review_notes", "")[:255]
        if action == "approve" and part_req.status == SparePartRequest.Status.PENDING:
            part_req.status = SparePartRequest.Status.APPROVED
            part_req.reviewed_by = request.user
            part_req.reviewed_at = timezone.now()
            part_req.review_notes = notes
            part_req.save()
            messages.success(request, f"Request {part_req.request_number} approved.")
        elif action == "issue" and part_req.status in [
            SparePartRequest.Status.PENDING,
            SparePartRequest.Status.APPROVED,
        ]:
            part = part_req.spare_part
            if part.current_stock < part_req.quantity_requested:
                messages.error(
                    request,
                    f"Insufficient stock for {part.part_id}: available {part.current_stock}, requested {part_req.quantity_requested}.",
                )
                return redirect("procurement:request_list")
            with transaction.atomic():
                part.current_stock -= part_req.quantity_requested
                part.save(update_fields=["current_stock", "updated_at"])
                StockMovement.objects.create(
                    spare_part=part,
                    movement_type=StockMovement.MovementType.CONSUMPTION,
                    quantity_change=-part_req.quantity_requested,
                    balance_after=part.current_stock,
                    reference=part_req.request_number,
                    notes=f"Issued to {part_req.requested_by.username} ({part_req.machine_id})",
                    created_by=request.user,
                )
                ConsumptionRecord.objects.create(
                    spare_part=part,
                    consumption_date=timezone.localdate(),
                    quantity_consumed=part_req.quantity_requested,
                    machine_id=part_req.machine_id,
                    department=part_req.department,
                    maintenance_type=part_req.maintenance_type,
                    recorded_by=part_req.requested_by,
                    notes=f"Auto-logged from {part_req.request_number}",
                )
                part_req.status = SparePartRequest.Status.ISSUED
                part_req.reviewed_by = request.user
                part_req.reviewed_at = timezone.now()
                part_req.review_notes = notes
                part_req.save()
            messages.success(
                request,
                f"Request {part_req.request_number} issued. Stock updated & consumption logged.",
            )
        elif action == "reject" and part_req.status in [
            SparePartRequest.Status.PENDING,
            SparePartRequest.Status.APPROVED,
        ]:
            part_req.status = SparePartRequest.Status.REJECTED
            part_req.reviewed_by = request.user
            part_req.reviewed_at = timezone.now()
            part_req.review_notes = notes
            part_req.save()
            messages.warning(request, f"Request {part_req.request_number} rejected.")
    return redirect("procurement:request_list")
