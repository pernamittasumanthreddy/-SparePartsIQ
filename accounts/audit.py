"""Structured audit logging helpers with proxy-aware IP extraction."""
from accounts.models import AuditLog


def extract_client_ip(request) -> str | None:
    """Extract client IP address from X-Forwarded-For or REMOTE_ADDR."""
    if request is None:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def record_audit_event(
    *,
    user=None,
    action: str,
    module: str,
    object_repr: str = "",
    details: str = "",
    request=None,
) -> AuditLog:
    """Create and persist an AuditLog entry cleanly."""
    return AuditLog.objects.create(
        user=user,
        action=action,
        module=module,
        object_repr=object_repr,
        details=details,
        ip_address=extract_client_ip(request),
    )
