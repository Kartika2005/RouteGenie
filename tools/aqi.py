"""
RouteGenie — Air Quality Index Fetcher
Fetches real-time AQI data from Open-Meteo with health recommendations.
"""

import json
import urllib.request
import urllib.parse
from datetime import datetime

MUMBAI_LAT = 19.0760
MUMBAI_LON = 72.8777

def get_aqi(departure_time: datetime | None = None) -> dict:
    url = f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={MUMBAI_LAT}&longitude={MUMBAI_LON}&current=us_aqi,pm10,pm2_5"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'RouteGenie/1.0'})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())
        current = data.get("current", {})
        
        aqi = current.get("us_aqi", 100)
        pm10 = current.get("pm10", 30.0)
        pm25 = current.get("pm2_5", 15.0)

    except Exception as e:
        print(f"AQI API error: {e}")
        aqi, pm10, pm25 = 100, 30.0, 15.0

    aqi = min(500, aqi)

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

    return {
        "aqi": aqi,
        "category": category,
        "color": color,
        "dominant_pollutant": "PM2.5" if pm25 > (pm10 / 2) else "PM10",
        "pm25": pm25,
        "pm10": pm10,
        "health_advice": health_advice,
        "outdoor_risk": "high" if aqi > 150 else ("moderate" if aqi > 100 else "low"),
    }
