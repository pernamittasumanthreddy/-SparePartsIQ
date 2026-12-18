"""Tests for PurchaseOrder transition rules."""
from procurement.models import PurchaseOrder
from procurement.transitions import can_transition_po


def test_po_state_transitions():
    assert can_transition_po(PurchaseOrder.Status.DRAFT, PurchaseOrder.Status.PENDING) is True
    assert can_transition_po(PurchaseOrder.Status.PENDING, PurchaseOrder.Status.APPROVED) is True
    assert can_transition_po(PurchaseOrder.Status.RECEIVED, PurchaseOrder.Status.ORDERED) is False
    assert can_transition_po(PurchaseOrder.Status.CANCELLED, PurchaseOrder.Status.APPROVED) is False
