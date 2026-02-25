"""
RouteGenie — Booking Execution Agent
Simulates ride booking and stores trip/booking data in memory.
"""

import uuid
from datetime import datetime, timedelta

from db.schemas import (
    TripRecommendation, BookingRequest, BookingRecord, TripOption,
)


# ─── In-Memory Storage ────────────────────────────────────────────
_trips: dict[str, TripRecommendation] = {}
_bookings: dict[str, BookingRecord] = {}


def store_trip(recommendation: TripRecommendation) -> str:
    """Store a trip recommendation for later retrieval."""
    _trips[recommendation.trip_id] = recommendation
    return recommendation.trip_id


def get_trip(trip_id: str) -> TripRecommendation | None:
    """Retrieve a stored trip recommendation."""
    return _trips.get(trip_id)


def get_all_trips() -> list[TripRecommendation]:
    """Get all stored trips (most recent first)."""
    return sorted(_trips.values(), key=lambda t: t.created_at, reverse=True)


def book_trip(booking_req: BookingRequest) -> BookingRecord:
    """
    Simulate booking a ride for a given trip and option.
    """
    trip = _trips.get(booking_req.trip_id)
    if not trip:
        raise ValueError(f"Trip {booking_req.trip_id} not found")

    # Find the selected option
    selected = None
    for opt in trip.options:
        if opt.id == booking_req.option_id:
            selected = opt
            break

    if not selected:
        raise ValueError(f"Option {booking_req.option_id} not found in trip")

    # Calculate departure time
    departure_time = None
    if trip.suggested_departure:
        departure_time = trip.suggested_departure

    # Create booking
    booking = BookingRecord(
        trip_id=booking_req.trip_id,
        option=selected,
        status="confirmed",
        departure_time=departure_time,
        reminder_set=True,
    )

    _bookings[booking.booking_id] = booking
    return booking


def get_booking(booking_id: str) -> BookingRecord | None:
    """Retrieve a booking record."""
    return _bookings.get(booking_id)


def get_all_bookings() -> list[BookingRecord]:
    """Get all bookings (most recent first)."""
    return sorted(_bookings.values(), key=lambda b: b.booked_at, reverse=True)
