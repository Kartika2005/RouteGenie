"""
RouteGenie — Surge Prediction Agent
Uses time-of-day modeling and ML regression to predict surge pricing.
"""

from datetime import datetime, timedelta

from db.schemas import SurgeLevel
from models.surge_model import predict_surge_multiplier


def predict_surge(origin: str, destination: str,
                  departure_time: datetime | None = None) -> dict:
    """
    Predict surge pricing risk for ride-hailing services.
    Returns current/predicted multipliers, risk %, and recommendation.
    """
    dt = departure_time or datetime.now()
    hour = dt.hour
    day_of_week = dt.weekday()

    # Current surge from ML model
    current = predict_surge_multiplier(hour, day_of_week)

    # Predicted (30 min ahead)
    future_hour = (dt + timedelta(minutes=30)).hour
    predicted = predict_surge_multiplier(future_hour, day_of_week)

    # Surge risk percentage
    risk_pct = round(min(100, max(0, (predicted - 1.0) * 80)), 1)

    # Surge level
    if predicted < 1.2:
        level = SurgeLevel.NONE
    elif predicted < 1.4:
        level = SurgeLevel.LOW
    elif predicted < 1.7:
        level = SurgeLevel.MEDIUM
    elif predicted < 2.0:
        level = SurgeLevel.HIGH
    else:
        level = SurgeLevel.EXTREME

    # Recommendation
    if level in (SurgeLevel.NONE, SurgeLevel.LOW):
        recommendation = "✅ Good time to book! Surge is low."
    elif level == SurgeLevel.MEDIUM:
        recommendation = "⚡ Moderate surge expected. Consider public transport or wait 30 min."
    elif level == SurgeLevel.HIGH:
        recommendation = "🔴 High surge! Strongly consider Metro/Train, or wait 1-2 hours."
    else:
        recommendation = "🚨 Extreme surge! Use public transport. Cabs will cost 2x+ normal."

    return {
        "current_multiplier": round(current, 2),
        "predicted_multiplier": round(predicted, 2),
        "surge_level": level,
        "surge_risk_pct": risk_pct,
        "recommendation": recommendation,
        "best_booking_window": _find_best_window(dt, day_of_week),
    }


def get_surge_forecast(origin: str, destination: str,
                       hours: int = 2) -> list[dict]:
    """
    Generate hourly surge forecast for the next N hours.
    """
    now = datetime.now()
    forecast = []

    for i in range(hours * 4):  # 15-min intervals
        future = now + timedelta(minutes=15 * i)
        hour = future.hour + (future.minute / 60)
        day = future.weekday()

        mult = predict_surge_multiplier(int(hour), day)
        risk = round(min(100, max(0, (mult - 1.0) * 80)), 1)

        if mult < 1.2:
            level = SurgeLevel.NONE
        elif mult < 1.4:
            level = SurgeLevel.LOW
        elif mult < 1.7:
            level = SurgeLevel.MEDIUM
        elif mult < 2.0:
            level = SurgeLevel.HIGH
        else:
            level = SurgeLevel.EXTREME

        forecast.append({
            "time": future.strftime("%H:%M"),
            "hour": future.hour,
            "minute": future.minute,
            "multiplier": round(mult, 2),
            "risk_pct": risk,
            "level": level,
        })

    return forecast


def _find_best_window(dt: datetime, day_of_week: int) -> str:
    """Find the lowest-surge 30-min window in next 3 hours."""
    best_hour = dt.hour
    best_mult = 99

    for offset in range(0, 7):  # Check every 30 min for 3 hrs
        check_hour = (dt + timedelta(minutes=30 * offset)).hour
        mult = predict_surge_multiplier(check_hour, day_of_week)
        if mult < best_mult:
            best_mult = mult
            best_time = dt + timedelta(minutes=30 * offset)

    return best_time.strftime("%I:%M %p")
