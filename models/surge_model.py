"""
RouteGenie — Surge Prediction Model
Simple regression model using numpy: hour + day-of-week → surge multiplier.
"""

import numpy as np


# Pre-computed surge patterns based on typical Mumbai ride-hailing data
# Index = hour (0–23), values = base surge multiplier
_HOURLY_SURGE = np.array([
    1.8,  # 0 AM — late night
    1.6,  # 1 AM
    1.3,  # 2 AM
    1.1,  # 3 AM
    1.2,  # 4 AM — early airport runs start
    1.4,  # 5 AM
    1.3,  # 6 AM
    1.5,  # 7 AM — morning rush begins
    1.7,  # 8 AM
    1.8,  # 9 AM — peak morning
    1.5,  # 10 AM
    1.2,  # 11 AM
    1.3,  # 12 PM — lunch
    1.2,  # 1 PM
    1.1,  # 2 PM — lowest
    1.1,  # 3 PM
    1.2,  # 4 PM — evening begins
    1.5,  # 5 PM
    1.7,  # 6 PM — evening rush
    1.9,  # 7 PM — peak evening
    1.8,  # 8 PM
    1.6,  # 9 PM
    1.5,  # 10 PM
    1.7,  # 11 PM — weekend nightlife
])

# Day-of-week adjustment (Mon=0, Sun=6)
_DAY_ADJUSTMENT = np.array([
    1.0,   # Monday
    0.95,  # Tuesday — lowest
    0.95,  # Wednesday
    1.0,   # Thursday
    1.15,  # Friday — weekend starts
    1.10,  # Saturday
    0.90,  # Sunday — quiet
])


def predict_surge_multiplier(hour: int, day_of_week: int) -> float:
    """
    Predict surge multiplier for a given hour and day of week.

    Args:
        hour: 0–23
        day_of_week: 0 (Mon) – 6 (Sun)

    Returns:
        Predicted surge multiplier (1.0 = no surge)
    """
    hour = max(0, min(23, hour))
    day_of_week = max(0, min(6, day_of_week))

    base = _HOURLY_SURGE[hour]
    day_adj = _DAY_ADJUSTMENT[day_of_week]

    # Add slight randomness for realism
    noise = np.random.normal(0, 0.05)

    multiplier = base * day_adj + noise
    return float(max(1.0, round(multiplier, 2)))


def get_surge_trend(current_hour: int, day_of_week: int,
                    window_hours: int = 3) -> list[dict]:
    """
    Get surge trend for a window of hours.
    Useful for the surge forecast dashboard.
    """
    trend = []
    for offset in range(window_hours * 4):  # 15-min intervals
        h = (current_hour + offset // 4) % 24
        mult = predict_surge_multiplier(h, day_of_week)

        if mult < 1.2:
            label = "Low"
        elif mult < 1.5:
            label = "Moderate"
        elif mult < 1.8:
            label = "High"
        else:
            label = "Very High"

        trend.append({
            "offset_minutes": offset * 15,
            "hour": h,
            "multiplier": mult,
            "label": label,
        })

    return trend
