from django.urls import path
from . import request_export_views, views

app_name = "procurement"

urlpatterns = [
    path("purchase-orders/", views.po_list_view, name="po_list"),
    path("purchase-orders/new/", views.po_create_view, name="po_create"),
    path("purchase-orders/<int:pk>/", views.po_detail_view, name="po_detail"),
    path("requests/", views.request_list_view, name="request_list"),
    path("requests/export/", request_export_views.request_export_csv_view, name="request_export"),
    path("requests/new/", views.request_create_view, name="request_create"),
    path("requests/<int:pk>/action/", views.request_action_view, name="request_action"),
]
