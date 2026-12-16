"""Models storing ML forecasting runs, predictions, accuracy metrics, and optimization metrics."""
from django.conf import settings
from django.db import models
from inventory.models import SparePart


class ForecastRun(models.Model):
    class Algorithm(models.TextChoices):
        MOVING_AVG = "MOVING_AVG", "Moving Average"
        EXP_SMOOTHING = "EXP_SMOOTHING", "Exponential Smoothing"
        RANDOM_FOREST = "RANDOM_FOREST", "Random Forest Regressor"
        XGBOOST = "XGBOOST", "XGBoost Regressor"
        SEASONAL_BASELINE = "SEASONAL_BASELINE", "Seasonal Forecasting Baseline"
        BEST_AUTO = "BEST_AUTO", "Auto-Select Best Model"

    algorithm = models.CharField(max_length=30, choices=Algorithm.choices, default=Algorithm.BEST_AUTO)
    horizon_days = models.PositiveIntegerField(default=30)
    parts_processed = models.PositiveIntegerField(default=0)
    avg_accuracy_pct = models.FloatField(default=0.0)
    status = models.CharField(max_length=20, default="COMPLETED")
    executed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    notes = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Run #{self.id} ({self.get_algorithm_display()}, {self.horizon_days}d)"


class PartForecast(models.Model):
    forecast_run = models.ForeignKey(ForecastRun, on_delete=models.CASCADE, related_name="part_forecasts")
    spare_part = models.ForeignKey(SparePart, on_delete=models.CASCADE, related_name="forecasts")
    algorithm = models.CharField(max_length=30, choices=ForecastRun.Algorithm.choices)
    horizon_days = models.PositiveIntegerField(default=30)

    # Demand forecasts
    predicted_demand = models.FloatField(default=0.0)
    predicted_daily_demand = models.FloatField(default=0.0)
    confidence_lower = models.FloatField(default=0.0)
    confidence_upper = models.FloatField(default=0.0)

    # Validation metrics
    mae = models.FloatField(default=0.0)
    rmse = models.FloatField(default=0.0)
    mape = models.FloatField(default=0.0)
    r2_score = models.FloatField(default=0.0)
    forecast_accuracy_pct = models.FloatField(default=0.0)

    # Inventory Optimization metrics
    safety_stock = models.FloatField(default=0.0)
    reorder_point = models.FloatField(default=0.0)
    eoq = models.FloatField(default=0.0)
    recommended_order_qty = models.PositiveIntegerField(default=0)
    days_of_supply = models.FloatField(default=0.0)
    shortage_risk = models.CharField(max_length=20, default="LOW")  # CRITICAL, HIGH, MODERATE, LOW
    movement_class = models.CharField(max_length=20, default="MEDIUM")  # FAST, MEDIUM, SLOW, NON_MOVING
    abc_class = models.CharField(max_length=5, default="B")

    # Series & model persistence
    series_json = models.JSONField(default=dict, blank=True)
    feature_importance_json = models.JSONField(default=dict, blank=True)
    model_artifact_path = models.CharField(max_length=255, blank=True, default="")
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.spare_part.part_id} | {self.algorithm} -> {self.predicted_demand:.1f} units"
