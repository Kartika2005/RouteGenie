"""
RouteGenie — Risk Engine / Reliability Calculator
Computes composite risk scores for trip options.
"""

from db.schemas import TripOption


def calculate_risk_score(option: TripOption) -> float:
    """
    Calculate a composite risk score for a trip option (0–1, lower is better).

    Factors:
    - Reliability of the transport mode
    - Surge risk (higher surge = less reliable pricing)
    - Comfort inverse (lower comfort = higher risk of a bad experience)
    - Mode-specific risks
    """
    # Reliability component (inverted: high reliability = low risk)
    reliability_risk = 1.0 - option.reliability_score

    # Surge risk component
    surge_risk = min(1.0, (option.surge_multiplier - 1.0) / 1.5)

    # Comfort component (inverted)
    comfort_risk = 1.0 - (option.comfort_rating / 5.0)

    # Mode-specific risk adjustments
    mode_risk = 0.0
    mode_str = option.mode.value.lower()

    if "auto" in mode_str:
        mode_risk = 0.15  # route uncertainty, no AC
    elif "moto" in mode_str:
        mode_risk = 0.25  # safety concern
    elif "bus" in mode_str:
        mode_risk = 0.10  # schedule unreliability
    elif "multi" in mode_str:
        mode_risk = 0.12  # transfer risk

    # Weighted composite
    risk = (
        0.35 * reliability_risk +
        0.25 * surge_risk +
        0.20 * comfort_risk +
        0.20 * mode_risk
    )

    return round(min(1.0, max(0.0, risk)), 3)


def get_risk_breakdown(option: TripOption) -> dict:
    """
    Return a detailed breakdown of risk factors for a trip option.
    """
    reliability_risk = round(1.0 - option.reliability_score, 3)
    surge_risk = round(min(1.0, (option.surge_multiplier - 1.0) / 1.5), 3)
    comfort_risk = round(1.0 - (option.comfort_rating / 5.0), 3)

    mode_str = option.mode.value.lower()
    if "auto" in mode_str:
        mode_risk = 0.15
        mode_notes = "Auto-rickshaw: route uncertainty, no AC"
    elif "moto" in mode_str:
        mode_risk = 0.25
        mode_notes = "Motorcycle: safety concerns"
    elif "bus" in mode_str:
        mode_risk = 0.10
        mode_notes = "Bus: schedule variability"
    elif "multi" in mode_str:
        mode_risk = 0.12
        mode_notes = "Multi-modal: transfer delays possible"
    else:
        mode_risk = 0.0
        mode_notes = "Standard mode"

    composite = calculate_risk_score(option)

    # Risk band
    if composite < 0.15:
        band = "Very Low"
        color = "#22c55e"
    elif composite < 0.30:
        band = "Low"
        color = "#84cc16"
    elif composite < 0.45:
        band = "Moderate"
        color = "#eab308"
    elif composite < 0.60:
        band = "High"
        color = "#f97316"
    else:
        band = "Very High"
        color = "#ef4444"

    return {
        "composite_score": composite,
        "risk_band": band,
        "color": color,
        "breakdown": {
            "reliability_risk": reliability_risk,
            "surge_risk": surge_risk,
            "comfort_risk": comfort_risk,
            "mode_risk": mode_risk,
        },
        "mode_notes": mode_notes,
        "weights": {
            "reliability": 0.35,
            "surge": 0.25,
            "comfort": 0.20,
            "mode": 0.20,
        },
    }
