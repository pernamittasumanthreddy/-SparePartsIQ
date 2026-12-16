"""User roles, system configuration, and audit trail models."""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom industrial user supporting Admin, Inventory Manager, and Maintenance Staff roles."""

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "System Admin"
        MANAGER = "MANAGER", "Inventory Manager"
        STAFF = "STAFF", "Maintenance Staff"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STAFF,
        db_index=True,
    )
    employee_id = models.CharField(max_length=30, blank=True, default="")
    department = models.CharField(max_length=100, blank=True, default="Maintenance")
    job_title = models.CharField(max_length=100, blank=True, default="")
    phone = models.CharField(max_length=30, blank=True, default="")
    last_active_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ["username"]

    def __str__(self):
        full = self.get_full_name().strip()
        label = full if full else self.username
        return f"{label} ({self.get_role_display()})"

    @property
    def is_admin_role(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_manager_role(self) -> bool:
        return self.role == self.Role.MANAGER

    @property
    def is_staff_role(self) -> bool:
        return self.role == self.Role.STAFF

    @property
    def can_manage_inventory(self) -> bool:
        return self.is_admin_role or self.is_manager_role

    @property
    def can_manage_procurement(self) -> bool:
        return self.is_admin_role or self.is_manager_role

    @property
    def can_manage_users(self) -> bool:
        return self.is_admin_role


class SystemSettings(models.Model):
    """Singleton industrial configuration for forecasting & inventory optimization."""

    SERVICE_LEVEL_CHOICES = [
        (1.28, "90% Service Level (Z = 1.28)"),
        (1.65, "95% Service Level (Z = 1.65)"),
        (1.96, "97.5% Service Level (Z = 1.96)"),
        (2.33, "99% Service Level (Z = 2.33)"),
    ]

    company_name = models.CharField(max_length=150, default="Apex Precision Manufacturing Ltd.")
    plant_code = models.CharField(max_length=40, default="PLANT-IND-01")
    currency_symbol = models.CharField(max_length=8, default="$")
    default_forecast_horizon_days = models.PositiveIntegerField(default=30)
    default_service_level_z = models.FloatField(choices=SERVICE_LEVEL_CHOICES, default=1.65)
    ordering_cost_per_po = models.DecimalField(max_digits=10, decimal_places=2, default=75.00)
    annual_holding_cost_rate = models.FloatField(
        default=0.20,
        help_text="Fraction of unit price per year (e.g., 0.20 = 20%)",
    )
    fast_moving_monthly_threshold = models.PositiveIntegerField(default=15)
    slow_moving_monthly_threshold = models.PositiveIntegerField(default=3)
    auto_forecast_on_import = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta:
        verbose_name = "System Settings"
        verbose_name_plural = "System Settings"

    def __str__(self):
        return f"{self.company_name} ({self.plant_code})"

    @classmethod
    def get_solo(cls) -> "SystemSettings":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class AuditLog(models.Model):
    """Immutable audit log for security, inventory adjustments, and ML runs."""

    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=80)
    module = models.CharField(max_length=50)
    object_repr = models.CharField(max_length=200, blank=True, default="")
    details = models.TextField(blank=True, default="")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.module}] {self.action} by {self.user or 'system'}"
