"""
RouteGenie — Suburban Railway Simulator
Simulates Mumbai suburban rail (Western, Central, Harbour) schedules and fares.
"""

import random
from datetime import datetime

from config.settings import TRAIN_BASE_FARE, TRAIN_FARE_PER_ZONE
from tools.maps_api import get_real_route_data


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

# ─── Interchange Stations (shared between lines) ────────────────────
INTERCHANGE_STATIONS = {
    "Dadar": ["Western", "Central"],
    "Kurla": ["Central", "Harbour"],
    "CSMT": ["Central", "Harbour"],
}


def _find_closest_train_station(location: str, line_data: dict) -> int:
    """Heuristic logic to match real world location names to nearby railway stations."""
    loc_lower = location.lower()
    
    # Keyword map for major non-station locations
    proximity_map = {
        "juhu": "vile parle",
        "bkc": "kurla",
        "powai": "kanjurmarg",
        "colaba": "churchgate",
        "nariman": "churchgate",
        "panchpakhadi": "thane",
        "airport": "andheri",
        "marine": "marine lines",
        "marines": "marine lines",
    }
    
    # Check if a keyword overrides the location
    for kw, station in proximity_map.items():
        if kw in loc_lower:
            loc_lower = station
            break

    stations_lower = [s.lower() for s in line_data["stations"]]
    for i, station in enumerate(stations_lower):
        if loc_lower in station or station in loc_lower:
            return i
            
    # No match on this line
    return None


def _find_station_on_line(location: str, line_name: str) -> int | None:
    """Find the index of a location on a specific line, or None."""
    line_data = RAILWAY_LINES.get(line_name)
    if not line_data:
        return None
    return _find_closest_train_station(location, line_data)


def find_train_route(origin: str, destination: str) -> dict | None:
    """Find a direct single-line train route."""
    for line_name, line_data in RAILWAY_LINES.items():
        origin_idx = _find_closest_train_station(origin, line_data)
        dest_idx = _find_closest_train_station(destination, line_data)

        if origin_idx is not None and dest_idx is not None and origin_idx != dest_idx:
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


def find_transfer_route(origin: str, destination: str) -> dict | None:
    """
    Find a two-leg train route with a transfer at an interchange station.
    Example: Thane (Central) → Dadar → Marine Lines (Western)
    """
    for interchange, lines in INTERCHANGE_STATIONS.items():
        for line_a in lines:
            for line_b in lines:
                if line_a == line_b:
                    continue
                origin_idx = _find_station_on_line(origin, line_a)
                dest_idx = _find_station_on_line(destination, line_b)
                interchange_idx_a = _find_station_on_line(interchange, line_a)
                interchange_idx_b = _find_station_on_line(interchange, line_b)

                if (origin_idx is not None and dest_idx is not None and
                        interchange_idx_a is not None and interchange_idx_b is not None and
                        origin_idx != interchange_idx_a and dest_idx != interchange_idx_b):
                    stations_a = RAILWAY_LINES[line_a]["stations"]
                    stations_b = RAILWAY_LINES[line_b]["stations"]
                    leg1_stations = abs(interchange_idx_a - origin_idx)
                    leg2_stations = abs(dest_idx - interchange_idx_b)
                    return {
                        "transfer": True,
                        "interchange": interchange,
                        "leg1": {
                            "line": line_a,
                            "origin_station": stations_a[origin_idx],
                            "destination_station": interchange,
                            "num_stations": leg1_stations,
                            "frequency_peak": RAILWAY_LINES[line_a]["frequency_peak"],
                            "frequency_offpeak": RAILWAY_LINES[line_a]["frequency_offpeak"],
                        },
                        "leg2": {
                            "line": line_b,
                            "origin_station": interchange,
                            "destination_station": stations_b[dest_idx],
                            "num_stations": leg2_stations,
                            "frequency_peak": RAILWAY_LINES[line_b]["frequency_peak"],
                            "frequency_offpeak": RAILWAY_LINES[line_b]["frequency_offpeak"],
                        },
                        "total_stations": leg1_stations + leg2_stations,
                    }
    return None


