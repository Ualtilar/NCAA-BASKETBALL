from analytics.archetype_engine.contextual_adjustment import (
    ADJUSTABLE_METRICS,
    calculate_contextual_features,
)


def test_missing_context():
    features = {"points": 20, "assists": 5}
    result = calculate_contextual_features(features, None)

    assert result["context_available"] is False
    assert result["contextual_features"] == features


def test_available_context_preserves_raw_statistics():
    features = {"points": 20, "assists": 5}
    ratings = {"games_played": 8, "defensive_efficiency": 94.5}

    result = calculate_contextual_features(features, ratings)

    assert result["context_available"] is True
    assert result["opponent_rating_games"] == 8
    assert result["raw_features"] == features
    assert result["contextual_features"] == features
    assert result["contextual_adjustments"]["points"]["raw_value"] == 20
    assert result["contextual_adjustments"]["points"]["opponent_rating"] == 94.5
    assert result["contextual_adjustments"]["points"]["adjustment_applied"] is False


def test_zero_prior_games():
    features = {"points": 18}
    ratings = {"games_played": 0, "defensive_efficiency": 90}

    result = calculate_contextual_features(features, ratings)

    assert result["context_available"] is False
    assert result["raw_features"] == features


def test_missing_opponent_metric():
    features = {"points": 18}
    ratings = {"games_played": 5, "defensive_efficiency": None}

    result = calculate_contextual_features(features, ratings)

    assert result["context_available"] is True
    assert result["contextual_adjustments"]["points"] is None
    assert result["raw_features"] == features


def test_context_metric_mappings():
    assert ADJUSTABLE_METRICS == {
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


def test_all_contextual_metrics_record_correct_ratings():
    features = {
        "points": 20,
        "effective_field_goal_percentage": 0.55,
        "true_shooting_percentage": 0.58,
        "offensive_rebounds": 3,
        "defensive_rebounds": 5,
        "rebounds": 8,
    }

    ratings = {
        "games_played": 8,
        "defensive_efficiency": 95.0,
        "opponent_effective_field_goal_percentage": 0.48,
        "defensive_rebound_percentage": 0.72,
        "offensive_rebound_percentage": 0.28,
    }

    result = calculate_contextual_features(features, ratings)

    for metric, rating_key in ADJUSTABLE_METRICS.items():
        adjustment = result["contextual_adjustments"][metric]
        assert adjustment["opponent_rating"] == ratings[rating_key]
        assert adjustment["opponent_rating_key"] == rating_key
        assert adjustment["adjustment_applied"] is False

    assert result["contextual_features"] == features
    assert result["contextual_features"]["rebounds"] == 8


def test_missing_context_rating_is_not_treated_as_zero():
    features = {
        "points": 20,
        "offensive_rebounds": 3,
    }

    ratings = {
        "games_played": 5,
        "defensive_efficiency": 95.0,
        "defensive_rebound_percentage": None,
    }

    result = calculate_contextual_features(features, ratings)

    assert result["contextual_adjustments"]["points"] is not None
    assert result["contextual_adjustments"]["offensive_rebounds"] is None


if __name__ == "__main__":
    tests = [
        test_missing_context,
        test_available_context_preserves_raw_statistics,
        test_zero_prior_games,
        test_missing_opponent_metric,
        test_context_metric_mappings,
        test_all_contextual_metrics_record_correct_ratings,
        test_missing_context_rating_is_not_treated_as_zero,
    ]

    for test in tests:
        test()
        print(f"PASS: {test.__name__}")

    print(f"\nALL {len(tests)} CONTEXTUAL ADJUSTMENT TESTS PASSED")
