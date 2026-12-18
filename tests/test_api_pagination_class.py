"""Tests for StandardResultsPagination defaults and bounds."""
from api.pagination import StandardResultsPagination


def test_standard_results_pagination_defaults():
    p = StandardResultsPagination()
    assert p.page_size == 25
    assert p.page_size_query_param == "page_size"
    assert p.max_page_size == 200
