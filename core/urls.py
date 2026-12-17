from django.urls import path
from . import export_views, views

app_name = "core"

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),
    path("analytics/", views.analytics_view, name="analytics"),
    path("analytics/suppliers/export/", export_views.supplier_scorecard_csv_view, name="supplier_scorecard_export"),
]
