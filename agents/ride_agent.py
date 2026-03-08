"""
RouteGenie — Ride Pricing Agent
Fetches simulated Uber/Ola ride estimates and converts to TripOptions.
"""

from datetime import datetime

from db.schemas import TripOption, TransportMode
from tools.uber_api import get_ride_estimates
from tools.maps_api import get_real_route_data
from config.settings import RELIABILITY


# Map provider+type to TransportMode enum
_MODE_MAP = {
    ("Uber", "Go"): TransportMode.UBER_GO,
    ("Uber", "Premier"): TransportMode.UBER_PREMIER,
    ("Uber", "Auto"): TransportMode.UBER_AUTO,
    ("Uber", "Moto"): TransportMode.UBER_MOTO,
    ("Ola", "Mini"): TransportMode.OLA_MINI,
    ("Ola", "Prime"): TransportMode.OLA_PRIME,
    ("Ola", "Auto"): TransportMode.OLA_AUTO,
}

_COMFORT = {
    "Premier": 4.5, "Prime": 4.5, "Go": 3.5, "Mini": 3.5,
    "Auto": 2.5, "Moto": 2.0,
}

_CARBON = {
    "Premier": "Medium", "Prime": "Medium", "Go": "Medium",
    "Mini": "Medium", "Auto": "Low", "Moto": "Low",
}


def get_ride_options(origin: str, destination: str,
                     departure_time: datetime | None = None) -> list[TripOption]:
    """
    Get all ride-hailing options as structured TripOptions.
    """
    raw_estimates = get_ride_estimates(origin, destination, departure_time)
    
    # Base route coordinates for direct drive
    route_data = get_real_route_data(origin, destination)
    route_coords = route_data.get("route_coordinates", [])
    
    options = []

    for est in raw_estimates:
        provider = est["provider"]
        ride_type = est["type"]
        mode_key = (provider, ride_type)
        mode = _MODE_MAP.get(mode_key, TransportMode.UBER_GO)

        reliability = RELIABILITY.get(provider, 0.80)
        if ride_type == "Auto":
            reliability = RELIABILITY.get("Auto", 0.70)
        elif ride_type == "Moto":
            reliability = RELIABILITY.get("Moto", 0.60)

        # Include pickup ETA in total time
        total_time = est["estimated_time_minutes"] + est["eta_pickup_minutes"]

        option = TripOption(
            mode=mode,
            provider=provider,
            sub_type=ride_type,
            estimated_cost=est["estimated_cost"],
            estimated_time_minutes=round(total_time, 1),
            distance_km=est["distance_km"],
            surge_multiplier=est["surge_multiplier"],
            surge_risk_pct=round((est["surge_multiplier"] - 1) * 50, 1),
            reliability_score=reliability,
            comfort_rating=_COMFORT.get(ride_type, 3.0),
            carbon_footprint=_CARBON.get(ride_type, "Medium"),
            notes=f"Pickup in ~{est['eta_pickup_minutes']} min" + (
                f" | Surge {est['surge_multiplier']}x" if est["surge_active"] else ""
            ),
            route_coordinates=route_coords,
        )
        options.append(option)

    return options
