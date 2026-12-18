"""Diagnostic helpers for evaluating forecast accuracy and prediction interval width."""


def grade_forecast_accuracy(accuracy_pct: float) -> str:
    """Map numeric accuracy percentage into a qualitative reliability band."""
    if accuracy_pct >= 90.0:
        return "EXCELLENT"
    if accuracy_pct >= 75.0:
        return "GOOD"
    if accuracy_pct >= 55.0:
        return "FAIR"
    return "POOR"


def relative_interval_width(predicted: float, lower: float, upper: float) -> float:
    """Return normalized confidence interval width relative to point forecast."""
    if predicted <= 0.0:
        return 0.0
    return round(max(0.0, upper - lower) / predicted, 3)
