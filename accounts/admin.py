from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, SystemSettings, AuditLog


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ["username", "email", "role", "department", "employee_id", "is_active"]
    list_filter = ["role", "is_active", "department"]
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Industrial Profile", {"fields": ("role", "employee_id", "department", "job_title", "phone")}),
    )


admin.site.register(SystemSettings)
admin.site.register(AuditLog)
