from django.urls import path
from . import metrics_views, views

app_name = "core"

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),
    path("dashboard/metrics.json", metrics_views.dashboard_metrics_json_view, name="dashboard_metrics_json"),
    path("analytics/", views.analytics_view, name="analytics"),
]
