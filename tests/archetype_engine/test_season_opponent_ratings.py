from analytics.archetype_engine.season_opponent_ratings import (
    get_pregame_team_ratings,
)


def make_game(game_id, season, date, home_points=80, away_points=70,
              status="STATUS_FINAL"):
    return {
        "game_id": game_id,
        "season": season,
        "game_date": date,
        "espn_status": status,
        "teams": [
            {
                "team_id": "A",
                "team_name": "Team A",
                "home_away": "home",
                "points": home_points,
                "statistics": {
                    "field_goals_made": 30,
                    "field_goals_attempted": 60,
                    "three_pointers_made": 8,
                    "three_pointers_attempted": 20,
                    "free_throws_made": 12,
                    "free_throws_attempted": 15,
                    "offensive_rebounds": 10,
                    "total_rebounds": 40,
                    "total_turnovers": 12,
                },
            },
            {
                "team_id": "B",
                "team_name": "Team B",
                "home_away": "away",
                "points": away_points,
                "statistics": {
                    "field_goals_made": 25,
                    "field_goals_attempted": 60,
                    "three_pointers_made": 5,
                    "three_pointers_attempted": 18,
                    "free_throws_made": 15,
                    "free_throws_attempted": 20,
                    "offensive_rebounds": 8,
                    "total_rebounds": 32,
                    "total_turnovers": 15,
                },
            },
        ],
    }


def test_only_current_season_games_count():
    games = [
        make_game("old", "2025-26", "2026-02-01"),
        make_game("current", "2026-27", "2026-11-01"),
    ]

    result = get_pregame_team_ratings(
        games, "2026-27", "A", "2026-11-10"
    )

    assert result["games_played"] == 1


def test_future_games_are_excluded():
    games = [
        make_game("past", "2026-27", "2026-11-01"),
        make_game("future", "2026-27", "2026-11-15"),
    ]

    result = get_pregame_team_ratings(
        games, "2026-27", "A", "2026-11-10"
    )

    assert result["games_played"] == 1


def test_same_date_games_are_excluded():
    games = [
        make_game("past", "2026-27", "2026-11-01"),
        make_game("same", "2026-27", "2026-11-10"),
    ]

    result = get_pregame_team_ratings(
        games, "2026-27", "A", "2026-11-10"
    )

    assert result["games_played"] == 1


def test_incomplete_games_are_excluded():
    games = [
        make_game("final", "2026-27", "2026-11-01"),
        make_game(
            "incomplete", "2026-27", "2026-11-05",
            status="STATUS_IN_PROGRESS",
        ),
    ]

    result = get_pregame_team_ratings(
        games, "2026-27", "A", "2026-11-10"
    )

    assert result["games_played"] == 1


def test_rating_metrics_are_present():
    games = [
        make_game("past", "2026-27", "2026-11-01"),
    ]

    result = get_pregame_team_ratings(
        games, "2026-27", "A", "2026-11-10"
    )

    assert result["offensive_efficiency"] is not None
    assert result["defensive_efficiency"] is not None
    assert result["effective_field_goal_percentage"] is not None
    assert result["offensive_rebound_percentage"] is not None
    assert result["turnover_rate"] is not None
    assert result["point_differential_per_game"] == 10


def test_no_prior_games_returns_no_rating():
    games = [
        make_game("future", "2026-27", "2026-11-15"),
    ]

    result = get_pregame_team_ratings(
        games, "2026-27", "A", "2026-11-10"
    )

    assert result["games_played"] == 0
    assert result["offensive_efficiency"] is None
    assert result["defensive_efficiency"] is None


if __name__ == "__main__":
    tests = [
        test_only_current_season_games_count,
        test_future_games_are_excluded,
        test_same_date_games_are_excluded,
        test_incomplete_games_are_excluded,
        test_rating_metrics_are_present,
        test_no_prior_games_returns_no_rating,
    ]

    for test in tests:
        test()
        print(f"PASS: {test.__name__}")

    print(f"\nALL {len(tests)} SEASON RATING TESTS PASSED")


def test_opponent_effective_field_goal_percentage():
    games = [make_game("past", "2026-27", "2026-11-01")]

    result = get_pregame_team_ratings(
        games, "2026-27", "A", "2026-11-10"
    )

    # Team B shooting against Team A:
    # (25 FGM + 0.5 * 5 3PM) / 60 FGA
    assert abs(
        result["opponent_effective_field_goal_percentage"]
        - (27.5 / 60)
    ) < 1e-9


def test_defensive_rebound_percentage():
    games = [make_game("past", "2026-27", "2026-11-01")]

    result = get_pregame_team_ratings(
        games, "2026-27", "A", "2026-11-10"
    )

    # Team A defensive rebounds = 40 - 10 = 30.
    # Opportunities = opponent OREB (8) + Team A missed FGs (60 - 30).
    assert abs(
        result["defensive_rebound_percentage"] - (30 / 38)
    ) < 1e-9
