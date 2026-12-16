from django.urls import include, path
from rest_framework.routers import DefaultRouter
from . import views

app_name = "api"

router = DefaultRouter()
router.register("parts", views.SparePartViewSet, basename="part")
router.register("categories", views.CategoryViewSet, basename="category")
router.register("warehouses", views.WarehouseViewSet, basename="warehouse")
router.register("suppliers", views.SupplierViewSet, basename="supplier")
router.register("consumption", views.ConsumptionRecordViewSet, basename="consumption")
router.register("forecasts", views.PartForecastViewSet, basename="forecast")
router.register("purchase-orders", views.PurchaseOrderViewSet, basename="purchase-order")
router.register("requests", views.SparePartRequestViewSet, basename="request")

urlpatterns = [
    path("forecasts/run/", views.api_run_forecast, name="run-forecast"),
    path("forecasts/compare/<int:part_pk>/", views.api_compare_algorithms, name="compare-algorithms"),
    path("dashboard-summary/", views.api_dashboard_summary, name="dashboard-summary"),
    path("", include(router.urls)),
]
