"""Forms for Purchase Orders and Maintenance Spare Part Requests."""
from django import forms
from inventory.models import SparePart
from .models import PurchaseOrder, SparePartRequest


def _apply_bootstrap(form):
    for field in form.fields.values():
        if isinstance(field.widget, forms.CheckboxInput):
            field.widget.attrs["class"] = "form-check-input"
        elif isinstance(field.widget, forms.Select):
            field.widget.attrs["class"] = "form-select"
        else:
            field.widget.attrs["class"] = "form-control"


class PurchaseOrderCreateForm(forms.ModelForm):
    spare_part = forms.ModelChoiceField(
        queryset=SparePart.objects.select_related("supplier", "category").all(),
        label="Spare Part",
    )
    quantity_ordered = forms.IntegerField(min_value=1, initial=10, label="Order Quantity")
    unit_cost = forms.DecimalField(
        min_value=0.01, max_digits=12, decimal_places=2, required=False,
        help_text="Leave blank to use the spare part's catalog unit price.",
    )

    class Meta:
        model = PurchaseOrder
        fields = ["supplier", "warehouse", "order_date", "expected_delivery_date", "notes"]
        widgets = {
            "order_date": forms.DateInput(attrs={"type": "date"}),
            "expected_delivery_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap(self)


class SparePartRequestForm(forms.ModelForm):
    class Meta:
        model = SparePartRequest
        fields = [
            "spare_part",
            "quantity_requested",
            "machine_id",
            "department",
            "maintenance_type",
            "urgency",
            "reason",
        ]
        widgets = {
            "reason": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from inventory.models import ConsumptionRecord
        self.fields["maintenance_type"] = forms.ChoiceField(
            choices=ConsumptionRecord.MaintenanceType.choices,
            initial=ConsumptionRecord.MaintenanceType.CORRECTIVE,
        )
        _apply_bootstrap(self)
