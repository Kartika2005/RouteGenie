"""
RouteGenie — Cost vs Time Optimizer Agent
Multi-objective optimization to find cheapest, fastest, and best-balanced options.
"""

from db.schemas import TripOption, TripRequest, WeatherInfo, TrafficInfo
from risk_engine.calculator import calculate_risk_score
from config.settings import ALPHA_COST, BETA_TIME, GAMMA_RISK


def _generate_reasoning(opt: TripOption, req: TripRequest, weather: WeatherInfo, traffic: TrafficInfo, rank_context: str) -> str:
    """Generate human-like reasoning for why this option scored the way it did."""
    reasons = []
    
    # 1. Weather / AQI context
    if weather.condition_code in ["rain", "heavy_rain", "storm"]:
        if "Moto" in opt.mode or "Auto" in opt.mode or opt.mode == "Multi-Modal":
            reasons.append(f"Penalized due to exposed travel during {weather.condition}.")
        elif "Uber" in opt.mode or opt.mode == "Metro":
            reasons.append(f"Favored for providing AC/enclosed shelter during {weather.condition}.")
            
    # 2. Traffic context
    if "traffic" in opt.notes.lower() or "Uber" in opt.mode or "Bus" in opt.mode:
        if traffic.congestion_level in ["heavy", "gridlock"]:
            reasons.append(f"High risk of delays due to {traffic.congestion_level} road traffic.")
            
    # 3. Train / Metro reliability
    if opt.mode in ["Train", "Metro"]:
        reasons.append("High reliability; bypasses road congestion entirely.")

    # 4. Surge pricing
    if opt.surge_multiplier > 1.2:
        reasons.append(f"Cost penalized due to {opt.surge_multiplier}x peak surge pricing.")

    # 5. Ranking context
    if rank_context == "cheapest":
        reasons.append(f"Selected as the absolute lowest cost option (₹{opt.estimated_cost}).")
    elif rank_context == "fastest":
        reasons.append(f"Selected as the quickest route ({opt.estimated_time_minutes} min).")
    elif rank_context == "best_balanced":
        reasons.append(f"Optimal balance of time ({opt.estimated_time_minutes}m) and cost (₹{opt.estimated_cost}) based on your preferences.")
        
    if not reasons:
        reasons.append("Standard route with baseline reliability.")
        
    return " ".join(reasons)


def optimize_options(
    options: list[TripOption],
    request: TripRequest,
    weather: WeatherInfo,
    traffic: TrafficInfo
) -> tuple[TripOption | None, TripOption | None, TripOption | None, TripOption | None, str]:
    """
    Score and rank all trip options.
    Returns (cheapest, fastest, best_balanced, backup, agent_summary).
    """
    if not options:
        return None, None, None, None, "No available routes found."

    # Calculate risk scores for all options
    for opt in options:
        opt.risk_score = calculate_risk_score(opt)

    # Normalize cost and time across all options
    costs = [o.estimated_cost for o in options]
    times = [o.estimated_time_minutes for o in options]

    min_cost, max_cost = min(costs), max(costs)
    min_time, max_time = min(times), max(times)
    cost_range = max_cost - min_cost or 1
    time_range = max_time - min_time or 1

    # Adjust weights based on user preference
    alpha, beta, gamma = ALPHA_COST, BETA_TIME, GAMMA_RISK
    if request.preference == "cheapest":
        alpha, beta, gamma = 0.65, 0.20, 0.15
    elif request.preference == "fastest":
        alpha, beta, gamma = 0.15, 0.65, 0.20
    elif request.preference == "comfortable":
        alpha, beta, gamma = 0.25, 0.25, 0.50

    # Score each option
    scored = []
    for opt in options:
        cost_norm = (opt.estimated_cost - min_cost) / cost_range
        time_norm = (opt.estimated_time_minutes - min_time) / time_range
        risk_penalty = opt.risk_score

        # Lower score is better
        score = alpha * cost_norm + beta * time_norm + gamma * risk_penalty
        scored.append((opt, score))

    # Sort by score (lower = better)
    scored.sort(key=lambda x: x[1])

    # Find cheapest (by cost)
    cheapest = min(options, key=lambda o: o.estimated_cost)
    cheapest.agent_reasoning = _generate_reasoning(cheapest, request, weather, traffic, "cheapest")

    # Find fastest (by time)
    fastest = min(options, key=lambda o: o.estimated_time_minutes)
    fastest.agent_reasoning = _generate_reasoning(fastest, request, weather, traffic, "fastest")

    # Best balanced (by multi-objective score)
    best_balanced = scored[0][0]
    best_balanced.agent_reasoning = _generate_reasoning(best_balanced, request, weather, traffic, "best_balanced")

    # Backup: different mode from best_balanced, next best score
    backup = None
    for opt, _ in scored[1:]:
        if opt.mode != best_balanced.mode:
            backup = opt
            backup.agent_reasoning = _generate_reasoning(backup, request, weather, traffic, "backup")
            break

    if backup is None and len(scored) > 1:
        backup = scored[1][0]
        backup.agent_reasoning = _generate_reasoning(backup, request, weather, traffic, "backup")

    # Generate overarching Agent Summary
    summary = f"I evaluated {len(options)} options for this trip. "
    if weather.condition_code in ["rain", "heavy_rain", "storm"]:
        summary += f"Due to the {weather.condition}, I prioritized enclosed transit. "
    if traffic.congestion_level in ["heavy", "gridlock"]:
        summary += "Given the heavy road congestion, rail-based options scored higher on reliability. "
    summary += f"The recommended route is {best_balanced.provider} {best_balanced.sub_type} as it strikes the best balance of ₹{best_balanced.estimated_cost} and {best_balanced.estimated_time_minutes} minutes."

    return cheapest, fastest, best_balanced, backup, summary
