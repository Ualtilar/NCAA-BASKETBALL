ADJUSTABLE_METRICS = {
    "points": "defensive_efficiency",
    "effective_field_goal_percentage": (
        "opponent_effective_field_goal_percentage"
    ),
    "true_shooting_percentage": (
        "opponent_effective_field_goal_percentage"
    ),
    "offensive_rebounds": "defensive_rebound_percentage",
    "defensive_rebounds": "offensive_rebound_percentage",
}


def calculate_contextual_features(game_features, opponent_ratings):
    """Attach opponent context without modifying observed player statistics."""
    result = {
        "raw_features": dict(game_features),
        "contextual_adjustments": {},
        "contextual_features": dict(game_features),
        "context_available": False,
    }

    if not opponent_ratings or opponent_ratings.get("games_played", 0) <= 0:
        return result

    result["context_available"] = True
    result["opponent_rating_games"] = opponent_ratings["games_played"]

    for metric, rating_key in ADJUSTABLE_METRICS.items():
        raw_value = game_features.get(metric)
        rating = opponent_ratings.get(rating_key)

        if raw_value is None or rating is None:
            result["contextual_adjustments"][metric] = None
            continue

        result["contextual_adjustments"][metric] = {
            "raw_value": raw_value,
            "opponent_rating": rating,
            "opponent_rating_key": rating_key,
            "adjustment_applied": False,
            "reason": (
                "Context recorded; calibrated adjustment not yet established."
            ),
        }

    return result
