from analytics.archetype_engine.feature_engine import (
    safe_divide,
    calculate_game_features,
    aggregate_player_features,
)


def make_game(
    quality="COMPLETE_BOX_SCORE_WITH_MINUTES",
    minutes=30,
    stats=None,
    shooting=None,
):
    default_stats = {
        "PTS": 20, "REB": 5, "AST": 4, "TO": 2,
        "STL": 1, "BLK": 1, "OREB": 2, "DREB": 3, "PF": 2,
    }
    default_shooting = {
        "FG": {"made": 7, "attempted": 14},
        "3PT": {"made": 3, "attempted": 6},
        "FT": {"made": 3, "attempted": 4},
    }
    if stats:
        default_stats.update(stats)
    if shooting:
        default_shooting.update(shooting)

    return {
        "minutes": minutes,
        "stats": default_stats,
        "shooting": default_shooting,
        "data_quality": quality,
    }


def test_safe_divide():
    assert safe_divide(10, 2) == 5
    assert safe_divide(10, 0) is None
    assert safe_divide(None, 2) is None


def test_single_game_metrics():
    result = calculate_game_features(make_game())
    assert result["field_goal_percentage"] == 0.5
    assert result["three_point_percentage"] == 0.5
    assert result["free_throw_percentage"] == 0.75
    assert result["effective_field_goal_percentage"] == 0.6071428571428571
    assert result["assist_to_turnover_ratio"] == 2
    assert result["points_per_40"] == 20 * 40 / 30
    assert result["turnovers_per_40"] == 2 * 40 / 30
    assert result["steals_per_40"] == 1 * 40 / 30
    assert result["blocks_per_40"] == 1 * 40 / 30
    assert result["defensive_rebounds_per_40"] == 3 * 40 / 30


def test_missing_values_are_not_zero():
    result = aggregate_player_features([make_game(stats={"STL": None})])
    assert result["totals"]["steals"] is None
    assert result["averages"]["steals_per_game"] is None
    assert result["metric_coverage"]["steals"] == 0


def test_ratio_uses_paired_samples():
    first = make_game()
    second = make_game(shooting={"FG": {"made": None, "attempted": 10}})
    result = aggregate_player_features([first, second])
    assert result["ratio_sample_counts"]["field_goal_percentage"] == 1
    assert result["metrics"]["field_goal_percentage"] == 0.5


def test_zero_attempt_percentage_is_missing():
    result = aggregate_player_features([
        make_game(shooting={"FG": {"made": 0, "attempted": 0}})
    ])
    assert result["metrics"]["field_goal_percentage"] is None
    assert result["ratio_sample_counts"]["field_goal_percentage"] == 1


def test_dnp_and_roster_only_excluded():
    result = aggregate_player_features([
        make_game(quality="DNP"),
        make_game(quality="ROSTER_ONLY_FINAL"),
        make_game(),
    ])
    assert result["games_total"] == 3
    assert result["games_with_performance_data"] == 1
    assert result["games_excluded"] == 2
    assert result["totals"]["points"] == 20


def test_per_40_uses_paired_samples():
    result = aggregate_player_features([
        make_game(minutes=30),
        make_game(minutes=None, stats={"PTS": 10}),
    ])
    assert result["ratio_sample_counts"]["points_per_40"] == 1
    assert result["metrics"]["points_per_40"] == 20 * 40 / 30


def test_empty_input():
    result = aggregate_player_features([])
    assert result["games_total"] == 0
    assert result["games_with_performance_data"] == 0
    assert result["metrics"]["field_goal_percentage"] is None
    assert result["metric_coverage"]["points"] == 0
    assert result["totals"]["points"] is None


def test_games_with_minutes_count():
    result = aggregate_player_features([
        make_game(minutes=30),
        make_game(minutes=None),
        make_game(quality="DNP", minutes=None),
    ])
    assert result["games_with_performance_data"] == 2
    assert result["games_with_minutes"] == 1


def test_game_metadata_is_preserved():
    game = make_game()
    game["game_id"] = "401920001"
    game["game_date"] = "2026-12-15T20:00Z"
    feature = aggregate_player_features([game])["game_features"][0]
    assert feature["game_id"] == "401920001"
    assert feature["game_date"] == "2026-12-15T20:00Z"


