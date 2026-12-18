"""Tests for PurchaseOrder transition rules."""
from procurement.models import PurchaseOrder
from procurement.transitions import can_transition_po


def test_po_state_transitions():
    assert can_transition_po(PurchaseOrder.Status.DRAFT, PurchaseOrder.Status.PENDING) is True
    assert can_transition_po(PurchaseOrder.Status.PENDING, PurchaseOrder.Status.APPROVED) is True
    assert can_transition_po(PurchaseOrder.Status.RECEIVED, PurchaseOrder.Status.ORDERED) is False
    assert can_transition_po(PurchaseOrder.Status.CANCELLED, PurchaseOrder.Status.APPROVED) is False


def test_procurement_po_validation_module_doc():
    """Verify helper module defines a module docstring."""
    import procurement.transitions as mod
    assert mod.__doc__ is not None and len(mod.__doc__.strip()) > 10
