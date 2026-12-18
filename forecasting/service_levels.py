"""Service-level Z-score lookup and safety stock sensitivity utilities."""
import math

SERVICE_LEVEL_Z = {
    90: 1.28,
    95: 1.65,
    97.5: 1.96,
    99: 2.33,
}


def safety_stock_sensitivity(daily_std: float, lead_time_days: int) -> dict[str, float]:
    """Compare safety stock requirements across standard industrial service levels."""
    lt_root = math.sqrt(max(1, lead_time_days))
    return {
        f"{pct}%": round(z * max(0.0, daily_std) * lt_root, 2)
        for pct, z in SERVICE_LEVEL_Z.items()
    }
