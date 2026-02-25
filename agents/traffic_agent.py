"""
RouteGenie — Traffic Prediction Agent
Combines maps traffic data with weather to predict travel delays.
"""

from datetime import datetime

from tools.maps_api import get_traffic_delay_factor
from tools.weather import get_weather
from models.traffic_model import predict_traffic_delay


def assess_traffic(origin: str, destination: str,
                   departure_time: datetime | None = None) -> dict:
    """
    Full traffic assessment combining real-time simulation and ML prediction.
    """
    # Get base traffic data
    traffic = get_traffic_delay_factor(origin, destination, departure_time)

    # Get weather impact
    weather = get_weather(departure_time)
    weather_multiplier = weather["delay_multiplier"]

    # ML-based prediction
    hour = (departure_time or datetime.now()).hour
    ml_delay = predict_traffic_delay(
        hour=hour,
        rain_probability=weather["rain_probability"],
        is_weekend=((departure_time or datetime.now()).weekday() >= 5),
    )

    # Blend: 60% simulation + 40% ML prediction
    blended_delay = round(
        0.6 * traffic["delay_factor"] * weather_multiplier +
        0.4 * ml_delay,
        2,
    )

    # Determine congestion level
    if blended_delay >= 1.8:
        congestion = "gridlock"
    elif blended_delay >= 1.4:
        congestion = "heavy"
    elif blended_delay >= 1.15:
        congestion = "moderate"
    else:
        congestion = "low"

    estimated_extra = round(
        traffic["base_time_minutes"] * (blended_delay - 1), 1
    )

    return {
        "delay_factor": blended_delay,
        "congestion_level": congestion,
        "estimated_extra_minutes": max(0, estimated_extra),
        "base_time_minutes": traffic["base_time_minutes"],
        "weather_impact": weather["travel_impact"],
        "weather_condition": weather["condition"],
        "ml_predicted_delay": ml_delay,
        "raw_traffic_delay": traffic["delay_factor"],
        "distance_km": traffic["distance_km"],
    }
