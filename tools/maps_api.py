"""
RouteGenie — Google Maps API Simulator
Provides directions, distance, duration, and traffic delay estimation.
"""

import math
import random
from datetime import datetime

from config.settings import LANDMARKS


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance in km between two lat/lng points."""
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _resolve_location(name: str) -> tuple[float, float]:
    """Resolve a location name to lat/lng, with fuzzy matching."""
    name_lower = name.lower().strip()
    for landmark, coords in LANDMARKS.items():
        if name_lower in landmark.lower() or landmark.lower() in name_lower:
            return coords
    # Default to a random Mumbai coordinate with small offset
    base = LANDMARKS["Andheri Station"]
    return (base[0] + random.uniform(-0.05, 0.05),
            base[1] + random.uniform(-0.05, 0.05))


def get_distance_km(origin: str, destination: str) -> float:
    """Get distance in km between two locations."""
    o = _resolve_location(origin)
    d = _resolve_location(destination)
    dist = _haversine(o[0], o[1], d[0], d[1])
    # Add a road-factor multiplier (roads aren't straight)
    return round(dist * random.uniform(1.2, 1.5), 1)


def get_travel_time_minutes(distance_km: float, mode: str = "car") -> float:
    """Estimate base travel time without traffic."""
    speeds = {
        "car": random.uniform(25, 40),       # km/h in Mumbai
        "auto": random.uniform(20, 30),
        "bike": random.uniform(25, 45),
        "bus": random.uniform(15, 25),
        "train": random.uniform(30, 50),
        "metro": random.uniform(30, 45),
        "walk": random.uniform(4, 5),
    }
    speed = speeds.get(mode, 30)
    return round((distance_km / speed) * 60, 1)


def get_traffic_delay_factor(origin: str, destination: str,
                              departure_time: datetime | None = None) -> dict:
    """
    Simulate traffic conditions.
    Returns delay_factor (1.0 = no delay) and congestion level.
    """
    hour = (departure_time or datetime.now()).hour

    # Peak hours: 8-11 AM, 5-9 PM
    if 8 <= hour <= 11:
        base_delay = random.uniform(1.3, 1.8)
        congestion = "heavy"
    elif 17 <= hour <= 21:
        base_delay = random.uniform(1.4, 2.0)
        congestion = "heavy"
    elif 12 <= hour <= 16:
        base_delay = random.uniform(1.1, 1.3)
        congestion = "moderate"
    elif 6 <= hour <= 8:
        base_delay = random.uniform(1.1, 1.4)
        congestion = "moderate"
    else:
        base_delay = random.uniform(1.0, 1.1)
        congestion = "low"

    # Weekend discount
    day = (departure_time or datetime.now()).weekday()
    if day >= 5:
        base_delay *= 0.8
        if congestion == "heavy":
            congestion = "moderate"

    delay_factor = round(base_delay, 2)
    distance = get_distance_km(origin, destination)
    base_time = get_travel_time_minutes(distance)
    extra_minutes = round(base_time * (delay_factor - 1), 1)

    return {
        "delay_factor": delay_factor,
        "congestion_level": congestion,
        "estimated_extra_minutes": extra_minutes,
        "base_time_minutes": base_time,
        "distance_km": distance,
    }


def get_directions(origin: str, destination: str) -> dict:
    """Get simulated directions between two points."""
    distance = get_distance_km(origin, destination)
    o = _resolve_location(origin)
    d = _resolve_location(destination)

    return {
        "origin": {"name": origin, "lat": o[0], "lng": o[1]},
        "destination": {"name": destination, "lat": d[0], "lng": d[1]},
        "distance_km": distance,
        "steps": [
            f"Head north from {origin}",
            f"Take Western Express Highway towards {destination}",
            f"Continue for {distance:.1f} km",
            f"Arrive at {destination}",
        ],
    }
