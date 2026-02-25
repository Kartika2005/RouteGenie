"""
RouteGenie — Air Quality Index Simulator
Simulates AQI data for Mumbai with health recommendations.
"""

import random
from datetime import datetime


def get_aqi(departure_time: datetime | None = None) -> dict:
    """
    Simulate Air Quality Index for Mumbai.
    Affects health-sensitive travel recommendations.
    """
    hour = (departure_time or datetime.now()).hour
    month = (departure_time or datetime.now()).month

    # AQI tends to be worse in winter and early morning/evening
    if 11 <= month or month <= 2:  # Winter
        base_aqi = random.randint(100, 250)
    elif 6 <= month <= 9:  # Monsoon — cleaner
        base_aqi = random.randint(30, 100)
    else:
        base_aqi = random.randint(60, 180)

    # Rush hour pollution boost
    if 7 <= hour <= 10 or 17 <= hour <= 21:
        base_aqi = int(base_aqi * random.uniform(1.1, 1.3))

    aqi = min(500, base_aqi)

    # Category
    if aqi <= 50:
        category = "Good"
        color = "#00e400"
        health_advice = "Air quality is great. Enjoy your commute!"
    elif aqi <= 100:
        category = "Moderate"
        color = "#ffff00"
        health_advice = "Acceptable air quality. Sensitive individuals should limit outdoor exposure."
    elif aqi <= 150:
        category = "Unhealthy for Sensitive Groups"
        color = "#ff7e00"
        health_advice = "Consider enclosed transport (AC cab/metro). Avoid auto-rickshaws."
    elif aqi <= 200:
        category = "Unhealthy"
        color = "#ff0000"
        health_advice = "Prefer AC transport. Use a mask if walking to stops."
    elif aqi <= 300:
        category = "Very Unhealthy"
        color = "#8f3f97"
        health_advice = "Strongly prefer enclosed AC transport. Minimize outdoor exposure."
    else:
        category = "Hazardous"
        color = "#7e0023"
        health_advice = "Avoid outdoor travel if possible. Use AC cab with windows up."

    # Dominant pollutant
    dominant = random.choice(["PM2.5", "PM10", "NO2", "O3"])

    return {
        "aqi": aqi,
        "category": category,
        "color": color,
        "dominant_pollutant": dominant,
        "pm25": round(aqi * random.uniform(0.3, 0.6), 1),
        "pm10": round(aqi * random.uniform(0.5, 0.9), 1),
        "health_advice": health_advice,
        "outdoor_risk": "high" if aqi > 150 else ("moderate" if aqi > 100 else "low"),
    }
