"""
RouteGenie — Public Transport Agent
Aggregates Metro, Bus, and Train options into TripOptions.
Also creates multi-modal combinations (e.g., Metro + Cab).
"""

from datetime import datetime

from db.schemas import TripOption, TripSegment, TransportMode
from tools.metro_api import get_metro_route
from tools.bus_api import get_bus_estimate
from tools.train_api import get_train_estimate
from tools.maps_api import get_real_route_data
from config.settings import RELIABILITY


def get_public_transport_options(
    origin: str,
    destination: str,
    departure_time: datetime | None = None,
    health_sensitive: bool = False,
    aqi_data: dict | None = None,
) -> list[TripOption]:
    """
    Gather all public transport options and multi-modal combinations.
    """
    options = []

    # --- Metro ---
    metro = get_metro_route(origin, destination, departure_time)
    if metro and metro.get("available"):
        metro_option = TripOption(
            mode=TransportMode.METRO,
            provider="Mumbai Metro",
            sub_type=metro.get("line", "Metro"),
            estimated_cost=metro["fare"],
            estimated_time_minutes=metro["total_time_minutes"],
            distance_km=metro["distance_km"],
            reliability_score=RELIABILITY["Metro"],
            comfort_rating=4.0,
            carbon_footprint="Very Low",
            segments=[
                TripSegment(
                    mode="Walk",
                    from_location=origin,
                    to_location=metro["origin_station"],
                    duration_minutes=metro["walking_origin_minutes"],
                    cost=0,
                    instruction=f"Walk to {metro['origin_station']} station",
                ),
                TripSegment(
                    mode="Metro",
                    from_location=metro["origin_station"],
                    to_location=metro["destination_station"],
                    duration_minutes=metro["travel_time_minutes"],
                    cost=metro["fare"],
                    instruction=f"Take {metro.get('line', 'Metro')} line ({metro['num_stations']} stations)",
                ),
                TripSegment(
                    mode="Walk",
                    from_location=metro["destination_station"],
                    to_location=destination,
                    duration_minutes=metro["walking_dest_minutes"],
                    cost=0,
                    instruction=f"Walk to {destination}",
                ),
            ],
            notes=f"Wait ~{metro['wait_time_minutes']} min | {metro['num_stations']} stations",
            route_coordinates=(
                get_real_route_data(origin, metro["origin_station"]).get("route_coordinates", []) +
                get_real_route_data(metro["origin_station"], metro["destination_station"]).get("route_coordinates", []) +
                get_real_route_data(metro["destination_station"], destination).get("route_coordinates", [])
            ),
        )
        options.append(metro_option)

    # --- Bus ---
    bus = get_bus_estimate(origin, destination, departure_time)
    if bus and bus.get("available"):
        # Downgrade if AQI is bad and user is health-sensitive
        notes = f"Route {bus['route_number']} | Every {bus['frequency_minutes']} min"
        comfort = 2.5
        if bus.get("ac_available"):
            notes += " | AC available"
            comfort = 3.0

        if health_sensitive and aqi_data and aqi_data.get("aqi", 0) > 150:
            if not bus.get("ac_available"):
                notes += " | ⚠️ Poor AQI — prefer AC transport"
                comfort = 1.5

        bus_option = TripOption(
            mode=TransportMode.BUS,
            provider="BEST",
            sub_type=f"Route {bus['route_number']}",
            estimated_cost=bus["fare"],
            estimated_time_minutes=bus["total_time_minutes"],
            distance_km=bus["distance_km"],
            reliability_score=RELIABILITY["Bus"],
            comfort_rating=comfort,
            carbon_footprint="Very Low",
            segments=[
                TripSegment(
                    mode="Walk",
                    from_location=origin,
                    to_location=f"Bus Stop ({bus['from']})",
                    duration_minutes=bus["walking_to_stop_minutes"],
                    cost=0,
                    instruction=f"Walk to bus stop near {bus['from']}",
                ),
                TripSegment(
                    mode="Bus",
                    from_location=bus["from"],
                    to_location=bus["to"],
                    duration_minutes=bus["travel_time_minutes"],
                    cost=bus["fare"],
                    instruction=f"Take BEST bus {bus['route_number']}",
                ),
                TripSegment(
                    mode="Walk",
                    from_location=f"Bus Stop ({bus['to']})",
                    to_location=destination,
                    duration_minutes=bus["walking_from_stop_minutes"],
                    cost=0,
                    instruction=f"Walk to {destination}",
                ),
            ],
            notes=notes,
            route_coordinates=(
                get_real_route_data(origin, bus["from"]).get("route_coordinates", []) +
                get_real_route_data(bus["from"], bus["to"]).get("route_coordinates", []) +
                get_real_route_data(bus["to"], destination).get("route_coordinates", [])
            ),
        )
        options.append(bus_option)

    # --- Train ---
    train = get_train_estimate(origin, destination, departure_time)
    if train and train.get("available"):
        is_transfer = train.get("transfer", False)

        if is_transfer:
            # Two-leg transfer route (e.g., Central → Western at Dadar)
            segments = [
                TripSegment(
                    mode="Walk",
                    from_location=origin,
                    to_location=train["origin_station"],
                    duration_minutes=train["walking_to_station_minutes"],
                    cost=0,
                    instruction=f"Walk/Auto to {train['origin_station']} station",
                ),
                TripSegment(
                    mode="Train",
                    from_location=train["leg1_origin"],
                    to_location=train["leg1_dest"],
                    duration_minutes=train["leg1_time"],
                    cost=round(train["fare"] * 0.6),
                    instruction=f"Take {train['leg1_line']} line ({train['leg1_stations']} stn) to {train['leg1_dest']}",
                ),
                TripSegment(
                    mode="Walk",
                    from_location=train["interchange_station"],
                    to_location=train["interchange_station"],
                    duration_minutes=train["transfer_walk_minutes"],
                    cost=0,
                    instruction=f"Transfer at {train['interchange_station']} — switch to {train['leg2_line']} line",
                ),
                TripSegment(
                    mode="Train",
                    from_location=train["leg2_origin"],
                    to_location=train["leg2_dest"],
                    duration_minutes=train["leg2_time"],
                    cost=round(train["fare"] * 0.4),
                    instruction=f"Take {train['leg2_line']} line ({train['leg2_stations']} stn) to {train['leg2_dest']}",
                ),
                TripSegment(
                    mode="Walk",
                    from_location=train["destination_station"],
                    to_location=destination,
                    duration_minutes=train["walking_from_station_minutes"],
                    cost=0,
                    instruction=f"Walk to {destination}",
                ),
            ]
            route_coords = (
                get_real_route_data(origin, train["origin_station"]).get("route_coordinates", []) +
                get_real_route_data(train["leg1_origin"], train["leg1_dest"]).get("route_coordinates", []) +
                get_real_route_data(train["leg2_origin"], train["leg2_dest"]).get("route_coordinates", []) +
                get_real_route_data(train["destination_station"], destination).get("route_coordinates", [])
            )
            notes = f"Transfer at {train['interchange_station']} | {train['leg1_line']} → {train['leg2_line']} | Crowd: {train.get('crowd_level', 'moderate')}"
        else:
            # Direct single-line route
            segments = [
                TripSegment(
                    mode="Walk",
                    from_location=origin,
                    to_location=train["origin_station"],
                    duration_minutes=train["walking_to_station_minutes"],
                    cost=0,
                    instruction=f"Walk to {train['origin_station']} railway station",
                ),
                TripSegment(
                    mode="Train",
                    from_location=train["origin_station"],
                    to_location=train["destination_station"],
                    duration_minutes=train["travel_time_minutes"],
                    cost=train["fare"],
                    instruction=f"Take {train['line']} line train ({train['num_stations']} stations)",
                ),
                TripSegment(
                    mode="Walk",
                    from_location=train["destination_station"],
                    to_location=destination,
                    duration_minutes=train["walking_from_station_minutes"],
                    cost=0,
                    instruction=f"Walk to {destination}",
                ),
            ]
            route_coords = (
                get_real_route_data(origin, train["origin_station"]).get("route_coordinates", []) +
                get_real_route_data(train["origin_station"], train["destination_station"]).get("route_coordinates", []) +
                get_real_route_data(train["destination_station"], destination).get("route_coordinates", [])
            )
            notes = f"Crowd: {train.get('crowd_level', 'moderate')} | First class: ₹{train.get('first_class_fare', 'N/A')}"

        train_option = TripOption(
            mode=TransportMode.TRAIN,
            provider="Indian Railways",
            sub_type=f"{train['line']} Line",
            estimated_cost=train["fare"],
            estimated_time_minutes=train["total_time_minutes"],
            distance_km=train["distance_km"],
            reliability_score=RELIABILITY["Train"],
            comfort_rating=2.5 if train.get("crowd_level") == "heavy" else 3.0,
            carbon_footprint="Very Low",
            segments=segments,
            notes=notes,
            route_coordinates=route_coords,
        )
        options.append(train_option)

    # --- Multi-Modal: Metro + Auto (last mile) ---
    if metro and metro.get("available"):
        import random
        last_mile_cost = random.uniform(40, 120)
        last_mile_time = random.uniform(5, 15)

        multi_option = TripOption(
            mode=TransportMode.MULTI_MODAL,
            provider="Metro + Auto",
            sub_type="Metro + Auto Rickshaw",
            estimated_cost=round(metro["fare"] + last_mile_cost, 0),
            estimated_time_minutes=round(
                metro["total_time_minutes"] - metro["walking_dest_minutes"] + last_mile_time, 1
            ),
            distance_km=metro["distance_km"] + 3.0,
            reliability_score=0.85,
            comfort_rating=3.5,
            carbon_footprint="Low",
            segments=[
                TripSegment(
                    mode="Walk",
                    from_location=origin,
                    to_location=metro["origin_station"],
                    duration_minutes=metro["walking_origin_minutes"],
                    cost=0,
                    instruction=f"Walk to {metro['origin_station']} station",
                ),
                TripSegment(
                    mode="Metro",
                    from_location=metro["origin_station"],
                    to_location=metro["destination_station"],
                    duration_minutes=metro["travel_time_minutes"],
                    cost=metro["fare"],
                    instruction=f"Take {metro.get('line', 'Metro')} ({metro['num_stations']} stations)",
                ),
                TripSegment(
                    mode="Auto",
                    from_location=metro["destination_station"],
                    to_location=destination,
                    duration_minutes=round(last_mile_time, 1),
                    cost=round(last_mile_cost, 0),
                    instruction=f"Take auto from {metro['destination_station']} to {destination}",
                ),
            ],
            notes="Cheaper alternative with metro backbone + auto last mile",
            route_coordinates=(
                get_real_route_data(origin, metro["origin_station"]).get("route_coordinates", []) +
                get_real_route_data(metro["origin_station"], metro["destination_station"]).get("route_coordinates", []) +
                get_real_route_data(metro["destination_station"], destination).get("route_coordinates", [])
            ),
        )
        options.append(multi_option)

    return options
