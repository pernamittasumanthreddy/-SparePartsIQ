# Testing Strategy

SparePartsIQ uses `pytest` and `pytest-django` configured via `pytest.ini`.

- Shared fixtures (`admin_user`, `manager_user`, `staff_user`, `sample_catalog`) live in `tests/conftest.py`.
- Run the full suite with `pytest` or target a single module with `pytest tests/test_api.py`.

---
*Maintained as part of SparePartsIQ documentation.*
