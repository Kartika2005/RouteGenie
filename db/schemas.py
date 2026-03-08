"""
RouteGenie — Pydantic Schemas
Data models for trip requests, options, recommendations, and bookings.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ─── Enums ─────────────────────────────────────────────────────────

class TransportMode(str, Enum):
    UBER_GO = "Uber Go"
    UBER_PREMIER = "Uber Premier"
    UBER_AUTO = "Uber Auto"
    UBER_MOTO = "Uber Moto"
    OLA_MINI = "Ola Mini"
    OLA_PRIME = "Ola Prime"
    OLA_AUTO = "Ola Auto"
    METRO = "Metro"
    BUS = "Bus"
    TRAIN = "Train"
    MULTI_MODAL = "Multi-Modal"


class SurgeLevel(str, Enum):
    NONE = "None"
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    EXTREME = "Extreme"


class RecommendationType(str, Enum):
    CHEAPEST = "Cheapest"
    FASTEST = "Fastest"
    BEST_BALANCED = "Best Balanced"
    BACKUP = "Backup"


# ─── Request Models ───────────────────────────────────────────────

class TripQuery(BaseModel):
    """Raw natural-language trip request from the user."""
    query: str = Field(..., description="Natural language trip query")


class TripRequest(BaseModel):
    """Parsed, structured trip request."""
    origin: str
    destination: str
    desired_arrival: Optional[datetime] = None
    desired_departure: Optional[datetime] = None
    preference: str = "balanced"  # cheapest | fastest | balanced
    health_sensitive: bool = False


# ─── Data Models ──────────────────────────────────────────────────

class WeatherInfo(BaseModel):
    temperature: float
    condition: str  # clear, rain, fog, storm
    condition_code: str # actual code like 'rain', 'heavy_rain' 
    rain_probability: float  # 0–1
    humidity: float
    visibility_km: float


class TrafficInfo(BaseModel):
    delay_factor: float  # 1.0 = no delay, 1.5 = 50% longer
    congestion_level: str  # low, moderate, heavy, gridlock
    estimated_extra_minutes: float


class SurgeInfo(BaseModel):
    current_multiplier: float
    predicted_multiplier: float
    surge_level: SurgeLevel
    surge_risk_pct: float  # 0–100
    recommendation: str


class TripOption(BaseModel):
    """A single transport option with cost, time, and risk info."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    mode: TransportMode
    provider: str
    sub_type: str
    estimated_cost: float  # ₹
    estimated_time_minutes: float
    distance_km: float
    surge_multiplier: float = 1.0
    surge_risk_pct: float = 0.0
    reliability_score: float = 0.8
    risk_score: float = 0.0  # 0–1, lower is better
    comfort_rating: float = 3.0  # 1–5
    carbon_footprint: str = "Low"
    segments: list[TripSegment] = []
    notes: str = ""
    route_coordinates: list[list[float]] = []
    agent_reasoning: str = ""


class TripSegment(BaseModel):
    """One leg of a multi-modal trip."""
    mode: str
    from_location: str
    to_location: str
    duration_minutes: float
    cost: float
    instruction: str = ""


class TripRecommendation(BaseModel):
    """Complete recommendation returned to the user."""
    trip_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    request: TripRequest
    weather: WeatherInfo
    traffic: TrafficInfo
    surge: SurgeInfo
    options: list[TripOption]
    cheapest: Optional[TripOption] = None
    fastest: Optional[TripOption] = None
    best_balanced: Optional[TripOption] = None
    backup: Optional[TripOption] = None
    suggested_departure: Optional[datetime] = None
    arrival_buffer_minutes: float = 0
    route_coordinates: list[list[float]] = []
    agent_summary: str = ""
    created_at: datetime = Field(default_factory=datetime.now)


# ─── Booking ─────────────────────────────────────────────────────

class BookingRequest(BaseModel):
    trip_id: str
    option_id: str


class BookingRecord(BaseModel):
    booking_id: str = Field(default_factory=lambda: f"BK-{str(uuid.uuid4())[:8].upper()}")
    trip_id: str
    option: TripOption
    status: str = "confirmed"
    booked_at: datetime = Field(default_factory=datetime.now)
    reminder_set: bool = False
    departure_time: Optional[datetime] = None


# ─── Surge Forecast ───────────────────────────────────────────────

class HourlySurge(BaseModel):
    hour: str
    multiplier: float
    risk_pct: float
    level: SurgeLevel


class SurgeForecastResponse(BaseModel):
    origin: str
    destination: str
    forecast: list[HourlySurge]
    recommendation: str
