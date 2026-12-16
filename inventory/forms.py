"""Forms for Spare Parts, Warehouses, Suppliers, Categories, and Consumption."""
from django import forms
from .models import Category, ConsumptionRecord, SparePart, Supplier, Warehouse


def _apply_bootstrap(form):
    for field in form.fields.values():
        if isinstance(field.widget, forms.CheckboxInput):
            field.widget.attrs["class"] = "form-check-input"
        elif isinstance(field.widget, forms.Select):
            field.widget.attrs["class"] = "form-select"
        else:
            field.widget.attrs["class"] = "form-control"


class SparePartForm(forms.ModelForm):
    class Meta:
        model = SparePart
        fields = [
            "part_id",
            "part_name",
            "part_number",
            "category",
            "description",
            "manufacturer",
            "compatible_machine",
            "current_stock",
            "minimum_stock",
            "maximum_stock",
            "unit_price",
            "storage_location",
            "warehouse",
            "supplier",
            "average_lead_time",
            "criticality_level",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["part_id"].required = False
        self.fields["part_id"].help_text = "Leave blank to auto-generate (e.g. PRT-XXXXXX)."
        _apply_bootstrap(self)

    def clean(self):
        cleaned = super().clean()
        min_s = cleaned.get("minimum_stock")
        max_s = cleaned.get("maximum_stock")
        if min_s is not None and max_s is not None and max_s < min_s:
            self.add_error("maximum_stock", "Maximum stock must be greater than or equal to minimum stock.")
        return cleaned


class ConsumptionRecordForm(forms.ModelForm):
    deduct_stock = forms.BooleanField(
        required=False,
        initial=True,
        help_text="Automatically deduct consumed quantity from current spare part stock.",
    )

    class Meta:
        model = ConsumptionRecord
        fields = [
            "spare_part",
            "consumption_date",
            "quantity_consumed",
            "machine_id",
            "department",
            "maintenance_type",
            "notes",
        ]
        widgets = {
            "consumption_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap(self)


class ConsumptionImportForm(forms.Form):
    file = forms.FileField(
        label="CSV or Excel File (.csv, .xlsx)",
        help_text="Upload historical consumption dataset matching the downloadable template.",
    )
    skip_duplicates = forms.BooleanField(
        required=False,
        initial=True,
        label="Skip duplicate records (same part, date, machine, qty & maintenance type)",
    )
    missing_value_strategy = forms.ChoiceField(
        choices=[
            ("default", "Fill missing optional fields (Machine/Dept/Type) with defaults"),
            ("strict", "Reject rows with any missing values"),
        ],
        initial="default",
        label="Missing-Value Handling",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap(self)


class WarehouseForm(forms.ModelForm):
    class Meta:
        model = Warehouse
        fields = ["code", "name", "location", "manager_name", "capacity_units", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap(self)


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = [
            "code",
            "name",
            "contact_person",
            "email",
            "phone",
            "address",
            "avg_lead_time_days",
            "rating",
            "is_active",
        ]
        widgets = {"address": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap(self)


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["code", "name", "description"]
        widgets = {"description": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap(self)
