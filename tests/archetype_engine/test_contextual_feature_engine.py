from analytics.archetype_engine.contextual_feature_engine import (
    build_contextual_game_features,
)


def make_player_record():
    return {
        "player_id": "123",
        "game_id": "401900001",
        "game_date": "2026-12-01T20:00Z",
        "espn_team_id": 150,
        "parsed": {
            "minutes": 30,
            "stats": {
                "PTS": 20, "REB": 5, "AST": 4, "TO": 2,
                "STL": 1, "BLK": 1, "OREB": 2, "DREB": 3, "PF": 2,
            },
            "shooting": {
                "FG": {"made": 7, "attempted": 14},
                "3PT": {"made": 3, "attempted": 6},
                "FT": {"made": 3, "attempted": 4},
            },
            "data_quality": "COMPLETE_BOX_SCORE_WITH_MINUTES",
        },
    }


class AvailableContextBuilder:
    def build(self, player_record):
        return {
            "game_date": player_record["game_date"],
            "opponent_ratings": {
                "games_played": 5,
                "defensive_efficiency": 94.5,
                "offensive_rebound_percentage": 25.0,
            },
        }


class MissingContextBuilder:
    def build(self, player_record):
        return None


def test_context_is_attached():
    result = build_contextual_game_features(
        make_player_record(), AvailableContextBuilder()
    )

    assert result["context_available"] is True
    assert result["opponent_context"]["opponent_ratings"]["games_played"] == 5
    assert result["contextual_adjustments"]["points"]["opponent_rating"] == 94.5


def test_missing_context_preserves_features():
    result = build_contextual_game_features(
        make_player_record(), MissingContextBuilder()
    )

    assert result["context_available"] is False
    assert result["raw_features"]["points"] == 20
    assert result["contextual_features"] == result["raw_features"]
    assert result["opponent_context"] is None


def test_raw_statistics_are_not_modified():
    result = build_contextual_game_features(
        make_player_record(), AvailableContextBuilder()
    )

    assert result["raw_features"]["points"] == 20
    assert result["contextual_features"]["points"] == 20
    assert result["contextual_adjustments"]["points"]["adjustment_applied"] is False


if __name__ == "__main__":
    tests = [
        test_context_is_attached,
        test_missing_context_preserves_features,
        test_raw_statistics_are_not_modified,
    ]

    for test in tests:
        test()
        print(f"PASS: {test.__name__}")

    print(f"\nALL {len(tests)} CONTEXTUAL FEATURE ENGINE TESTS PASSED")


def test_all_contextual_metrics_flow_through_integration():
    result = build_contextual_game_features(
        make_player_record(), AvailableContextBuilder()
    )

    adjustments = result["contextual_adjustments"]

    assert adjustments["points"]["opponent_rating"] == 94.5
    assert adjustments["offensive_rebounds"] is None
    assert adjustments["defensive_rebounds"]["opponent_rating"] == 25.0

    assert result["raw_features"]["rebounds"] == 5
    assert result["contextual_features"] == result["raw_features"]


def test_contextual_output_keeps_raw_and_context_separate():
    result = build_contextual_game_features(
        make_player_record(), AvailableContextBuilder()
    )

    assert "raw_features" in result
    assert "contextual_features" in result
    assert "contextual_adjustments" in result
    assert "opponent_context" in result

    assert result["contextual_features"] is not result["raw_features"]
    assert result["contextual_features"] == result["raw_features"]
