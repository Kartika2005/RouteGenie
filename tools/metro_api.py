"""
RouteGenie — Mumbai Metro Schedule Simulator
Simulates metro line schedules, station lookup, and fare estimation.
"""

import random
from datetime import datetime, timedelta

from config.settings import METRO_BASE_FARE, METRO_FARE_PER_STATION
from tools.maps_api import get_real_route_data

# ─── Metro Lines ────────────────────────────────────────────────────
METRO_LINES = {
    "Line 1 (Blue)": {
        "stations": [
            "Versova", "D.N. Nagar", "Azad Nagar", "Andheri",
            "Western Express Highway", "Chakala", "Airport Road",
            "Marol Naka", "Saki Naka", "Asalpha", "Jagruti Nagar",
            "Ghatkopar"
        ],
        "frequency_minutes": 4,
        "operating_hours": (5, 23),
    },
    "Line 2A (Yellow)": {
        "stations": [
            "Dahisar East", "Anand Nagar", "Poisar", "Magathane",
            "Dahanukarwadi", "Kandivali", "Borivali"
        ],
        "frequency_minutes": 6,
        "operating_hours": (6, 22),
    },
    "Line 3 (Aqua)": {
        "stations": [
            "Cuffe Parade", "Vidhan Bhavan", "Churchgate",
            "Hutatma Chowk", "CSMT", "Kalbadevi", "Girgaon",
            "Grant Road", "Mahalaxmi", "Science Museum",
            "Acharya Atre Chowk", "Worli", "Siddhivinayak",
            "Dadar", "Dharavi", "BKC", "Vidyanagari",
            "Santa Cruz", "Airport T1", "Sahar Road",
            "Airport T2", "Marol Naka", "MIDC",
            "SEEPZ", "Aarey Colony"
        ],
        "frequency_minutes": 5,
        "operating_hours": (5, 24),
    },
}


def find_nearest_station(location: str) -> dict:
    """Find the nearest metro station to a given location."""
    loc_lower = location.lower()

    # Direct match check
    for line_name, line_data in METRO_LINES.items():
        for station in line_data["stations"]:
            if station.lower() in loc_lower or loc_lower in station.lower():
                return {
                    "station": station,
                    "line": line_name,
                    "walking_minutes": round(random.uniform(2, 8), 1),
                }

    # Proximity-based fallback
    proximity_map = {
        "airport": ("Airport T2", "Line 3 (Aqua)"),
        "andheri": ("Andheri", "Line 1 (Blue)"),
        "bkc": ("BKC", "Line 3 (Aqua)"),
        "dadar": ("Dadar", "Line 3 (Aqua)"),
        "churchgate": ("Churchgate", "Line 3 (Aqua)"),
        "csmt": ("CSMT", "Line 3 (Aqua)"),
        "borivali": ("Borivali", "Line 2A (Yellow)"),
        "ghatkopar": ("Ghatkopar", "Line 1 (Blue)"),
        "worli": ("Worli", "Line 3 (Aqua)"),
        "powai": ("SEEPZ", "Line 3 (Aqua)"),
        "kurla": ("BKC", "Line 3 (Aqua)"),
        "santa cruz": ("Santa Cruz", "Line 3 (Aqua)"),
        "lower parel": ("Mahalaxmi", "Line 3 (Aqua)"),
    }

    for keyword, (station, line) in proximity_map.items():
        if keyword in loc_lower:
            return {
                "station": station,
                "line": line,
                "walking_minutes": round(random.uniform(5, 15), 1),
            }

    # Default fallback
    return {
        "station": "Andheri",
        "line": "Line 1 (Blue)",
        "walking_minutes": round(random.uniform(10, 20), 1),
    }


def get_metro_route(origin: str, destination: str,
                    departure_time: datetime | None = None) -> dict | None:
    """
    Get metro route between two locations tied directly to OSRM geometry length.
    """
    origin_station = find_nearest_station(origin)
    dest_station = find_nearest_station(destination)
    
    # Real-world base context
    route_data = get_real_route_data(origin, destination)
    real_distance = route_data["distance_km"]

    # Metro lines space stations about 1.2 to 1.5km apart
    calculated_num_stations = max(2, int(real_distance / 1.3))

    if origin_station["line"] == dest_station["line"]:
        line = METRO_LINES[origin_station["line"]]
        
        # Override abstract list math with physical distance mapping
        num_stations = calculated_num_stations
        
        # Consistent travel time (metro assumes ~35 km/h average) -> 1.7 minutes per km
        travel_time = real_distance * 1.7
        fare = METRO_BASE_FARE + num_stations * METRO_FARE_PER_STATION

        # Next train timing
        freq = line["frequency_minutes"]
        wait_time = random.uniform(1, freq)

        total_time = (
            origin_station["walking_minutes"]
            + wait_time
            + travel_time
            + dest_station["walking_minutes"]
        )

        return {
            "available": True,
            "origin_station": origin_station["station"],
            "destination_station": dest_station["station"],
            "line": origin_station["line"],
            "num_stations": num_stations,
            "fare": round(fare, 0),
            "distance_km": real_distance,
            "travel_time_minutes": round(travel_time, 1),
            "wait_time_minutes": round(wait_time, 1),
            "walking_origin_minutes": origin_station["walking_minutes"],
            "walking_dest_minutes": dest_station["walking_minutes"],
            "total_time_minutes": round(total_time, 1),
            "frequency_minutes": freq,
        }
    else:
        # Cross-line transfer
        num_stations = calculated_num_stations
        
        fare = METRO_BASE_FARE * 2 + num_stations * METRO_FARE_PER_STATION
        travel_time = real_distance * 1.8 + 5  # +5 for transfer penalty
        wait_time = random.uniform(3, 8)
        
        total_time = (
            origin_station["walking_minutes"]
            + wait_time
            + travel_time
            + dest_station["walking_minutes"]
        )

        return {
            "available": True,
            "origin_station": origin_station["station"],
            "destination_station": dest_station["station"],
            "line": f"{origin_station['line']} → {dest_station['line']}",
            "num_stations": num_stations,
            "fare": round(fare, 0),
            "distance_km": real_distance,
            "travel_time_minutes": round(travel_time, 1),
            "wait_time_minutes": round(wait_time, 1),
            "walking_origin_minutes": origin_station["walking_minutes"],
            "walking_dest_minutes": dest_station["walking_minutes"],
            "total_time_minutes": round(total_time, 1),
            "transfer_required": True,
            "frequency_minutes": 6,
        }

