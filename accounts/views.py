"""Authentication, profile, session management, user administration, and system settings views."""
import csv
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.contrib.auth.views import (
    LoginView,
    PasswordChangeView,
    PasswordResetView,
    PasswordResetDoneView,
    PasswordResetConfirmView,
    PasswordResetCompleteView,
)
from django.contrib.sessions.models import Session
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone

from .decorators import role_required
from .forms import (
    AdminUserCreateForm,
    AdminUserUpdateForm,
    StyledPasswordChangeForm,
    SystemSettingsForm,
    UserProfileForm,
)
from .models import AuditLog, SystemSettings, User


def _client_ip(request):
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


class IndustrialLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        user = form.get_user()
        ip = _client_ip(self.request)
        user.last_active_ip = ip
        user.save(update_fields=["last_active_ip"])
        AuditLog.objects.create(
            user=user,
            action="USER_LOGIN",
            module="Authentication",
            object_repr=user.username,
            details=f"Signed in as {user.get_role_display()}",
            ip_address=ip,
        )
        messages.success(self.request, f"Welcome back, {user.get_full_name() or user.username}.")
        return super().form_valid(form)


@login_required
def logout_view(request):
    if request.method == "POST":
        AuditLog.objects.create(
            user=request.user,
            action="USER_LOGOUT",
            module="Authentication",
            object_repr=request.user.username,
            ip_address=_client_ip(request),
        )
        logout(request)
        messages.info(request, "You have been securely signed out.")
        return redirect("accounts:login")
    return redirect("core:dashboard")


@login_required
def profile_view(request):
    user = request.user
    if request.method == "POST":
        form = UserProfileForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            AuditLog.objects.create(
                user=user,
                action="PROFILE_UPDATED",
                module="Accounts",
                object_repr=user.username,
                ip_address=_client_ip(request),
            )
            messages.success(request, "Profile updated successfully.")
            return redirect("accounts:profile")
    else:
        form = UserProfileForm(instance=user)

    active_sessions = Session.objects.filter(expire_date__gte=timezone.now()).count()
    recent_logs = AuditLog.objects.filter(user=user)[:10]
    return render(
        request,
        "accounts/profile.html",
        {
            "form": form,
            "active_sessions": active_sessions,
            "recent_logs": recent_logs,
        },
    )


class IndustrialPasswordChangeView(PasswordChangeView):
    form_class = StyledPasswordChangeForm
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:profile")

    def form_valid(self, form):
        AuditLog.objects.create(
            user=self.request.user,
            action="PASSWORD_CHANGED",
            module="Security",
            object_repr=self.request.user.username,
            ip_address=_client_ip(self.request),
        )
        messages.success(self.request, "Password changed successfully.")
        return super().form_valid(form)


class IndustrialPasswordResetView(PasswordResetView):
    template_name = "accounts/password_reset.html"
    email_template_name = "accounts/password_reset_email.txt"
    subject_template_name = "accounts/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password_reset_done")


class IndustrialPasswordResetDoneView(PasswordResetDoneView):
    template_name = "accounts/password_reset_done.html"


class IndustrialPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")


class IndustrialPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "accounts/password_reset_complete.html"


@login_required
@role_required(User.Role.ADMIN)
def user_list_view(request):
    role_filter = request.GET.get("role", "")
    users = User.objects.all().order_by("role", "username")
    if role_filter:
        users = users.filter(role=role_filter)
    return render(
        request,
        "accounts/user_list.html",
        {
            "users": users,
            "role_filter": role_filter,
            "role_choices": User.Role.choices,
        },
    )


@login_required
@role_required(User.Role.ADMIN)
def user_create_view(request):
    if request.method == "POST":
        form = AdminUserCreateForm(request.POST)
        if form.is_valid():
            new_user = form.save()
            AuditLog.objects.create(
                user=request.user,
                action="USER_CREATED",
                module="Admin",
                object_repr=new_user.username,
                details=f"Role assigned: {new_user.get_role_display()}",
                ip_address=_client_ip(request),
            )
            messages.success(request, f"User '{new_user.username}' created successfully.")
            return redirect("accounts:user_list")
    else:
        form = AdminUserCreateForm()
    return render(request, "accounts/user_form.html", {"form": form, "is_edit": False})


@login_required
@role_required(User.Role.ADMIN)
def user_edit_view(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        form = AdminUserUpdateForm(request.POST, instance=target_user)
        if form.is_valid():
            updated = form.save()
            AuditLog.objects.create(
                user=request.user,
                action="USER_UPDATED",
                module="Admin",
                object_repr=updated.username,
                details=f"Role: {updated.get_role_display()}, Active: {updated.is_active}",
                ip_address=_client_ip(request),
            )
            messages.success(request, f"User '{updated.username}' updated.")
            return redirect("accounts:user_list")
    else:
        form = AdminUserUpdateForm(instance=target_user)
    return render(
        request,
        "accounts/user_form.html",
        {"form": form, "is_edit": True, "target_user": target_user},
    )


@login_required
@role_required(User.Role.ADMIN)
def system_settings_view(request):
    if request.GET.get("export") == "audit_csv":
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="sparepartsiq_audit_log.csv"'
        writer = csv.writer(response)
        writer.writerow(["Timestamp", "User", "Module", "Action", "Object", "Details", "IP Address"])
        for log in AuditLog.objects.select_related("user").all():
            writer.writerow([
                log.created_at.isoformat(),
                log.user.username if log.user else "system",
                log.module,
                log.action,
                log.object_repr,
                log.details,
                log.ip_address or "",
            ])
        return response

    settings_obj = SystemSettings.get_solo()
    if request.method == "POST":
        form = SystemSettingsForm(request.POST, instance=settings_obj)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.updated_by = request.user
            obj.save()
            AuditLog.objects.create(
                user=request.user,
                action="SETTINGS_UPDATED",
                module="Admin",
                object_repr=obj.company_name,
                details=f"Horizon={obj.default_forecast_horizon_days}d, Z={obj.default_service_level_z}",
                ip_address=_client_ip(request),
            )
            messages.success(request, "Industrial system settings saved.")
            return redirect("accounts:system_settings")
    else:
        form = SystemSettingsForm(instance=settings_obj)
    recent_audit = AuditLog.objects.select_related("user")[:25]
    return render(
        request,
        "accounts/system_settings.html",
        {"form": form, "settings_obj": settings_obj, "recent_audit": recent_audit},
    )
