"""DRF Serializers for SparePartsIQ REST API."""
from rest_framework import serializers
from forecasting.models import ForecastRun, PartForecast
from inventory.models import Category, ConsumptionRecord, SparePart, Supplier, Warehouse
from procurement.models import PurchaseOrder, PurchaseOrderItem, SparePartRequest


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "code", "name", "description"]


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = ["id", "code", "name", "location", "manager_name", "capacity_units", "is_active"]


class SupplierSerializer(serializers.ModelSerializer):
    delivery_stats = serializers.ReadOnlyField()

    class Meta:
        model = Supplier
        fields = [
            "id", "code", "name", "contact_person", "email", "phone",
            "avg_lead_time_days", "rating", "is_active", "delivery_stats",
        ]


class SparePartSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    supplier_name = serializers.CharField(source="supplier.name", read_only=True, default=None)
    stock_status = serializers.ReadOnlyField()
    stock_value = serializers.ReadOnlyField()

    class Meta:
        model = SparePart
        fields = [
            "id", "part_id", "part_name", "part_number", "category", "category_name",
            "description", "manufacturer", "compatible_machine",
            "current_stock", "minimum_stock", "maximum_stock", "unit_price",
            "stock_value", "stock_status", "storage_location", "warehouse",
            "supplier", "supplier_name", "average_lead_time", "criticality_level",
            "created_at", "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]


class ConsumptionRecordSerializer(serializers.ModelSerializer):
    part_code = serializers.CharField(source="spare_part.part_id", read_only=True)
    part_name = serializers.CharField(source="spare_part.part_name", read_only=True)

    class Meta:
        model = ConsumptionRecord
        fields = [
            "id", "record_id", "spare_part", "part_code", "part_name",
            "consumption_date", "quantity_consumed", "machine_id",
            "department", "maintenance_type", "notes", "created_at",
        ]
        read_only_fields = ["record_id", "created_at"]


class PartForecastSerializer(serializers.ModelSerializer):
    part_code = serializers.CharField(source="spare_part.part_id", read_only=True)
    part_name = serializers.CharField(source="spare_part.part_name", read_only=True)
    current_stock = serializers.IntegerField(source="spare_part.current_stock", read_only=True)

    class Meta:
        model = PartForecast
        fields = [
            "id", "forecast_run", "spare_part", "part_code", "part_name",
            "current_stock", "algorithm", "horizon_days", "predicted_demand",
            "predicted_daily_demand", "confidence_lower", "confidence_upper",
            "mae", "rmse", "mape", "r2_score", "forecast_accuracy_pct",
            "safety_stock", "reorder_point", "eoq", "recommended_order_qty",
            "days_of_supply", "shortage_risk", "movement_class", "abc_class",
            "is_active", "created_at",
        ]


class ForecastRunSerializer(serializers.ModelSerializer):
    class Meta:
        model = ForecastRun
        fields = [
            "id", "algorithm", "horizon_days", "parts_processed",
            "avg_accuracy_pct", "status", "notes", "created_at",
        ]


class PurchaseOrderItemSerializer(serializers.ModelSerializer):
    part_code = serializers.CharField(source="spare_part.part_id", read_only=True)

    class Meta:
        model = PurchaseOrderItem
        fields = ["id", "spare_part", "part_code", "quantity_ordered", "quantity_received", "unit_cost"]


class PurchaseOrderSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)
    items = PurchaseOrderItemSerializer(many=True, read_only=True)
    total_amount = serializers.ReadOnlyField()

    class Meta:
        model = PurchaseOrder
        fields = [
            "id", "po_number", "supplier", "supplier_name", "warehouse",
            "status", "order_date", "expected_delivery_date",
            "actual_delivery_date", "total_amount", "notes", "items",
        ]


class SparePartRequestSerializer(serializers.ModelSerializer):
    part_code = serializers.CharField(source="spare_part.part_id", read_only=True)
    requested_by_username = serializers.CharField(source="requested_by.username", read_only=True)

    class Meta:
        model = SparePartRequest
        fields = [
            "id", "request_number", "spare_part", "part_code",
            "quantity_requested", "machine_id", "department",
            "maintenance_type", "urgency", "reason", "status",
            "requested_by_username", "created_at",
        ]
        read_only_fields = ["request_number", "status", "created_at"]
