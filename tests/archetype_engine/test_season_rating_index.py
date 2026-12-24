from analytics.archetype_engine.season_rating_index import (
    SeasonRatingIndex,
)
from analytics.archetype_engine.season_opponent_ratings import (
    get_pregame_team_ratings,
)


def make_game(game_id, game_date, team_a, team_b):
    def make_team(team_id, points, home_away):
        return {
            "team_id": str(team_id),
            "team_name": f"Team {team_id}",
            "points": points,
            "home_away": home_away,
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
        }

    return {
        "game_id": game_id,
        "season": "2026-27",
        "game_date": game_date,
        "espn_status": "STATUS_FINAL",
        "teams": [
            make_team(team_a, 80, "home"),
            make_team(team_b, 70, "away"),
        ],
    }


def test_index_matches_original_ratings():
    games = [
        make_game("g1", "2026-11-01", 200, 300),
        make_game("g2", "2026-11-05", 100, 200),
        make_game("g3", "2026-11-10", 200, 400),
        make_game("g4", "2026-11-15", 300, 200),
    ]

    index = SeasonRatingIndex(games, "2026-27")

    for team_id in ("100", "200", "300", "400"):
        for cutoff in (
            "2026-11-01",
            "2026-11-05",
            "2026-11-10",
            "2026-11-15",
            "2026-11-20",
        ):
            expected = get_pregame_team_ratings(
                games,
                "2026-27",
                team_id,
                cutoff,
            )

            actual = index.get_team_ratings(
                team_id,
                cutoff,
            )

            assert actual == expected, (
                team_id,
                cutoff,
                actual,
                expected,
            )


def test_same_date_games_are_excluded():
    games = [
        make_game("g1", "2026-11-01", 200, 300),
        make_game("g2", "2026-11-05", 100, 200),
        make_game("g3", "2026-11-05", 200, 400),
    ]

    index = SeasonRatingIndex(games, "2026-27")

    result = index.get_team_ratings(
        "200",
        "2026-11-05",
    )

    assert result["games_played"] == 1


def test_seasons_are_isolated():
    games = [
        make_game("g1", "2026-11-01", 200, 300),
        {
            **make_game("g2", "2026-11-02", 200, 400),
            "season": "2025-26",
        },
    ]

    index = SeasonRatingIndex(games, "2026-27")

    result = index.get_team_ratings(
        "200",
        "2026-11-10",
    )

    assert result["games_played"] == 1


def test_no_prior_games_returns_empty_ratings():
    games = [
        make_game("g1", "2026-11-01", 200, 300),
    ]

    index = SeasonRatingIndex(games, "2026-27")

    result = index.get_team_ratings(
        "200",
        "2026-11-01",
    )

    assert result["games_played"] == 0
    assert result["offensive_efficiency"] is None




def test_all_team_ratings_includes_teams_without_prior_games():
    games = [
        make_game("g1", "2026-11-01", 200, 300),
        make_game("g2", "2026-11-10", 400, 500),
    ]
    index = SeasonRatingIndex(games, "2026-27")

    ratings = index.get_all_team_ratings("2026-11-05")

    assert set(ratings) == {"200", "300", "400", "500"}
    assert ratings["200"]["games_played"] == 1
    assert ratings["400"]["games_played"] == 0


def test_defensive_turnover_rate_measures_opponent_turnovers_forced():
    game = make_game("g1", "2026-11-01", 200, 300)
    game["teams"][0]["statistics"]["total_turnovers"] = 8
    game["teams"][1]["statistics"]["total_turnovers"] = 20

    index = SeasonRatingIndex([game], "2026-27")
    indexed = index.get_team_ratings("200", "2026-11-02")
    original = get_pregame_team_ratings(
        [game], "2026-27", "200", "2026-11-02"
    )

    opponent_possessions = (
        60 - 10 + 20 + 0.44 * 15
    )
    expected = 20 / opponent_possessions

    assert abs(indexed["defensive_turnover_rate"] - expected) < 1e-12
    assert abs(original["defensive_turnover_rate"] - expected) < 1e-12
    assert indexed["turnover_rate"] == original["turnover_rate"]
    assert indexed["turnover_rate"] != indexed["defensive_turnover_rate"]


def test_incomplete_games_are_skipped():
    game = make_game("g1", "2026-11-01", 200, 300)
    game["teams"][0]["statistics"]["field_goals_made"] = None

    index = SeasonRatingIndex([game], "2026-27")

    result = index.get_team_ratings(
        "200",
        "2026-11-10",
    )

    assert result["games_played"] == 0


if __name__ == "__main__":
    tests = [
        test_index_matches_original_ratings,
        test_same_date_games_are_excluded,
        test_seasons_are_isolated,
        test_no_prior_games_returns_empty_ratings,
        test_incomplete_games_are_skipped,
        test_defensive_turnover_rate_measures_opponent_turnovers_forced,
    ]

    for test in tests:
        test()
        print(f"PASS: {test.__name__}")

    print(f"\nALL {len(tests)} SEASON RATING INDEX TESTS PASSED")
