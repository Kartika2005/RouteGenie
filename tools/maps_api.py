"""
RouteGenie — OpenStreetMap / OSRM API Implementation
Provides directions, real distance, and duration using OSRM, 
with OpenStreetMap Nominatim for geocoding.
"""

import math
import random
import json
import urllib.request
import urllib.parse
from datetime import datetime

from config.settings import LANDMARKS


def _resolve_location(name: str) -> tuple[float, float]:
    """Resolve a location name to lat/lng using LANDMARKS cache or Nominatim API."""
    name_lower = name.lower().strip()
    # 1. Check local predefined landmarks first (fastest, prevents API bans)
    for landmark, coords in LANDMARKS.items():
        if name_lower in landmark.lower() or landmark.lower() in name_lower:
            return coords
            
    # 2. Fallback: Search Nominatim (ensure Maharashtra/India context)
    query = urllib.parse.quote(name + ", Maharashtra, India")
    url = f"https://nominatim.openstreetmap.org/search?q={query}&format=json&limit=1"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'RouteGenie/1.0'})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())
        if data and len(data) > 0:
            return (float(data[0]['lat']), float(data[0]['lon']))
    except Exception as e:
        print(f"Geocoding error for '{name}': {e}")
        
    # 3. Last resort fallback
    base = LANDMARKS["Andheri Station"]
    return (base[0] + random.uniform(-0.05, 0.05),
            base[1] + random.uniform(-0.05, 0.05))


_ROUTE_CACHE = {}

def get_real_route_data(origin: str, destination: str) -> dict:
    """Gets real driving distance and duration from OSRM."""
    cache_key = f"{origin.lower()}_{destination.lower()}"
    if cache_key in _ROUTE_CACHE:
        return _ROUTE_CACHE[cache_key]

    o = _resolve_location(origin)
    d = _resolve_location(destination)
    # OSRM expects: lon,lat. Ask for full overview with geojson to get the polyline.
    url = f"http://router.project-osrm.org/route/v1/driving/{o[1]},{o[0]};{d[1]},{d[0]}?overview=full&geometries=geojson"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'RouteGenie/1.0'})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())
            
        if data.get("code") == "Ok" and data.get("routes"):
            route = data["routes"][0]
            distance_km = route["distance"] / 1000.0
            duration_min = route["duration"] / 60.0
            
            # OSRM returns [lon, lat]. Leaflet frontend expects [lat, lon]
            coords = []
            if "geometry" in route and "coordinates" in route["geometry"]:
                coords = [[c[1], c[0]] for c in route["geometry"]["coordinates"]]
                
            res = {
                "distance_km": round(distance_km, 1),
                "duration_min": round(duration_min, 1),
                "route_coordinates": coords
            }
            _ROUTE_CACHE[cache_key] = res
            return res
    except Exception as e:
        print(f"OSRM API error: {e}")
        
    # Haversine fallback if OSRM is down
    dist = _haversine(o[0], o[1], d[0], d[1]) * 1.3
    res = {
        "distance_km": round(dist, 1),
        "duration_min": round(dist / 30.0 * 60, 1),  # assuming 30km/h avg speed
        "route_coordinates": [[o[0], o[1]], [d[0], d[1]]]  # Straight line fallback
    }
    _ROUTE_CACHE[cache_key] = res
    return res


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def get_distance_km(origin: str, destination: str) -> float:
    """Get distance in km."""
    return get_real_route_data(origin, destination)["distance_km"]


def get_travel_time_minutes(distance_km: float, mode: str = "car") -> float:
    """Estimate base travel time for different modes based on distance."""
    speeds = {
        "car": 35.0,     # km/h in Mumbai baseline
        "auto": 25.0,
        "bike": 40.0,
        "bus": 20.0,
        "train": 45.0,
        "metro": 40.0,
        "walk": 5.0,
    }
    speed = speeds.get(mode, 30.0)
    return round((distance_km / speed) * 60, 1)


def get_traffic_delay_factor(origin: str, destination: str,
                              departure_time: datetime | None = None) -> dict:
    """
    Apply real OSRM base data with heuristic traffic multipliers, 
    since OSRM public API lacks real-time traffic.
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
    
    # Get REAL base distance and duration from OSRM
    route_data = get_real_route_data(origin, destination)
    distance = route_data["distance_km"]
    base_time = route_data["duration_min"]
    
    extra_minutes = round(base_time * (delay_factor - 1), 1)

    return {
        "delay_factor": delay_factor,
        "congestion_level": congestion,
        "estimated_extra_minutes": extra_minutes,
        "base_time_minutes": base_time,
        "distance_km": distance,
    }


def get_directions(origin: str, destination: str) -> dict:
    """Get directions wrapper."""
    o = _resolve_location(origin)
    d = _resolve_location(destination)
    route_data = get_real_route_data(origin, destination)
    distance = route_data["distance_km"]

    return {
        "origin": {"name": origin, "lat": o[0], "lng": o[1]},
        "destination": {"name": destination, "lat": d[0], "lng": d[1]},
        "distance_km": distance,
        "steps": [
            f"Head towards {destination}",
            f"Continue for {distance:.1f} km",
            f"Arrive at {destination}",
        ],
    }
