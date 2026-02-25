"""
RouteGenie — Suburban Railway Simulator
Simulates Mumbai suburban rail (Western, Central, Harbour) schedules and fares.
"""

import random
from datetime import datetime

from config.settings import TRAIN_BASE_FARE, TRAIN_FARE_PER_ZONE
from tools.maps_api import get_distance_km


# ─── Railway Lines ──────────────────────────────────────────────────
RAILWAY_LINES = {
    "Western": {
        "stations": [
            "Churchgate", "Marine Lines", "Charni Road", "Grant Road",
            "Mumbai Central", "Mahalaxmi", "Lower Parel", "Prabhadevi",
            "Dadar", "Matunga Road", "Mahim", "Bandra", "Khar Road",
            "Santacruz", "Vile Parle", "Andheri", "Jogeshwari",
            "Goregaon", "Malad", "Kandivali", "Borivali",
            "Dahisar", "Mira Road", "Bhayandar", "Naigaon", "Vasai Road", "Virar"
        ],
        "frequency_peak": 3,
        "frequency_offpeak": 8,
    },
    "Central": {
        "stations": [
            "CSMT", "Masjid", "Sandhurst Road", "Byculla",
            "Chinchpokli", "Currey Road", "Parel", "Dadar",
            "Matunga", "Sion", "Kurla", "Vidyavihar",
            "Ghatkopar", "Vikhroli", "Kanjurmarg", "Bhandup",
            "Nahur", "Mulund", "Thane", "Kalwa", "Dombivli",
            "Kalyan"
        ],
        "frequency_peak": 4,
        "frequency_offpeak": 10,
    },
    "Harbour": {
        "stations": [
            "CSMT", "Masjid", "Sandhurst Road", "Dockyard Road",
            "Reay Road", "Cotton Green", "Sewri", "Wadala Road",
            "GTB Nagar", "Chunabhatti", "Kurla", "Tilak Nagar",
            "Chembur", "Govandi", "Mankhurd", "Vashi",
            "Sanpada", "Juinagar", "Nerul", "Seawoods", "CBD Belapur",
            "Kharghar", "Mansarovar", "Khandeshwar", "Panvel"
        ],
        "frequency_peak": 6,
        "frequency_offpeak": 12,
    },
}


def find_train_route(origin: str, destination: str) -> dict | None:
    """Find a train route between two locations."""
    origin_lower = origin.lower()
    dest_lower = destination.lower()

    for line_name, line_data in RAILWAY_LINES.items():
        stations_lower = [s.lower() for s in line_data["stations"]]

        origin_idx = None
        dest_idx = None

        for i, station in enumerate(stations_lower):
            if origin_lower in station or station in origin_lower:
                origin_idx = i
            if dest_lower in station or station in dest_lower:
                dest_idx = i

        if origin_idx is not None and dest_idx is not None:
            stations = line_data["stations"]
            num_stations = abs(dest_idx - origin_idx)
            return {
                "line": line_name,
                "origin_station": stations[origin_idx],
                "destination_station": stations[dest_idx],
                "num_stations": num_stations,
                "stations_list": stations[min(origin_idx, dest_idx):max(origin_idx, dest_idx) + 1],
                "frequency_peak": line_data["frequency_peak"],
                "frequency_offpeak": line_data["frequency_offpeak"],
            }

    return None


def get_train_estimate(origin: str, destination: str,
                       departure_time: datetime | None = None) -> dict:
    """Get train travel estimate between two locations."""
    route = find_train_route(origin, destination)
    hour = (departure_time or datetime.now()).hour

    if route:
        num_stations = route["num_stations"]
        # ~2-3 min per station
        travel_time = num_stations * random.uniform(2, 3.5)

        # Wait time based on frequency
        is_peak = (7 <= hour <= 11) or (17 <= hour <= 21)
        freq = route["frequency_peak"] if is_peak else route["frequency_offpeak"]
        wait_time = random.uniform(1, freq)

        # Walk to station
        walk_to = random.uniform(5, 15)
        walk_from = random.uniform(5, 15)

        total_time = walk_to + wait_time + travel_time + walk_from

        # Fare by zone
        zones = max(1, num_stations // 4)
        fare = TRAIN_BASE_FARE + zones * TRAIN_FARE_PER_ZONE

        return {
            "available": True,
            "line": route["line"],
            "origin_station": route["origin_station"],
            "destination_station": route["destination_station"],
            "num_stations": num_stations,
            "fare": round(fare, 0),
            "travel_time_minutes": round(travel_time, 1),
            "wait_time_minutes": round(wait_time, 1),
            "walking_to_station_minutes": round(walk_to, 1),
            "walking_from_station_minutes": round(walk_from, 1),
            "total_time_minutes": round(total_time, 1),
            "frequency_minutes": freq,
            "crowd_level": "heavy" if is_peak else "moderate",
            "first_class_fare": round(fare * 3, 0),
        }
    else:
        # No direct route — estimate
        distance = get_distance_km(origin, destination)
        travel_time = (distance / 40) * 60
        walk_to = random.uniform(10, 20)
        walk_from = random.uniform(10, 20)
        total_time = walk_to + random.uniform(5, 10) + travel_time + walk_from
        fare = TRAIN_BASE_FARE + int(distance / 3) * TRAIN_FARE_PER_ZONE

        return {
            "available": False,
            "reason": "No direct train route found",
            "estimated_fare": round(fare, 0),
            "estimated_total_time": round(total_time, 1),
            "suggestion": "Consider Metro or Bus for this route",
        }
