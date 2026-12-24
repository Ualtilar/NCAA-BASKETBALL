from analytics.archetype_engine.season_opponent_ratings import (
    get_pregame_team_ratings,
)
from analytics.archetype_engine.opponent_context import (
    get_opponent_context,
)


def make_game(game_id, date, team_a_id, team_b_id, season="2026-27"):
    return {
        "game_id": game_id,
        "season": season,
        "game_date": date,
        "espn_status": "STATUS_FINAL",
        "teams": [
            {
                "team_id": str(team_a_id),
                "team_name": f"Team {team_a_id}",
                "home_away": "home",
                "points": 80,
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
                "team_id": str(team_b_id),
                "team_name": f"Team {team_b_id}",
                "home_away": "away",
                "points": 70,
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


def test_player_opponent_identification():
    game = make_game("g1", "2026-11-10", 100, 200)

    player_record = {
        "game_id": "g1",
        "espn_team_id": "100",
        "team_name": "Team 100",
    }

    context = get_opponent_context(player_record, game)

    assert context is not None
    assert context["opponent_team_id"] == "200"


def test_opponent_pregame_ratings_attached():
    prior_game = make_game("g0", "2026-11-01", 200, 300)
    current_game = make_game("g1", "2026-11-10", 100, 200)

    player_record = {
        "game_id": "g1",
        "espn_team_id": "100",
        "team_name": "Team 100",
    }

    context = get_opponent_context(player_record, current_game)
    assert context is not None

    ratings = get_pregame_team_ratings(
        [prior_game, current_game],
        season="2026-27",
        team_id=context["opponent_team_id"],
        cutoff_date=current_game["game_date"],
    )

    assert ratings is not None
    assert ratings["games_played"] == 1
    assert ratings["offensive_efficiency"] is not None
    assert ratings["defensive_efficiency"] is not None


def test_no_prior_opponent_games_returns_no_rating():
    current_game = make_game("g1", "2026-11-10", 100, 200)

    player_record = {
        "game_id": "g1",
        "espn_team_id": "100",
        "team_name": "Team 100",
    }

    context = get_opponent_context(player_record, current_game)

    ratings = get_pregame_team_ratings(
        [current_game],
        season="2026-27",
        team_id=context["opponent_team_id"],
        cutoff_date=current_game["game_date"],
    )

    assert ratings["games_played"] == 0
    assert ratings["offensive_efficiency"] is None
    assert ratings["defensive_efficiency"] is None

def test_opponent_rating_does_not_use_future_games():
    future_game = make_game("g2", "2026-11-15", 200, 300)

    ratings = get_pregame_team_ratings(
        [future_game],
        season="2026-27",
        team_id="200",
        cutoff_date="2026-11-10",
    )

    assert ratings["games_played"] == 0
    assert ratings["offensive_efficiency"] is None


def test_previous_season_does_not_affect_opponent_rating():
    previous_season = make_game(
        "old", "2026-03-01", 200, 300, season="2025-26"
    )

    ratings = get_pregame_team_ratings(
        [previous_season],
        season="2026-27",
        team_id="200",
        cutoff_date="2026-11-10",
    )

    assert ratings["games_played"] == 0
    assert ratings["offensive_efficiency"] is None


if __name__ == "__main__":
    tests = [
        test_player_opponent_identification,
        test_opponent_pregame_ratings_attached,
        test_no_prior_opponent_games_returns_no_rating,
        test_opponent_rating_does_not_use_future_games,
        test_previous_season_does_not_affect_opponent_rating,
    ]

    for test in tests:
        test()
        print(f"PASS: {test.__name__}")

    print(f"\nALL {len(tests)} PLAYER-OPPONENT CONTEXT TESTS PASSED")







