from analytics.archetype_engine.profile_builder import (
    create_profile,
    add_category,
    add_metric,
    add_hard_filter,
)
from analytics.archetype_engine.ranking import rank_players


def make_profile():
    profile = create_profile("Two-Way Guard")
    add_category(profile, "offense", "Offense", 60)
    add_category(profile, "defense", "Defense", 40)
    add_metric(profile, "offense", "points_per_40", 60)
    add_metric(profile, "offense", "assists_per_40", 40)
    add_metric(profile, "defense", "steals", 100)
    return profile


def make_player(player_id, scoring, playmaking, steals):
    return {
        "player_id": player_id,
        "percentiles": {
            "points_per_40": scoring,
            "assists_per_40": playmaking,
            "steals": steals,
        },
        "raw_metrics": {},
    }


def test_ranking_order():
    profile = make_profile()
    players = [
        make_player("A", 60, 60, 60),
        make_player("B", 90, 90, 90),
        make_player("C", 40, 40, 40),
    ]
    result = rank_players(profile, players)
    assert [p["player_id"] for p in result["ranked_players"]] == ["B", "A", "C"]
    assert result["players_evaluated"] == 3
    assert result["players_eligible"] == 3


def test_hard_filter_uses_raw_metrics():
    profile = make_profile()
    add_hard_filter(profile, "minutes", "gte", 20)

    players = [
        {
            "player_id": "A",
            "percentiles": {"points_per_40": 99, "assists_per_40": 99, "steals": 99},
            "raw_metrics": {"minutes": 15},
        },
        {
            "player_id": "B",
            "percentiles": {"points_per_40": 70, "assists_per_40": 70, "steals": 70},
            "raw_metrics": {"minutes": 25},
        },
    ]

    result = rank_players(profile, players)
    assert result["players_eligible"] == 1
    assert result["ranked_players"][0]["player_id"] == "B"
    assert result["all_results"][0]["rank"] is None
    assert "FAILED_REQUIRED_HARD_FILTER" in result["all_results"][0]["exclusion_reasons"]


def test_missing_required_raw_metric_fails_filter():
    profile = make_profile()
    add_hard_filter(profile, "minutes", "gte", 20)

    result = rank_players(profile, [make_player("A", 90, 90, 90)])

    assert result["players_eligible"] == 0
    assert "FAILED_REQUIRED_HARD_FILTER" in result["all_results"][0]["exclusion_reasons"]


def test_coverage_threshold():
    profile = make_profile()
    player = make_player("A", 90, None, None)
    result = rank_players(profile, [player], minimum_coverage=0.5)

    assert result["players_eligible"] == 0
    assert "INSUFFICIENT_DATA_COVERAGE" in result["all_results"][0]["exclusion_reasons"]


def test_reliability_threshold():
    profile = make_profile()
    player = make_player("A", 90, 80, 70)
    player["metric_reliability"] = {
        "points_per_40": 0.2,
        "assists_per_40": 0.2,
        "steals": 0.2,
    }

    result = rank_players(profile, [player], minimum_reliability=0.5)
    assert result["players_eligible"] == 0
    assert "INSUFFICIENT_SAMPLE_RELIABILITY" in result["all_results"][0]["exclusion_reasons"]


def test_tie_breaking_is_deterministic():
    profile = make_profile()
    players = [
        make_player("C", 80, 80, 80),
        make_player("A", 80, 80, 80),
        make_player("B", 80, 80, 80),
    ]
    result = rank_players(profile, players)
    assert [p["player_id"] for p in result["ranked_players"]] == ["A", "B", "C"]


def test_duplicate_player_ids_rejected():
    profile = make_profile()
    players = [
        make_player("A", 80, 80, 80),
        make_player("A", 70, 70, 70),
    ]

    try:
        rank_players(profile, players)
    except ValueError:
        return

    raise AssertionError("Duplicate IDs were accepted")


def test_evidence_preserved():
    profile = make_profile()
    result = rank_players(profile, [make_player("A", 90, 80, 70)])
    player = result["ranked_players"][0]

    assert player["scoring_evidence"]["metric_evidence"]
    assert player["fit_score"] is not None
    assert player["coverage"] == 1.0


def test_empty_population():
    profile = make_profile()
    result = rank_players(profile, [])
    assert result["players_evaluated"] == 0
    assert result["players_eligible"] == 0
    assert result["ranked_players"] == []


if __name__ == "__main__":
    tests = [
        test_ranking_order,
        test_hard_filter_uses_raw_metrics,
        test_missing_required_raw_metric_fails_filter,
        test_coverage_threshold,
        test_reliability_threshold,
        test_tie_breaking_is_deterministic,
        test_duplicate_player_ids_rejected,
        test_evidence_preserved,
        test_empty_population,
    ]

    for test in tests:
        test()
        print(f"PASS: {test.__name__}")

    print(f"\nALL {len(tests)} RANKING TESTS PASSED")
