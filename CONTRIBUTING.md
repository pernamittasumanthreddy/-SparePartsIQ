# Contributing to SparePartsIQ

Thank you for contributing to **SparePartsIQ**!

## Local Development Setup

```bash
python -m venv .venv
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

## Coding & Architecture Guidelines

1. **Zero External Paid AI APIs**: All forecasting models in `forecasting/engine.py` must run locally using Python (`scikit-learn`, `xgboost`, `statsmodels`/`scipy`, `pandas`, `numpy`).
2. **Role-Based Access Control**: Always protect sensitive views with `@role_required(...)` and DRF endpoints with `IsAdminRole` or `IsManagerOrAdmin`.
3. **Database Compatibility**: Keep ORM queries compatible with both SQLite (local development) and PostgreSQL (Docker/production).
4. **Testing**: Every feature or bugfix should include `pytest` coverage under `tests/`. Run the full suite before opening a PR:

```bash
python manage.py check
pytest
```

## Branch & Pull Request Convention

- `feat/<short-name>`: New functional capabilities
- `fix/<short-name>`: Bug fixes
- `test/<short-name>`: Automated test additions
- `docs/<short-name>`: Documentation updates
- `ci/<short-name>` / `chore/<short-name>`: Tooling and configuration
