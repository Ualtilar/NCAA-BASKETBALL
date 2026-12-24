from analytics.archetype_engine.data_adapter import (
    iter_player_game_records,
)
from analytics.archetype_engine.season_data_loader import (
    load_season_games,
)
from analytics.archetype_engine.player_game_context import (
    PlayerGameContextBuilder,
)


def test_real_season_player_game_integration():
    season_games = load_season_games("2026-27")
    builder = PlayerGameContextBuilder(
        season_games,
        "2026-27",
    )

    season_game_ids = set(builder.games_by_id)

    checked = 0
    matched = 0
    rated = 0
    unmatched = 0

    for player in iter_player_game_records(
        start_date="2026-12-01",
        end_date="2026-12-15",
    ):
        if str(player["game_id"]) not in season_game_ids:
            continue

        if not player["completed"]:
            continue

        checked += 1
        context = builder.build(player)

        if context is None:
            unmatched += 1
        else:
            matched += 1

            assert context["season"] == "2026-27"
            assert context["game_id"] == str(player["game_id"])
            assert context["opponent_team_id"] is not None

            if context["opponent_ratings_available"]:
                rated += 1
                assert context["opponent_rating_games"] > 0

        if matched >= 100:
            break

    print("PLAYER-GAME RECORDS CHECKED:", checked)
    print("CONTEXT MATCHED:", matched)
    print("OPPONENT RATINGS AVAILABLE:", rated)
    print("UNMATCHED:", unmatched)

    assert checked >= 100
    assert matched == 100
    assert rated == 100
    assert unmatched == 0


if __name__ == "__main__":
    test_real_season_player_game_integration()
    print("\nOPTIMIZED REAL SEASON INTEGRATION PASSED")
