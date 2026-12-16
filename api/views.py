"""DRF ViewSets and API endpoints for SparePartsIQ."""
from django.db.models import F
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsManagerOrAdmin
from forecasting.engine import evaluate_all_algorithms, run_batch_forecast
from forecasting.models import ForecastRun, PartForecast
from inventory.models import Category, ConsumptionRecord, SparePart, Supplier, Warehouse
from procurement.models import PurchaseOrder, SparePartRequest
from .serializers import (
    CategorySerializer,
    ConsumptionRecordSerializer,
    ForecastRunSerializer,
    PartForecastSerializer,
    PurchaseOrderSerializer,
    SparePartRequestSerializer,
    SparePartSerializer,
    SupplierSerializer,
    WarehouseSerializer,
)


class SparePartViewSet(viewsets.ModelViewSet):
    queryset = SparePart.objects.select_related("category", "supplier", "warehouse").all()
    serializer_class = SparePartSerializer
    filterset_fields = ["category", "criticality_level", "supplier", "warehouse"]
    search_fields = ["part_id", "part_name", "part_number", "compatible_machine"]
    ordering_fields = ["part_id", "current_stock", "unit_price", "created_at"]

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsManagerOrAdmin()]
        return [IsAuthenticated()]


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class WarehouseViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Warehouse.objects.all()
    serializer_class = WarehouseSerializer


class SupplierViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer


class ConsumptionRecordViewSet(viewsets.ModelViewSet):
    queryset = ConsumptionRecord.objects.select_related("spare_part").all()
    serializer_class = ConsumptionRecordSerializer
    filterset_fields = ["spare_part", "maintenance_type", "department"]
    search_fields = ["record_id", "machine_id", "spare_part__part_id", "spare_part__part_name"]

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)


class PartForecastViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PartForecast.objects.filter(is_active=True).select_related("spare_part")
    serializer_class = PartForecastSerializer
    filterset_fields = ["algorithm", "shortage_risk", "movement_class", "abc_class"]


class PurchaseOrderViewSet(viewsets.ModelViewSet):
    queryset = PurchaseOrder.objects.select_related("supplier", "warehouse").prefetch_related("items")
    serializer_class = PurchaseOrderSerializer
    permission_classes = [IsManagerOrAdmin]
    filterset_fields = ["status", "supplier"]


class SparePartRequestViewSet(viewsets.ModelViewSet):
    serializer_class = SparePartRequestSerializer
    filterset_fields = ["status", "urgency"]

    def get_queryset(self):
        qs = SparePartRequest.objects.select_related("spare_part", "requested_by")
        if self.request.user.is_staff_role and not self.request.user.can_manage_inventory:
            return qs.filter(requested_by=self.request.user)
        return qs

    def perform_create(self, serializer):
        serializer.save(requested_by=self.request.user)


@api_view(["POST"])
@permission_classes([IsManagerOrAdmin])
def api_run_forecast(request):
    """Trigger local ML batch forecasting run via REST API."""
    algorithm = request.data.get("algorithm", ForecastRun.Algorithm.BEST_AUTO)
    horizon_days = int(request.data.get("horizon_days", 30))
    part_ids = request.data.get("part_ids")
    run = run_batch_forecast(
        algorithm=algorithm,
        horizon_days=horizon_days,
        user=request.user,
        part_ids=part_ids,
        notes="API triggered ML run",
    )
    return Response(ForecastRunSerializer(run).data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def api_compare_algorithms(request, part_pk):
    """Compare all 5 ML algorithms on a single spare part."""
    part = SparePart.objects.filter(pk=part_pk).first()
    if not part:
        return Response({"detail": "Spare part not found."}, status=status.HTTP_404_NOT_FOUND)
    horizon_days = int(request.query_params.get("horizon_days", 30))
    comparison = evaluate_all_algorithms(part, horizon_days=horizon_days)
    return Response({"part_id": part.part_id, "part_name": part.part_name, "results": comparison})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def api_dashboard_summary(request):
    """Return real-time industrial KPIs as JSON."""
    parts = SparePart.objects.all()
    active_forecasts = PartForecast.objects.filter(is_active=True)
    return Response({
        "total_parts": parts.count(),
        "available_stock_units": sum(p.current_stock for p in parts),
        "low_stock_items": parts.filter(current_stock__gt=0, current_stock__lte=F("minimum_stock")).count(),
        "out_of_stock_items": parts.filter(current_stock__lte=0).count(),
        "predicted_30d_demand": round(sum(f.predicted_daily_demand * 30.0 for f in active_forecasts), 1),
        "pending_purchase_orders": PurchaseOrder.objects.filter(
            status__in=["DRAFT", "PENDING", "APPROVED", "ORDERED"]
        ).count(),
    })
