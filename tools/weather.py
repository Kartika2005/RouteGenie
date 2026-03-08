"""
RouteGenie — Weather Data Fetcher
Fetches real-time weather conditions from Open-Meteo.
"""

import json
import urllib.request
import urllib.parse
from datetime import datetime

# Default to Mumbai coords if we aren't passing specific ones
MUMBAI_LAT = 19.0760
MUMBAI_LON = 72.8777

def get_weather(departure_time: datetime | None = None) -> dict:
    month = (departure_time or datetime.now()).month
    is_monsoon = 6 <= month <= 9

    url = f"https://api.open-meteo.com/v1/forecast?latitude={MUMBAI_LAT}&longitude={MUMBAI_LON}&current=temperature_2m,relative_humidity_2m,precipitation,weather_code,visibility,wind_speed_10m"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'RouteGenie/1.0'})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())
        current = data.get("current", {})
        
        temp = current.get("temperature_2m", 25.0)
        humidity = current.get("relative_humidity_2m", 60)
        precip = current.get("precipitation", 0.0)
        weather_code = current.get("weather_code", 0)
        visibility = current.get("visibility", 10000) / 1000.0  # in km
        wind_speed = current.get("wind_speed_10m", 10.0)
        
        # WMO Weather interpretation codes
        if weather_code in [0]:
            conditions = "clear"
            cond_label = "Clear Sky"
            rain_prob = 0.0
        elif weather_code in [1, 2, 3]:
            conditions = "cloudy"
            cond_label = "Partly Cloudy"
            rain_prob = 0.1
        elif weather_code in [45, 48]:
            conditions = "fog"
            cond_label = "Fog"
            rain_prob = 0.0
        elif weather_code in [51, 53, 55, 56, 57]:
            conditions = "drizzle"
            cond_label = "Light Drizzle"
            rain_prob = 0.3
        elif weather_code in [61, 63, 65, 66, 67]:
            conditions = "rain"
            cond_label = "Rain"
            rain_prob = 0.7
        elif weather_code in [80, 81, 82]:
            conditions = "heavy_rain"
            cond_label = "Heavy Rain"
            rain_prob = 0.9
        elif weather_code in [95, 96, 99]:
            conditions = "storm"
            cond_label = "Thunderstorm"
            rain_prob = 1.0
        else:
            conditions = "partly_cloudy"
            cond_label = "Partly Cloudy"
            rain_prob = 0.0

        if precip > 0:
            rain_prob = max(rain_prob, 0.8)

    except Exception as e:
        print(f"Weather API error: {e}")
        # Fallback to defaults
        temp, humidity, rain_prob, visibility, wind_speed = 28.0, 70, 0.1, 10.0, 10.0
        conditions, cond_label = "partly_cloudy", "Partly Cloudy"

    # Impact assessment
    if conditions in ["heavy_rain", "storm"]:
        travel_impact = "severe"
        delay_multiplier = 1.8
    elif conditions in ["rain", "drizzle"]:
        travel_impact = "moderate"
        delay_multiplier = 1.25
    elif conditions in ["haze", "fog"]:
        travel_impact = "mild"
        delay_multiplier = 1.10
    else:
        travel_impact = "none"
        delay_multiplier = 1.0

    return {
        "temperature": round(temp, 1),
        "condition": cond_label,
        "condition_code": conditions,
        "rain_probability": round(rain_prob, 2),
        "humidity": round(humidity, 1),
        "visibility_km": round(visibility, 1),
        "wind_speed_kmh": round(wind_speed, 1),
        "travel_impact": travel_impact,
        "delay_multiplier": round(delay_multiplier, 2),
        "is_monsoon_season": is_monsoon,
    }
