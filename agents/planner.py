"""
RouteGenie — Planner Agent
Parses natural-language trip queries into structured requests
and orchestrates the full multi-agent pipeline.
"""

import re
from datetime import datetime, timedelta

from dateutil import parser as dateutil_parser

from db.schemas import (
    TripQuery, TripRequest, TripRecommendation,
    WeatherInfo, TrafficInfo, SurgeInfo,
)
from agents.ride_agent import get_ride_options
from agents.public_transport_agent import get_public_transport_options
from agents.traffic_agent import assess_traffic
from agents.surge_agent import predict_surge
from agents.optimizer_agent import optimize_options
from agents.booking_agent import store_trip
from tools.weather import get_weather
from tools.aqi import get_aqi
from tools.maps_api import get_real_route_data
from config.settings import DEFAULT_ORIGIN, DEFAULT_BUFFER_MINUTES


# ─── NL Parsing ────────────────────────────────────────────────────

def parse_query(query: str) -> TripRequest:
    """Parse a natural-language trip query into a structured TripRequest."""
    text = query.lower().strip()

    # --- Extract destination ---
    destination = _extract_destination(text)

    # --- Extract origin ---
    origin = _extract_origin(text) or DEFAULT_ORIGIN

    # --- Extract time ---
    desired_arrival = _extract_time(text)

    # --- Extract preference ---
    preference = "balanced"
    if any(w in text for w in ["cheap", "cheapest", "budget", "save money", "lowest cost"]):
        preference = "cheapest"
    elif any(w in text for w in ["fast", "fastest", "quick", "urgent", "rush", "hurry"]):
        preference = "fastest"
    elif any(w in text for w in ["comfort", "comfortable", "premium", "luxury"]):
        preference = "comfortable"

    # --- Health sensitivity ---
    health_sensitive = any(w in text for w in [
        "asthma", "health", "breathing", "allergy", "sensitive",
        "pollution", "air quality",
    ])

    return TripRequest(
        origin=origin,
        destination=destination,
        desired_arrival=desired_arrival,
        preference=preference,
        health_sensitive=health_sensitive,
    )


