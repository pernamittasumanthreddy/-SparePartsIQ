# Asynchronous Forecasting with Celery

SparePartsIQ configures Celery in `sparepartsiq/celery.py` with optional fallback in `forecasting/tasks.py` so tests and local dev can run without a live broker.

```bash
celery -A sparepartsiq worker -l info
```

Ensure `CELERY_BROKER_URL` and `CELERY_RESULT_BACKEND` are configured when running via `docker-compose.yml`.

---
*Maintained as part of SparePartsIQ documentation.*
