"""Declarative capability matrix for SparePartsIQ user roles."""
from accounts.models import User

ROLE_CAPABILITIES: dict[str, frozenset[str]] = {
    User.Role.ADMIN: frozenset({"manage_users", "manage_settings", "manage_inventory", "manage_procurement", "run_forecast", "log_consumption", "request_part"}),
    User.Role.MANAGER: frozenset({"manage_inventory", "manage_procurement", "run_forecast", "log_consumption", "request_part"}),
    User.Role.STAFF: frozenset({"log_consumption", "request_part"}),
}


def user_has_capability(user: User, capability: str) -> bool:
    """Return True if the user's role (or superuser flag) grants the requested capability."""
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return capability in ROLE_CAPABILITIES.get(user.role, frozenset())
