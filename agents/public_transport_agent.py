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
            distance_km=metro.get("num_stations", 5) * 1.2,  # approx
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
        )
        options.append(bus_option)

    # --- Train ---
    train = get_train_estimate(origin, destination, departure_time)
    if train and train.get("available"):
        train_option = TripOption(
            mode=TransportMode.TRAIN,
            provider="Indian Railways",
            sub_type=f"{train['line']} Line",
            estimated_cost=train["fare"],
            estimated_time_minutes=train["total_time_minutes"],
            distance_km=train.get("num_stations", 5) * 2.0,
            reliability_score=RELIABILITY["Train"],
            comfort_rating=2.5 if train.get("crowd_level") == "heavy" else 3.0,
            carbon_footprint="Very Low",
            segments=[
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
            ],
            notes=f"Crowd: {train.get('crowd_level', 'moderate')} | First class: ₹{train.get('first_class_fare', 'N/A')}",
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
            distance_km=metro.get("num_stations", 5) * 1.2 + 3,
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
        )
        options.append(multi_option)

    return options
