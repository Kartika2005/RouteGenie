"""
RouteGenie — Traffic Prediction Model
Predicts traffic delay factor from hour, rain probability, and day type.
"""

import numpy as np


# Base traffic delay by hour (0–23) — Mumbai patterns
_HOURLY_TRAFFIC = np.array([
    1.00,  # 0 AM
    1.00,  # 1 AM
    1.00,  # 2 AM
    1.00,  # 3 AM
    1.05,  # 4 AM
    1.10,  # 5 AM
    1.20,  # 6 AM
    1.45,  # 7 AM — morning rush starts
    1.65,  # 8 AM
    1.75,  # 9 AM — peak morning
    1.50,  # 10 AM
    1.30,  # 11 AM
    1.35,  # 12 PM — lunch hour
    1.25,  # 1 PM
    1.20,  # 2 PM
    1.25,  # 3 PM
    1.35,  # 4 PM
    1.55,  # 5 PM — evening rush starts
    1.80,  # 6 PM
    1.85,  # 7 PM — peak evening
    1.65,  # 8 PM
    1.40,  # 9 PM
    1.20,  # 10 PM
    1.10,  # 11 PM
])


def predict_traffic_delay(
    hour: int,
    rain_probability: float = 0.0,
    is_weekend: bool = False,
) -> float:
    """
    Predict traffic delay factor.

    Args:
        hour: 0–23
        rain_probability: 0.0–1.0
        is_weekend: True if Saturday/Sunday

    Returns:
        Delay factor (1.0 = no delay, 2.0 = double the time)
    """
    hour = max(0, min(23, hour))

    base = _HOURLY_TRAFFIC[hour]

    # Weekend reduction
    if is_weekend:
        base *= 0.75

    # Rain impact: up to 40% more delay
    rain_impact = 1.0 + (rain_probability * 0.4)

    # Random noise
    noise = np.random.normal(0, 0.03)

    delay = base * rain_impact + noise
    return float(max(1.0, round(delay, 2)))
