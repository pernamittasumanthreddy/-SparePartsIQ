"""Optional Celery background tasks for demand forecasting."""
from accounts.models import User
from .engine import run_batch_forecast

try:
    from celery import shared_task
except ImportError:
    def shared_task(func):
        return func


@shared_task
def async_run_batch_forecast(algorithm: str, horizon_days: int, user_id: int | None = None):
    user = User.objects.filter(pk=user_id).first() if user_id else None
    run = run_batch_forecast(algorithm=algorithm, horizon_days=horizon_days, user=user)
    return {"run_id": run.id, "parts_processed": run.parts_processed, "avg_accuracy": run.avg_accuracy_pct}