def _extract_destination(text: str) -> str:
    """Extract destination from query text."""
    # Patterns like "reach X", "go to X", "get to X"
    patterns = [
        r"(?:reach|to|towards|get to|go to|going to|arrive at|heading to)\s+(.+?)(?:\s+(?:by|before|at|tomorrow|today|cheapest|fastest|in|from|around)|\s*$)",
        r"(?:reach|to|towards|get to|go to)\s+(.+?)$",
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            dest = match.group(1).strip().rstrip(".,!?")
            # Clean up common suffixes
            for suffix in ["tomorrow", "today", "cheapest", "fastest", "morning", "evening", "night"]:
                dest = re.sub(rf"\s+{suffix}.*$", "", dest)
            if len(dest) > 2:
                return dest.title()

    # Fallback: look for known landmarks
    from config.settings import LANDMARKS
    for landmark in LANDMARKS:
        if landmark.lower() in text:
            return landmark

    return "Mumbai Airport"


def _extract_origin(text: str) -> str | None:
    """Extract origin from query text."""
    patterns = [
        r"from\s+(.+?)(?:\s+(?:to|reach|by|at|tomorrow|today))",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1).strip().title()
    return None


def _extract_time(text: str) -> datetime | None:
    """Extract desired arrival time from query text."""
    now = datetime.now()

    # Check for "tomorrow"
    is_tomorrow = "tomorrow" in text

    # Try to find time patterns like "7 AM", "7:30 PM", "19:00"
    time_patterns = [
        r"(\d{1,2})\s*(am|pm)",
        r"(\d{1,2}):(\d{2})\s*(am|pm)",
        r"(\d{1,2}):(\d{2})",
        r"by\s+(\d{1,2})\s*(am|pm|o\'?clock)",
        r"before\s+(\d{1,2})\s*(am|pm)",
    ]

    for pattern in time_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                time_str = match.group(0)
                # Clean up for dateutil
                time_str = time_str.replace("by ", "").replace("before ", "")
                parsed = dateutil_parser.parse(time_str, fuzzy=True)

                target = now.replace(
                    hour=parsed.hour,
                    minute=parsed.minute,
                    second=0, microsecond=0,
                )

                if is_tomorrow:
                    target += timedelta(days=1)
                elif target <= now:
                    target += timedelta(days=1)

                return target
            except (ValueError, TypeError):
                continue

    # Default: 2 hours from now
    if is_tomorrow:
        return (now + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)

    return now + timedelta(hours=2)


# ─── Main Orchestration ───────────────────────────────────────────

def plan_trip(query: TripQuery) -> TripRecommendation:
    """
    Main orchestration function.
    Takes a natural-language query and returns a full trip recommendation.
    """
    # Step 1: Parse the query
    request = parse_query(query.query)

    # Step 2: Gather environmental data
    weather_data = get_weather(request.desired_arrival)
    aqi_data = get_aqi(request.desired_arrival)

    weather = WeatherInfo(
        temperature=weather_data["temperature"],
        condition=weather_data["condition"],
        condition_code=weather_data["condition_code"],
        rain_probability=weather_data["rain_probability"],
        humidity=weather_data["humidity"],
        visibility_km=weather_data["visibility_km"],
    )

    # Step 3: Assess traffic
    traffic_data = assess_traffic(
        request.origin, request.destination, request.desired_arrival
    )
    traffic = TrafficInfo(
        delay_factor=traffic_data["delay_factor"],
        congestion_level=traffic_data["congestion_level"],
        estimated_extra_minutes=traffic_data["estimated_extra_minutes"],
    )

    # Step 4: Predict surge
    surge_data = predict_surge(
        request.origin, request.destination, request.desired_arrival
    )
    surge = SurgeInfo(
        current_multiplier=surge_data["current_multiplier"],
        predicted_multiplier=surge_data["predicted_multiplier"],
        surge_level=surge_data["surge_level"],
        surge_risk_pct=surge_data["surge_risk_pct"],
        recommendation=surge_data["recommendation"],
    )

    # Step 5: Get ride options (parallel in concept)
    ride_options = get_ride_options(
        request.origin, request.destination, request.desired_arrival
    )

    # Step 6: Get public transport options
    pt_options = get_public_transport_options(
        request.origin, request.destination, request.desired_arrival,
        health_sensitive=request.health_sensitive,
        aqi_data=aqi_data,
    )

    # Step 7: Combine all options
    all_options = ride_options + pt_options

    # Step 8: Apply traffic adjustments
    for opt in all_options:
        if opt.mode.value.startswith(("Uber", "Ola")):
            opt.estimated_time_minutes = round(
                opt.estimated_time_minutes * traffic.delay_factor, 1
            )

    # Step 9: Optimize
    cheapest, fastest, balanced, backup, agent_summary = optimize_options(
        all_options, request, weather, traffic
    )

    # Step 10: Calculate suggested departure
    if request.desired_arrival:
        buffer = DEFAULT_BUFFER_MINUTES
        travel_time = balanced.estimated_time_minutes if balanced else 60
        departure = request.desired_arrival - timedelta(minutes=travel_time + buffer)
        arrival_buffer = buffer
    else:
        departure = None
        arrival_buffer = 0

    # Step 11: Get main route geometry
    route_data = get_real_route_data(request.origin, request.destination)
    route_coords = route_data.get("route_coordinates", [])

    # Build recommendation
    recommendation = TripRecommendation(
        request=request,
        weather=weather,
        traffic=traffic,
        surge=surge,
        options=all_options,
        cheapest=cheapest,
        fastest=fastest,
        best_balanced=balanced,
        backup=backup,
        suggested_departure=departure,
        arrival_buffer_minutes=arrival_buffer,
        route_coordinates=route_coords,
        agent_summary=agent_summary,
    )

    # Store for later retrieval
    store_trip(recommendation)

    return recommendation