def get_train_estimate(origin: str, destination: str,
                       departure_time: datetime | None = None) -> dict:
    """Get train travel estimate between two locations based on real distance."""
    route = find_train_route(origin, destination)
    hour = (departure_time or datetime.now()).hour
    is_peak = (7 <= hour <= 11) or (17 <= hour <= 21)

    # Real-world base context
    route_data = get_real_route_data(origin, destination)
    real_distance = route_data["distance_km"]

    if route:
        num_stations = max(2, int(real_distance / 2.0))
        travel_time = num_stations * 2.5
        freq = route["frequency_peak"] if is_peak else route["frequency_offpeak"]
        wait_time = random.uniform(1, freq)
        walk_to = random.uniform(5, 12)
        walk_from = random.uniform(5, 12)
        total_time = walk_to + wait_time + travel_time + walk_from
        zones = max(1, num_stations // 4)
        fare = TRAIN_BASE_FARE + zones * TRAIN_FARE_PER_ZONE

        return {
            "available": True,
            "line": route["line"],
            "origin_station": route["origin_station"],
            "destination_station": route["destination_station"],
            "num_stations": num_stations,
            "fare": round(fare, 0),
            "distance_km": real_distance,
            "travel_time_minutes": round(travel_time, 1),
            "wait_time_minutes": round(wait_time, 1),
            "walking_to_station_minutes": round(walk_to, 1),
            "walking_from_station_minutes": round(walk_from, 1),
            "total_time_minutes": round(total_time, 1),
            "frequency_minutes": freq,
            "crowd_level": "heavy" if is_peak else "moderate",
            "first_class_fare": round(fare * 3, 0),
        }

    # --- Try cross-line transfer ---
    transfer = find_transfer_route(origin, destination)
    if transfer:
        leg1 = transfer["leg1"]
        leg2 = transfer["leg2"]
        total_stations = transfer["total_stations"]
        num_stations = max(2, int(real_distance / 2.0))
        travel_time_1 = leg1["num_stations"] * 2.5
        travel_time_2 = leg2["num_stations"] * 2.5
        transfer_walk = random.uniform(3, 6)  # platform change walk

        freq1 = leg1["frequency_peak"] if is_peak else leg1["frequency_offpeak"]
        freq2 = leg2["frequency_peak"] if is_peak else leg2["frequency_offpeak"]
        wait_1 = random.uniform(1, freq1)
        wait_2 = random.uniform(1, freq2)
        walk_to = random.uniform(5, 12)
        walk_from = random.uniform(5, 12)

        total_time = walk_to + wait_1 + travel_time_1 + transfer_walk + wait_2 + travel_time_2 + walk_from
        zones = max(1, total_stations // 4)
        fare = TRAIN_BASE_FARE + zones * TRAIN_FARE_PER_ZONE

        return {
            "available": True,
            "transfer": True,
            "interchange": transfer["interchange"],
            "line": f"{leg1['line']} → {leg2['line']}",
            "origin_station": leg1["origin_station"],
            "destination_station": leg2["destination_station"],
            "interchange_station": transfer["interchange"],
            "leg1_line": leg1["line"],
            "leg1_origin": leg1["origin_station"],
            "leg1_dest": transfer["interchange"],
            "leg1_stations": leg1["num_stations"],
            "leg1_time": round(travel_time_1, 1),
            "leg2_line": leg2["line"],
            "leg2_origin": transfer["interchange"],
            "leg2_dest": leg2["destination_station"],
            "leg2_stations": leg2["num_stations"],
            "leg2_time": round(travel_time_2, 1),
            "transfer_walk_minutes": round(transfer_walk, 1),
            "num_stations": total_stations,
            "fare": round(fare, 0),
            "distance_km": real_distance,
            "travel_time_minutes": round(travel_time_1 + travel_time_2, 1),
            "wait_time_minutes": round(wait_1 + wait_2, 1),
            "walking_to_station_minutes": round(walk_to, 1),
            "walking_from_station_minutes": round(walk_from, 1),
            "total_time_minutes": round(total_time, 1),
            "frequency_minutes": max(freq1, freq2),
            "crowd_level": "heavy" if is_peak else "moderate",
            "first_class_fare": round(fare * 3, 0),
        }

    # --- No route at all ---
    travel_time = real_distance / 0.8
    walk_to = random.uniform(8, 15)
    walk_from = random.uniform(8, 15)
    total_time = walk_to + random.uniform(5, 10) + travel_time + walk_from
    fare = TRAIN_BASE_FARE + int(real_distance / 3) * TRAIN_FARE_PER_ZONE

    return {
        "available": False,
        "reason": "No direct train route found",
        "estimated_fare": round(fare, 0),
        "estimated_total_time": round(total_time, 1),
        "suggestion": "Consider Metro or Bus for this route",
    }