def test_missing_game_metadata_remains_none():
    feature = aggregate_player_features([make_game()])["game_features"][0]
    assert feature["game_id"] is None
    assert feature["game_date"] is None



def test_direct_metrics_are_exposed_to_scoring_pipeline():
    result = aggregate_player_features([
        make_game(stats={
            "PTS": 20,
            "REB": 8,
            "AST": 4,
            "TO": 2,
            "STL": 1,
            "BLK": 2,
            "OREB": 3,
            "DREB": 5,
            "PF": 2,
        }),
        make_game(stats={
            "PTS": 10,
            "REB": 4,
            "AST": 2,
            "TO": 0,
            "STL": 0,
            "BLK": 0,
            "OREB": 1,
            "DREB": 3,
            "PF": 4,
        }),
    ])

    metrics = result["metrics"]

    expected = {
        "points": 15,
        "rebounds": 6,
        "assists": 3,
        "turnovers": 1,
        "steals": 0.5,
        "blocks": 1,
        "offensive_rebounds": 2,
        "defensive_rebounds": 4,
        "personal_fouls": 3,
        "turnovers_per_40": 1.3333333333333333,
        "steals_per_40": 0.6666666666666666,
        "blocks_per_40": 1.3333333333333333,
        "defensive_rebounds_per_40": 5.333333333333333,
    }

    for metric, value in expected.items():
        assert metrics[metric] == value, (
            f"{metric}: expected {value}, got {metrics.get(metric)}"
        )


def test_direct_metrics_preserve_missing_and_zero_values():
    result = aggregate_player_features([
        make_game(stats={
            "BLK": 0,
            "DREB": None,
            "TO": 0,
        }),
        make_game(stats={
            "BLK": 2,
            "DREB": None,
            "TO": None,
        }),
    ])

    metrics = result["metrics"]

    assert metrics["blocks"] == 1
    assert metrics["defensive_rebounds"] is None
    assert metrics["turnovers"] == 0

def test_minutes_per_game_is_exposed_and_assist_percentage_is_team_dependent():
    game = calculate_game_features(make_game(minutes=30))
    assert game["minutes_per_game"] == 30
    assert game["assist_percentage"] is None

    aggregate = aggregate_player_features([make_game(minutes=30)])
    assert aggregate["metrics"]["minutes_per_game"] == 30
    assert aggregate["metric_sample_counts"]["minutes_per_game"] == 1

if __name__ == "__main__":
    tests = [
        test_safe_divide,
        test_single_game_metrics,
        test_missing_values_are_not_zero,
        test_ratio_uses_paired_samples,
        test_zero_attempt_percentage_is_missing,
        test_dnp_and_roster_only_excluded,
        test_per_40_uses_paired_samples,
        test_empty_input,
        test_games_with_minutes_count,
        test_game_metadata_is_preserved,
        test_missing_game_metadata_remains_none,
        test_direct_metrics_are_exposed_to_scoring_pipeline,
        test_direct_metrics_preserve_missing_and_zero_values,
        test_minutes_per_game_is_exposed_and_assist_percentage_is_team_dependent,
    ]
    for test in tests:
        test()
        print(f"PASS: {test.__name__}")
    print(f"\nALL {len(tests)} FEATURE ENGINE TESTS PASSED")


def test_zero_minute_stats_do_not_inflate_per40_or_playing_time_samples():
    result = aggregate_player_features([
        make_game(minutes=0, stats={"PTS": 5}),
        make_game(minutes=30, stats={"PTS": 10}),
    ])

    assert result["metrics"]["points_per_40"] == 10 * 40 / 30
    assert result["ratio_sample_counts"]["points_per_40"] == 1
    assert result["games_with_minutes"] == 1
    assert result["averages"]["minutes_per_game"] == 30
    assert result["anomaly_counts"] == {
        "zero_minute_non_dnp_records": 1,
        "zero_minute_records_with_nonzero_stats": 1,
    }


def test_totals_with_minutes_exclude_zero_minute_boxscore_rows():
    result = aggregate_player_features([
        make_game(minutes=0, stats={"PTS": 5}),
        make_game(minutes=30, stats={"PTS": 10}),
    ])
    assert result["totals"]["points"] == 15
    assert result["totals_with_minutes"]["points"] == 10
    assert result["totals_with_minutes"]["minutes"] == 30
