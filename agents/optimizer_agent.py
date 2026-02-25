"""
RouteGenie — Cost vs Time Optimizer Agent
Multi-objective optimization to find cheapest, fastest, and best-balanced options.
"""

from db.schemas import TripOption, TripRequest
from risk_engine.calculator import calculate_risk_score
from config.settings import ALPHA_COST, BETA_TIME, GAMMA_RISK


def optimize_options(
    options: list[TripOption],
    request: TripRequest,
) -> tuple[TripOption | None, TripOption | None, TripOption | None, TripOption | None]:
    """
    Score and rank all trip options.
    Returns (cheapest, fastest, best_balanced, backup).
    """
    if not options:
        return None, None, None, None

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

    # Find fastest (by time)
    fastest = min(options, key=lambda o: o.estimated_time_minutes)

    # Best balanced (by multi-objective score)
    best_balanced = scored[0][0]

    # Backup: different mode from best_balanced, next best score
    backup = None
    for opt, score in scored[1:]:
        if opt.mode != best_balanced.mode:
            backup = opt
            break

    if backup is None and len(scored) > 1:
        backup = scored[1][0]

    return cheapest, fastest, best_balanced, backup
