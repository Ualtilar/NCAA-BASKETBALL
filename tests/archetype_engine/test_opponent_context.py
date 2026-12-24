import json
import tempfile
from pathlib import Path

from analytics.archetype_engine.opponent_context import (
    iter_enriched_games,
    get_opponent_context,
)


SAMPLE_GAME = {
    "game_id": "401373111",
    "season": "2021-22",
    "game_date": "2021-11-09T20:00Z",
    "espn_status": "STATUS_FINAL",
    "neutral_site": False,
    "teams": [
        {
            "team_id": "265",
            "team_name": "Washington State Cougars",
            "home_away": "home",
            "points": 85,
            "statistics": {
                "field_goals_made": 25,
                "field_goals_attempted": 58,
                "three_pointers_made": 11,
                "three_pointers_attempted": 36,
                "free_throws_made": 24,
                "free_throws_attempted": 30,
                "offensive_rebounds": 19,
                "total_rebounds": 46,
                "total_turnovers": 14,
            },
        },
        {
            "team_id": "2016",
            "team_name": "Alcorn State Braves",
            "home_away": "away",
            "points": 67,
            "statistics": {
                "field_goals_made": 23,
                "field_goals_attempted": 60,
                "three_pointers_made": 4,
                "three_pointers_attempted": 17,
                "free_throws_made": 17,
                "free_throws_attempted": 21,
                "offensive_rebounds": 11,
                "total_rebounds": 27,
                "total_turnovers": 12,
            },
        },
    ],
}


def test_enriched_game_streaming():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "games.jsonl"
        with path.open("w", encoding="utf-8") as file:
            file.write(json.dumps(SAMPLE_GAME) + "\n")
            file.write(json.dumps(SAMPLE_GAME) + "\n")

        games = list(iter_enriched_games(path))

        assert len(games) == 2
        assert games[0]["game_id"] == "401373111"


def test_player_team_matches_opponent():
    player_record = {
        "game_id": "401373111",
        "espn_team_id": "2016",
    }

    result = get_opponent_context(player_record, SAMPLE_GAME)

    assert result is not None
    assert result["team_id"] == "2016"
    assert result["team_name"] == "Alcorn State Braves"
    assert result["opponent_team_id"] == "265"
    assert result["opponent_team_name"] == (
        "Washington State Cougars"
    )
    assert result["opponent_points"] == 85
    assert result["opponent_statistics"]["total_rebounds"] == 46


def test_home_away_and_game_metadata():
    player_record = {
        "game_id": "401373111",
        "espn_team_id": "2016",
    }

    result = get_opponent_context(player_record, SAMPLE_GAME)

    assert result["home_away"] == "away"
    assert result["neutral_site"] is False
    assert result["season"] == "2021-22"
    assert result["game_date"] == "2021-11-09T20:00Z"


def test_unmatched_team_returns_none():
    player_record = {
        "game_id": "401373111",
        "espn_team_id": "9999",
    }

    assert get_opponent_context(
        player_record, SAMPLE_GAME
    ) is None


def test_mismatched_game_returns_none():
    player_record = {
        "game_id": "different_game",
        "espn_team_id": "2016",
    }

    assert get_opponent_context(
        player_record, SAMPLE_GAME
    ) is None


def test_team_ids_are_normalized():
    player_record = {
        "game_id": "401373111",
        "espn_team_id": 2016,
    }

    result = get_opponent_context(player_record, SAMPLE_GAME)

    assert result is not None
    assert result["opponent_team_id"] == "265"


if __name__ == "__main__":
    tests = [
        test_enriched_game_streaming,
        test_player_team_matches_opponent,
        test_home_away_and_game_metadata,
        test_unmatched_team_returns_none,
        test_mismatched_game_returns_none,
        test_team_ids_are_normalized,
    ]

    for test in tests:
        test()
        print(f"PASS: {test.__name__}")

    print(f"\nALL {len(tests)} OPPONENT CONTEXT TESTS PASSED")
