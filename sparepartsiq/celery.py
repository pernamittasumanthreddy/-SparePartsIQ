"""Optional Celery configuration for background ML forecasting jobs."""
import os
from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sparepartsiq.settings")

app = Celery("sparepartsiq")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
