"""Role-based access control decorators and mixins for Django views."""
from functools import wraps
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import redirect


def role_required(*allowed_roles):
    """Restrict view access to authenticated users with one of the specified roles."""

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect("accounts:login")
            if request.user.is_superuser or request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            messages.error(
                request,
                "Access denied: your role does not have permission for this module.",
            )
            return redirect("core:dashboard")

        return _wrapped

    return decorator


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """CBV mixin enforcing allowed user roles."""

    allowed_roles: tuple[str, ...] = ()

    def test_func(self):
        user = self.request.user
        if not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        return user.role in self.allowed_roles

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.error(
                self.request,
                "Access denied: your role does not have permission for this action.",
            )
            return redirect("core:dashboard")
        return super().handle_no_permission()
