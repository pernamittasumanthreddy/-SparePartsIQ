"""Lightweight healthcheck endpoint for Docker/load-balancer readiness probes."""
from django.db import connection
from django.http import JsonResponse


def healthz(request):
    """Verify database connectivity and return service status JSON."""
    try:
        connection.ensure_connection()
        db_ok = True
    except Exception:
        db_ok = False

    status_code = 200 if db_ok else 503
    return JsonResponse(
        {
            "service": "SparePartsIQ",
            "status": "ok" if db_ok else "degraded",
            "database": "ok" if db_ok else "unavailable",
        },
        status=status_code,
    )
