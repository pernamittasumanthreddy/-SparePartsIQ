from django.urls import path
from . import views, warehouse_metrics

app_name = "inventory"

urlpatterns = [
    path("parts/", views.part_list_view, name="part_list"),
    path("parts/new/", views.part_create_view, name="part_create"),
    path("parts/<int:pk>/", views.part_detail_view, name="part_detail"),
    path("parts/<int:pk>/edit/", views.part_edit_view, name="part_edit"),
    path("parts/<int:pk>/delete/", views.part_delete_view, name="part_delete"),
    path("consumption/", views.consumption_list_view, name="consumption_list"),
    path("consumption/new/", views.consumption_create_view, name="consumption_create"),
    path("consumption/import/", views.consumption_import_view, name="consumption_import"),
    path("consumption/template/", views.download_consumption_template_view, name="consumption_template"),
    path("warehouses/", views.warehouse_list_view, name="warehouse_list"),
    path("warehouses/summary.json", warehouse_metrics.warehouse_summary_json_view, name="warehouse_summary_json"),
    path("warehouses/new/", views.warehouse_create_view, name="warehouse_create"),
    path("warehouses/<int:pk>/edit/", views.warehouse_edit_view, name="warehouse_edit"),
    path("suppliers/", views.supplier_list_view, name="supplier_list"),
    path("suppliers/new/", views.supplier_create_view, name="supplier_create"),
    path("suppliers/<int:pk>/edit/", views.supplier_edit_view, name="supplier_edit"),
    path("categories/", views.category_list_view, name="category_list"),
]
