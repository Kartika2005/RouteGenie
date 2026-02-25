"""
RouteGenie — BEST Bus Route Simulator
Simulates Mumbai BEST bus routes, frequency, and fare estimation.
"""

import random
from datetime import datetime

from config.settings import BUS_FLAT_FARE
from tools.maps_api import get_distance_km


# ─── Major Bus Routes ──────────────────────────────────────────────
BUS_ROUTES = [
    {"number": "A-1", "from": "Colaba", "to": "CSMT", "via": ["Churchgate", "Fort"]},
    {"number": "83", "from": "Andheri Station", "to": "Goregaon", "via": ["Jogeshwari", "Oshiwara"]},
    {"number": "332", "from": "Bandra", "to": "Kurla", "via": ["BKC", "Kalina"]},
    {"number": "203", "from": "Worli", "to": "Dadar", "via": ["Lower Parel", "Prabhadevi"]},
    {"number": "500", "from": "Borivali", "to": "Andheri", "via": ["Kandivali", "Malad", "Goregaon"]},
    {"number": "AS-4", "from": "Andheri Station", "to": "BKC", "via": ["MIDC", "Marol"]},
    {"number": "321", "from": "Kurla", "to": "CSMT", "via": ["Sion", "Dadar", "Parel"]},
    {"number": "Air-1", "from": "Andheri Station", "to": "Mumbai Airport", "via": ["Sahar Road"]},
    {"number": "Air-2", "from": "Vile Parle", "to": "Mumbai Airport", "via": ["Santacruz"]},
    {"number": "99", "from": "Malad Station", "to": "Goregaon Station", "via": ["Marve Road"]},
]


def find_bus_routes(origin: str, destination: str) -> list[dict]:
    """Find bus routes connecting origin to destination."""
    origin_lower = origin.lower()
    dest_lower = destination.lower()
    matching_routes = []

    for route in BUS_ROUTES:
        all_stops = [route["from"].lower()] + [v.lower() for v in route["via"]] + [route["to"].lower()]

        origin_match = any(origin_lower in stop or stop in origin_lower for stop in all_stops)
        dest_match = any(dest_lower in stop or stop in dest_lower for stop in all_stops)

        if origin_match and dest_match:
            matching_routes.append(route)

    # If no direct match, generate a plausible route
    if not matching_routes:
        matching_routes.append({
            "number": f"{random.randint(100, 999)}",
            "from": origin,
            "to": destination,
            "via": ["Local Stop"],
            "generated": True,
        })

    return matching_routes


def get_bus_estimate(origin: str, destination: str,
                     departure_time: datetime | None = None) -> dict:
    """Get bus travel estimate between two locations."""
    routes = find_bus_routes(origin, destination)
    distance = get_distance_km(origin, destination)

    hour = (departure_time or datetime.now()).hour

    # Frequency depends on time
    if 7 <= hour <= 10 or 17 <= hour <= 20:
        frequency = random.randint(5, 10)
    elif 6 <= hour <= 22:
        frequency = random.randint(10, 20)
    else:
        frequency = random.randint(20, 40)

    # Bus speed in Mumbai: 12-20 km/h
    speed = random.uniform(12, 20)
    travel_time = (distance / speed) * 60
    wait_time = random.uniform(3, frequency)

    # Walking to/from bus stop
    walk_to_stop = random.uniform(3, 10)
    walk_from_stop = random.uniform(3, 10)

    total_time = walk_to_stop + wait_time + travel_time + walk_from_stop

    # Fare: mostly flat or distance-based (₹5–₹25)
    fare = BUS_FLAT_FARE
    if distance > 5:
        fare += (distance - 5) * 2

    best_route = routes[0]

    return {
        "available": True,
        "route_number": best_route["number"],
        "from": best_route["from"],
        "to": best_route["to"],
        "via": best_route.get("via", []),
        "fare": round(fare, 0),
        "distance_km": round(distance, 1),
        "travel_time_minutes": round(travel_time, 1),
        "wait_time_minutes": round(wait_time, 1),
        "walking_to_stop_minutes": round(walk_to_stop, 1),
        "walking_from_stop_minutes": round(walk_from_stop, 1),
        "total_time_minutes": round(total_time, 1),
        "frequency_minutes": frequency,
        "ac_available": best_route["number"].startswith("A") or random.random() > 0.7,
    }
