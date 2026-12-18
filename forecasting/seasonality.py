"""Monthly seasonality index calculator for industrial demand series."""
import pandas as pd


def compute_monthly_seasonality_indices(series: pd.Series) -> dict[int, float]:
    """Return calendar-month (1..12) seasonality multipliers normalized around 1.0."""
    if series.empty or float(series.mean()) <= 0.0:
        return {m: 1.0 for m in range(1, 13)}
    overall_mean = float(series.mean())
    grouped = series.groupby(series.index.month).mean()
    return {
        m: round(float(grouped.get(m, overall_mean)) / overall_mean, 3)
        for m in range(1, 13)
    }
