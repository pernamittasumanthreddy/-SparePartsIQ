"""Tests for StandardResultsPagination defaults and bounds."""
from api.pagination import StandardResultsPagination


def test_standard_results_pagination_defaults():
    p = StandardResultsPagination()
    assert p.page_size == 25
    assert p.page_size_query_param == "page_size"
    assert p.max_page_size == 200


def test_api_throttling_config_module_doc():
    """Verify helper module defines a module docstring."""
    import api.pagination as mod
    assert mod.__doc__ is not None and len(mod.__doc__.strip()) > 10
