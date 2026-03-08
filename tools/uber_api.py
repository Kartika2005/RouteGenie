"""
RouteGenie — Uber / Ola Fare Simulator
Generates realistic ride-hailing fare estimates with surge pricing.
"""

import random
from datetime import datetime

from config.settings import RIDE_HAILING_TYPES
from tools.maps_api import get_real_route_data


def _get_surge_multiplier(departure_time: datetime | None = None) -> float:
    """Calculate surge multiplier based on time of day."""
    hour = (departure_time or datetime.now()).hour

    # Early morning airport runs (4-6 AM)
    if 4 <= hour <= 6:
        return round(random.uniform(1.2, 1.6), 2)
    # Morning rush (7-10 AM)
    elif 7 <= hour <= 10:
        return round(random.uniform(1.3, 1.8), 2)
    # Lunch (12-2 PM)
    elif 12 <= hour <= 14:
        return round(random.uniform(1.0, 1.3), 2)
    # Evening rush (5-9 PM)
    elif 17 <= hour <= 21:
        return round(random.uniform(1.4, 2.2), 2)
    # Late night (10 PM - 3 AM)
    elif hour >= 22 or hour <= 3:
        return round(random.uniform(1.5, 2.5), 2)
    else:
        return round(random.uniform(1.0, 1.2), 2)


def get_ride_estimates(origin: str, destination: str,
                       departure_time: datetime | None = None) -> list[dict]:
    """
    Get fare estimates for all ride-hailing options.
    Returns list of dicts with provider, type, cost, time, surge info.
    """
    # Get real road distance and optimal driving duration from OSRM
    route_data = get_real_route_data(origin, destination)
    distance = route_data["distance_km"]
    real_car_duration = route_data["duration_min"]
    
    base_surge = _get_surge_multiplier(departure_time)
    results = []

    for ride in RIDE_HAILING_TYPES:
        # Each provider/type has slight surge variation
        surge = round(base_surge * random.uniform(0.9, 1.1), 2)
        surge = max(1.0, surge)

        # Base time tied to OSRM real-world optimal path
        base_time = real_car_duration
        if ride["type"] == "Auto":
            base_time = real_car_duration * 1.15 # Autos are slightly slower on big roads
        elif ride["type"] == "Moto":
            base_time = real_car_duration * 0.85 # Bikes weave through traffic faster

        # Calculate fare
        base_fare = ride["base_fare"]
        distance_fare = ride["per_km"] * distance
        time_fare = ride["per_min"] * base_time
        total = (base_fare + distance_fare + time_fare) * surge

        # Add small random variation
        total *= random.uniform(0.95, 1.05)

        results.append({
            "provider": ride["provider"],
            "type": ride["type"],
            "mode_label": f"{ride['provider']} {ride['type']}",
            "estimated_cost": round(total, 0),
            "estimated_time_minutes": round(base_time, 1),
            "distance_km": distance,
            "surge_multiplier": surge,
            "surge_active": surge > 1.2,
            "eta_pickup_minutes": round(random.uniform(3, 15), 1),
            "cancellation_fee": 50 if ride["type"] in ["Go", "Mini", "Premier", "Prime"] else 25,
        })

    return results
