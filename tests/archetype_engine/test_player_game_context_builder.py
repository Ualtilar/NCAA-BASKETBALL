from analytics.archetype_engine.player_game_context import (
    PlayerGameContextBuilder,
    build_player_game_context,
)
from tests.archetype_engine.test_player_game_context import make_game


def test_builder_matches_legacy_function():
    games = [
        make_game("g1", "2026-11-01", 200, 300),
        make_game("g2", "2026-11-10", 100, 200),
        make_game("g3", "2026-11-15", 200, 400),
    ]

    builder = PlayerGameContextBuilder(games, "2026-27")

    players = [
        {"game_id": "g2", "espn_team_id": "100", "player_id": "p1"},
        {"game_id": "g3", "espn_team_id": "200", "player_id": "p2"},
    ]

    for player in players:
        expected = build_player_game_context(player, games)
        actual = builder.build(player)
        assert actual == expected


def test_builder_reuses_game_index():
    games = [
        make_game("g1", "2026-11-01", 200, 300),
        make_game("g2", "2026-11-10", 100, 200),
    ]

    builder = PlayerGameContextBuilder(games, "2026-27")

    assert len(builder.games_by_id) == 2
    assert builder.games_by_id["g2"]["game_id"] == "g2"

    player = {
        "game_id": "g2",
        "espn_team_id": "100",
        "player_id": "p1",
    }

    first = builder.build(player)
    second = builder.build(player)

    assert first == second


if __name__ == "__main__":
    test_builder_matches_legacy_function()
    print("PASS: builder matches legacy function")

    test_builder_reuses_game_index()
    print("PASS: builder reuses game index")

    print("\nALL 2 BUILDER TESTS PASSED")
