from django.urls import path
from . import views

app_name = "forecasting"

urlpatterns = [
    path("", views.forecast_center_view, name="forecast_center"),
    path("part/<int:part_pk>/", views.part_forecast_detail_view, name="part_forecast_detail"),
    path("optimization/", views.optimization_list_view, name="optimization_list"),
]
