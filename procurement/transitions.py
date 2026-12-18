"""Explicit state-machine transition map for PurchaseOrder statuses."""
from procurement.models import PurchaseOrder

ALLOWED_PO_TRANSITIONS: dict[str, set[str]] = {
    PurchaseOrder.Status.DRAFT: {PurchaseOrder.Status.PENDING, PurchaseOrder.Status.APPROVED, PurchaseOrder.Status.CANCELLED},
    PurchaseOrder.Status.PENDING: {PurchaseOrder.Status.APPROVED, PurchaseOrder.Status.ORDERED, PurchaseOrder.Status.CANCELLED},
    PurchaseOrder.Status.APPROVED: {PurchaseOrder.Status.ORDERED, PurchaseOrder.Status.RECEIVED, PurchaseOrder.Status.CANCELLED},
    PurchaseOrder.Status.ORDERED: {PurchaseOrder.Status.PARTIALLY_RECEIVED, PurchaseOrder.Status.RECEIVED, PurchaseOrder.Status.CANCELLED},
    PurchaseOrder.Status.PARTIALLY_RECEIVED: {PurchaseOrder.Status.RECEIVED, PurchaseOrder.Status.CANCELLED},
    PurchaseOrder.Status.RECEIVED: set(),
    PurchaseOrder.Status.CANCELLED: set(),
}


def can_transition_po(current_status: str, target_status: str) -> bool:
    """Return True if transitioning a PO from current_status to target_status is permitted."""
    return target_status in ALLOWED_PO_TRANSITIONS.get(current_status, set())
