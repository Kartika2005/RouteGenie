"""
RouteGenie — Central Configuration
Optimizer weights, surge thresholds, Mumbai landmarks, and defaults.
"""

# ─── Optimizer Weights ──────────────────────────────────────────────
# Score = α × CostNorm + β × TimeNorm + γ × RiskPenalty
ALPHA_COST = 0.40
BETA_TIME = 0.35
GAMMA_RISK = 0.25

# ─── Surge Thresholds ──────────────────────────────────────────────
SURGE_LOW_THRESHOLD = 1.2
SURGE_MEDIUM_THRESHOLD = 1.5
SURGE_HIGH_THRESHOLD = 2.0

# ─── Mumbai Landmarks (lat, lng) ───────────────────────────────────
LANDMARKS = {
    "Mumbai Airport": (19.0896, 72.8656),
    "CSMT": (18.9398, 72.8354),
    "Bandra Station": (19.0544, 72.8402),
    "Andheri Station": (19.1197, 72.8464),
    "Dadar Station": (19.0178, 72.8478),
    "Churchgate": (18.9322, 72.8264),
    "Borivali Station": (19.2307, 72.8567),
    "Thane Station": (19.1860, 72.9758),
    "Navi Mumbai": (19.0330, 73.0297),
    "Powai": (19.1176, 72.9060),
    "BKC": (19.0650, 72.8693),
    "Lower Parel": (18.9932, 72.8313),
    "Juhu": (19.0883, 72.8263),
    "Worli": (19.0096, 72.8173),
    "Malad Station": (19.1875, 72.8485),
    "Goregaon Station": (19.1656, 72.8489),
    "Kurla Station": (19.0726, 72.8794),
    "Chembur": (19.0522, 72.8930),
    "Vashi": (19.0771, 72.9987),
}

# ─── Default Trip Settings ─────────────────────────────────────────
DEFAULT_ORIGIN = "Andheri Station"
DEFAULT_BUFFER_MINUTES = 30  # arrival buffer before deadline

# ─── Transport Modes ──────────────────────────────────────────────
RIDE_HAILING_TYPES = [
    {"provider": "Uber", "type": "Go", "base_fare": 50, "per_km": 12, "per_min": 1.5},
    {"provider": "Uber", "type": "Premier", "base_fare": 90, "per_km": 18, "per_min": 2.0},
    {"provider": "Uber", "type": "Auto", "base_fare": 30, "per_km": 9, "per_min": 1.0},
    {"provider": "Uber", "type": "Moto", "base_fare": 20, "per_km": 5, "per_min": 0.5},
    {"provider": "Ola", "type": "Mini", "base_fare": 60, "per_km": 11, "per_min": 1.5},
    {"provider": "Ola", "type": "Prime", "base_fare": 100, "per_km": 17, "per_min": 2.0},
    {"provider": "Ola", "type": "Auto", "base_fare": 25, "per_km": 8, "per_min": 1.0},
]

# ─── Public Transport Fares ────────────────────────────────────────
METRO_FARE_PER_STATION = 10   # ₹ approx
METRO_BASE_FARE = 10
BUS_FLAT_FARE = 15
TRAIN_FARE_PER_ZONE = 5
TRAIN_BASE_FARE = 10

# ─── Reliability Scores (0–1, higher = more reliable) ─────────────
RELIABILITY = {
    "Uber": 0.85,
    "Ola": 0.82,
    "Metro": 0.95,
    "Bus": 0.65,
    "Train": 0.90,
    "Auto": 0.70,
    "Moto": 0.60,
}
