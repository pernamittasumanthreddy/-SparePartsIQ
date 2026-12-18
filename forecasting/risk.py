"""Lead-time stockout probability estimator using SciPy normal survival function."""
import math
from scipy.stats import norm


def estimate_stockout_probability(
    current_stock: int,
    daily_demand: float,
    daily_std: float,
    lead_time_days: int,
) -> float:
    """Estimate probability (0..1) that lead-time demand exceeds current_stock."""
    if daily_demand <= 0.0 and daily_std <= 0.0:
        return 0.0 if current_stock > 0 else 1.0
    lt = max(1, lead_time_days)
    mean_lt = daily_demand * lt
    std_lt = max(1e-6, daily_std * math.sqrt(lt))
    prob = float(norm.sf(current_stock, loc=mean_lt, scale=std_lt))
    return round(min(1.0, max(0.0, prob)), 4)
