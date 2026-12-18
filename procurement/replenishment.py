"""Service to convert active ML reorder recommendations into draft Purchase Orders."""
from collections import defaultdict
from django.db import transaction
from forecasting.models import PartForecast
from procurement.models import PurchaseOrder, PurchaseOrderItem


@transaction.atomic
def build_draft_pos_from_forecasts(user=None) -> list[PurchaseOrder]:
    """Group active PartForecast items with recommended_order_qty > 0 by supplier into DRAFT POs."""
    forecasts = (
        PartForecast.objects.filter(is_active=True, recommended_order_qty__gt=0)
        .select_related("spare_part", "spare_part__supplier", "spare_part__warehouse")
    )
    by_supplier = defaultdict(list)
    for pf in forecasts:
        if pf.spare_part.supplier_id:
            by_supplier[pf.spare_part.supplier].append(pf)

    created: list[PurchaseOrder] = []
    for supplier, items in by_supplier.items():
        wh = items[0].spare_part.warehouse
        po = PurchaseOrder.objects.create(
            supplier=supplier,
            warehouse=wh,
            status=PurchaseOrder.Status.DRAFT,
            created_by=user,
            notes="Auto-generated from active ML reorder recommendations",
        )
        for pf in items:
            PurchaseOrderItem.objects.create(
                purchase_order=po,
                spare_part=pf.spare_part,
                quantity_ordered=pf.recommended_order_qty,
                unit_cost=pf.spare_part.unit_price,
            )
        created.append(po)
    return created
