from analytics.archetype_engine.feature_engine import (
    calculate_game_features,
)
from analytics.archetype_engine.contextual_adjustment import (
    calculate_contextual_features,
)


def build_contextual_game_features(player_record, context_builder):
    """
    Combine a player's raw game features with pregame opponent context.

    Raw player statistics remain unchanged. Opponent context is attached
    separately and no uncalibrated statistical adjustment is applied.
    """
    if not isinstance(player_record, dict):
        raise TypeError("player_record must be a dictionary")

    if "parsed" not in player_record:
        raise ValueError("player_record must contain parsed box-score data")

    raw_features = calculate_game_features(player_record["parsed"])

    context = context_builder.build(player_record)

    opponent_ratings = (
        context["opponent_ratings"]
        if context is not None
        else None
    )

    contextual = calculate_contextual_features(
        raw_features,
        opponent_ratings,
    )

    return {
        "player_id": player_record.get("player_id"),
        "game_id": str(player_record.get("game_id")),
        "game_date": (
            context["game_date"] if context else player_record.get("game_date")
        ),
        "raw_features": contextual["raw_features"],
        "contextual_features": contextual["contextual_features"],
        "contextual_adjustments": contextual["contextual_adjustments"],
        "context_available": contextual["context_available"],
        "opponent_difficulty": (
            context.get("opponent_difficulty")
            if context else {"scores": {}, "rating_ranks": {}, "available": False}
        ),
        "opponent_ratings": opponent_ratings,
        "opponent_context": context,
    }
