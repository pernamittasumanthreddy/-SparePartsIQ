"""Custom DRF pagination classes for SparePartsIQ API endpoints."""
from rest_framework.pagination import PageNumberPagination


class StandardResultsPagination(PageNumberPagination):
    """Configurable page-number pagination with bounded page_size."""

    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 200
