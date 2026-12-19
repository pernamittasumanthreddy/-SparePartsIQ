"""Cycle-count quick stock adjustment view for Managers and Admins."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect

from accounts.decorators import role_required
from accounts.models import AuditLog, User
from .models import SparePart, StockMovement


@login_required
@role_required(User.Role.ADMIN, User.Role.MANAGER)
def part_quick_adjust_view(request, pk):
    """Apply an explicit cycle-count stock delta and log StockMovement + AuditLog."""
    part = get_object_or_404(SparePart, pk=pk)
    if request.method == "POST":
        try:
            delta = int(request.POST.get("delta", 0))
        except ValueError:
            messages.error(request, "Invalid adjustment quantity.")
            return redirect("inventory:part_detail", pk=part.pk)

        reason = request.POST.get("reason", "Cycle count adjustment").strip()[:255]
        if delta == 0:
            messages.info(request, "No stock adjustment applied (delta was 0).")
            return redirect("inventory:part_detail", pk=part.pk)

        new_stock = part.current_stock + delta
        if new_stock < 0:
            messages.error(
                request,
                f"Adjustment rejected: cannot reduce {part.part_id} stock below zero.",
            )
            return redirect("inventory:part_detail", pk=part.pk)

        with transaction.atomic():
            part.current_stock = new_stock
            part.save(update_fields=["current_stock", "updated_at"])
            StockMovement.objects.create(
                spare_part=part,
                movement_type=StockMovement.MovementType.ADJUSTMENT,
                quantity_change=delta,
                balance_after=new_stock,
                reference="CYCLE-COUNT",
                notes=reason,
                created_by=request.user,
            )
            AuditLog.objects.create(
                user=request.user,
                action="STOCK_ADJUSTED",
                module="Inventory",
                object_repr=part.part_id,
                details=f"Delta={delta:+d}, New Balance={new_stock}, Reason={reason}",
            )
        messages.success(request, f"Adjusted {part.part_id} stock by {delta:+d} (Balance: {new_stock}).")
    return redirect("inventory:part_detail", pk=part.pk)
