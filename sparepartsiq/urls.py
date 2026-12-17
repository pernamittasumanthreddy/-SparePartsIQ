"""Root URL configuration for SparePartsIQ."""
from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static
from .health import healthz

urlpatterns = [
    path("healthz/", healthz, name="healthz"),
    path("django-admin/", admin.site.urls),
    path("", include("core.urls", namespace="core")),
    path("accounts/", include("accounts.urls", namespace="accounts")),
    path("inventory/", include("inventory.urls", namespace="inventory")),
    path("forecasting/", include("forecasting.urls", namespace="forecasting")),
    path("procurement/", include("procurement.urls", namespace="procurement")),
    path("api/v1/", include("api.urls", namespace="api")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
