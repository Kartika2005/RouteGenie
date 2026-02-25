"""
RouteGenie — FastAPI Application
Autonomous Urban Mobility Decision & Booking System
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from db.schemas import (
    TripQuery, TripRecommendation,
    BookingRequest, BookingRecord,
    SurgeForecastResponse, HourlySurge,
)
from agents.planner import plan_trip
from agents.booking_agent import book_trip, get_trip, get_all_trips, get_all_bookings
from agents.surge_agent import get_surge_forecast
from agents.reminder_agent import generate_reminder
from risk_engine.calculator import get_risk_breakdown

# ─── App ───────────────────────────────────────────────────────────

app = FastAPI(
    title="RouteGenie",
    description="Autonomous Urban Mobility Decision & Booking System — "
                "Multi-agent AI that compares ride-hailing, public transport, "
                "and multi-modal routes to find the cheapest, fastest, and "
                "best-balanced travel option in Mumbai.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Health ────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "service": "RouteGenie", "version": "1.0.0"}


# ─── Plan Trip ─────────────────────────────────────────────────────

@app.post("/plan-trip", response_model=TripRecommendation)
def api_plan_trip(query: TripQuery):
    """
    Main endpoint: takes a natural-language trip query and returns
    a full recommendation with cheapest, fastest, and best-balanced options.
    """
    try:
        recommendation = plan_trip(query)
        return recommendation
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Get Trip ──────────────────────────────────────────────────────

@app.get("/trip/{trip_id}")
def api_get_trip(trip_id: str):
    """Retrieve a stored trip recommendation by ID."""
    trip = get_trip(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    return trip


# ─── Trip History ──────────────────────────────────────────────────

@app.get("/trips")
def api_get_trips():
    """Get all trip recommendations (most recent first)."""
    trips = get_all_trips()
    return {"trips": trips, "count": len(trips)}


# ─── Book ──────────────────────────────────────────────────────────

@app.post("/book", response_model=BookingRecord)
def api_book(req: BookingRequest):
    """Simulate booking a ride for a given trip and option."""
    try:
        booking = book_trip(req)
        return booking
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ─── Bookings History ─────────────────────────────────────────────

@app.get("/bookings")
def api_get_bookings():
    """Get all bookings."""
    bookings = get_all_bookings()
    return {"bookings": bookings, "count": len(bookings)}


# ─── Reminder ──────────────────────────────────────────────────────

@app.get("/reminder/{booking_id}")
def api_get_reminder(booking_id: str):
    """Get reminder details for a booking."""
    from agents.booking_agent import get_booking
    booking = get_booking(booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    return generate_reminder(booking)


# ─── Surge Forecast ───────────────────────────────────────────────

@app.get("/surge-forecast")
def api_surge_forecast(origin: str = "Andheri", destination: str = "Airport"):
    """
    Get surge pricing forecast for the next 2 hours.
    Returns 15-minute interval predictions.
    """
    forecast_data = get_surge_forecast(origin, destination, hours=2)

    forecast_items = []
    for item in forecast_data:
        forecast_items.append(HourlySurge(
            hour=item["time"],
            multiplier=item["multiplier"],
            risk_pct=item["risk_pct"],
            level=item["level"],
        ))

    # Find optimal booking window
    best = min(forecast_data, key=lambda x: x["multiplier"])
    if best["multiplier"] < 1.3:
        rec = f"✅ Best time to book: {best['time']} (surge {best['multiplier']}x)"
    else:
        rec = f"⚡ Surge expected all windows. Lowest at {best['time']} ({best['multiplier']}x)"

    return SurgeForecastResponse(
        origin=origin,
        destination=destination,
        forecast=forecast_items,
        recommendation=rec,
    )


# ─── Risk Analysis ────────────────────────────────────────────────

@app.get("/risk/{trip_id}/{option_id}")
def api_risk_analysis(trip_id: str, option_id: str):
    """Get detailed risk breakdown for a specific trip option."""
    trip = get_trip(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")

    for opt in trip.options:
        if opt.id == option_id:
            return get_risk_breakdown(opt)

    raise HTTPException(status_code=404, detail="Option not found")
