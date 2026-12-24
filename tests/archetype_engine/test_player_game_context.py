from analytics.archetype_engine.player_game_context import (
    build_player_game_context,
)


def make_game(game_id, date, team_a, team_b):
    return {
        "game_id": game_id,
        "season": "2026-27",
        "game_date": date,
        "espn_status": "STATUS_FINAL",
        "teams": [
            {
                "team_id": str(team_a),
                "team_name": f"Team {team_a}",
                "points": 80,
                "home_away": "home",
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
                "team_id": str(team_b),
                "team_name": f"Team {team_b}",
                "points": 70,
                "home_away": "away",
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


def test_player_game_context_contains_opponent():
    games = [
        make_game("g1", "2026-11-01", 200, 300),
        make_game("g2", "2026-11-10", 100, 200),
    ]

    player = {
        "game_id": "g2",
        "espn_team_id": "100",
        "player_id": "p1",
    }

    result = build_player_game_context(player, games)

    assert result is not None
    assert result["opponent_team_id"] == "200"
    assert result["opponent_ratings"]["games_played"] == 1
    assert result["opponent_difficulty"]["available"] is True
    assert "points_per_40" in result["opponent_difficulty"]["scores"]


def test_cutoff_uses_player_game_date():
    games = [
        make_game("g1", "2026-11-01", 200, 300),
        make_game("g2", "2026-11-10", 100, 200),
        make_game("g3", "2026-11-15", 200, 400),
    ]

    player = {
        "game_id": "g2",
        "espn_team_id": "100",
        "player_id": "p1",
    }

    result = build_player_game_context(player, games)

    assert result["opponent_ratings"]["games_played"] == 1
    assert result["opponent_ratings"]["cutoff_date"] == "2026-11-10"


def test_current_game_is_not_in_pregame_ratings():
    games = [
        make_game("g2", "2026-11-10", 100, 200),
    ]

    player = {
        "game_id": "g2",
        "espn_team_id": "100",
        "player_id": "p1",
    }

    result = build_player_game_context(player, games)

    assert result["opponent_ratings"]["games_played"] == 0
    assert result["opponent_ratings"]["offensive_efficiency"] is None
    assert result["opponent_difficulty"]["available"] is False


def test_unmatched_player_game_returns_none():
    games = [make_game("g1", "2026-11-01", 200, 300)]

    player = {
        "game_id": "missing",
        "espn_team_id": "100",
        "player_id": "p1",
    }

    assert build_player_game_context(player, games) is None




def test_builder_rejects_duplicate_game_ids():
    from analytics.archetype_engine.player_game_context import (
        PlayerGameContextBuilder,
    )

    games = [
        make_game("g1", "2026-11-01", 200, 300),
        make_game("g1", "2026-11-02", 200, 400),
    ]

    try:
        PlayerGameContextBuilder(games, "2026-27")
    except ValueError as exc:
        assert "Duplicate game ID" in str(exc)
    else:
        raise AssertionError("Duplicate game IDs should be rejected")


def test_reusable_builder_matches_single_record_helper():
    from analytics.archetype_engine.player_game_context import (
        PlayerGameContextBuilder,
    )

    games = [
        make_game("g1", "2026-11-01", 200, 300),
        make_game("g2", "2026-11-10", 100, 200),
        make_game("g3", "2026-11-15", 200, 400),
    ]

    player = {
        "game_id": "g2",
        "espn_team_id": "100",
        "player_id": "p1",
    }

    builder = PlayerGameContextBuilder(games, "2026-27")
    reusable_result = builder.build(player)
    standard_result = build_player_game_context(player, games)

    assert reusable_result == standard_result
    assert reusable_result["opponent_team_id"] == "200"
    assert reusable_result["opponent_ratings"]["games_played"] == 1

if __name__ == "__main__":
    tests = [
        test_player_game_context_contains_opponent,
        test_cutoff_uses_player_game_date,
        test_current_game_is_not_in_pregame_ratings,
        test_unmatched_player_game_returns_none,
        test_builder_rejects_duplicate_game_ids,
        test_reusable_builder_matches_single_record_helper,
    ]

    for test in tests:
        test()
        print(f"PASS: {test.__name__}")

    print(f"\nALL {len(tests)} PLAYER-GAME CONTEXT TESTS PASSED")
