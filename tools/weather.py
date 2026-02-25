"""
RouteGenie — Weather Simulator
Simulates weather conditions affecting travel decisions.
"""

import random
from datetime import datetime


def get_weather(departure_time: datetime | None = None) -> dict:
    """
    Simulate current/forecasted weather for Mumbai.
    Weather affects traffic, surge pricing, and reliability.
    """
    hour = (departure_time or datetime.now()).hour
    month = (departure_time or datetime.now()).month

    # Mumbai monsoon: June–September
    is_monsoon = 6 <= month <= 9

    if is_monsoon:
        conditions = random.choices(
            ["heavy_rain", "rain", "drizzle", "cloudy", "overcast"],
            weights=[25, 30, 20, 15, 10],
            k=1
        )[0]
        rain_probability = random.uniform(0.5, 0.95)
        humidity = random.uniform(80, 98)
        temp = random.uniform(24, 30)
    else:
        conditions = random.choices(
            ["clear", "partly_cloudy", "cloudy", "haze", "drizzle"],
            weights=[40, 25, 15, 15, 5],
            k=1
        )[0]
        rain_probability = random.uniform(0.0, 0.2)
        humidity = random.uniform(40, 75)

        # Winter (Dec–Feb) vs Summer (Mar–May)
        if 12 <= month or month <= 2:
            temp = random.uniform(18, 28)
        else:
            temp = random.uniform(28, 38)

    # Visibility
    if conditions in ["heavy_rain", "fog"]:
        visibility = random.uniform(0.5, 2)
    elif conditions in ["rain", "haze"]:
        visibility = random.uniform(2, 5)
    else:
        visibility = random.uniform(5, 15)

    # Wind
    wind_speed = random.uniform(5, 25) if is_monsoon else random.uniform(3, 15)

    # Impact assessment
    if conditions in ["heavy_rain", "storm"]:
        travel_impact = "severe"
        delay_multiplier = random.uniform(1.4, 2.0)
    elif conditions in ["rain", "drizzle"]:
        travel_impact = "moderate"
        delay_multiplier = random.uniform(1.1, 1.4)
    elif conditions in ["haze", "fog"]:
        travel_impact = "mild"
        delay_multiplier = random.uniform(1.05, 1.15)
    else:
        travel_impact = "none"
        delay_multiplier = 1.0

    condition_labels = {
        "clear": "Clear Sky",
        "partly_cloudy": "Partly Cloudy",
        "cloudy": "Cloudy",
        "overcast": "Overcast",
        "haze": "Haze",
        "drizzle": "Light Drizzle",
        "rain": "Rain",
        "heavy_rain": "Heavy Rain",
        "storm": "Thunderstorm",
        "fog": "Fog",
    }

    return {
        "temperature": round(temp, 1),
        "condition": condition_labels.get(conditions, conditions),
        "condition_code": conditions,
        "rain_probability": round(rain_probability, 2),
        "humidity": round(humidity, 1),
        "visibility_km": round(visibility, 1),
        "wind_speed_kmh": round(wind_speed, 1),
        "travel_impact": travel_impact,
        "delay_multiplier": round(delay_multiplier, 2),
        "is_monsoon_season": is_monsoon,
    }
