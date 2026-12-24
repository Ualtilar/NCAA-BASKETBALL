from analytics.archetype_engine.profile_builder import (
    create_profile,
    add_category,
    add_metric,
    add_hard_filter,
    build_profile,
)
from analytics.archetype_engine.ranking import rank_players
from analytics.archetype_engine.reporting import generate_player_report


def make_profile():
    profile = create_profile("Two-Way Guard")
    add_category(profile, "offense", "Offense", 100)
    add_metric(profile, "offense", "points_per_40", 50)
    add_metric(profile, "offense", "turnovers", 50, direction="lower")
    return build_profile(profile)


def make_ranking(percentiles, raw_metrics=None):
    player = {
        "player_id": "PLAYER_A",
        "percentiles": percentiles,
        "raw_metrics": raw_metrics or {},
    }
    return rank_players(make_profile(), [player])


def test_positive_and_negative_indicators():
    result = make_ranking({"points_per_40": 90, "turnovers": 90})
    report = generate_player_report("PLAYER_A", result)

    assert len(report["positive_indicators"]) == 1
    assert report["positive_indicators"][0]["metric_id"] == "points_per_40"
    assert len(report["negative_indicators"]) == 1
    assert report["negative_indicators"][0]["metric_id"] == "turnovers"


def test_missing_metrics_reported():
    result = make_ranking({"points_per_40": 90})
    report = generate_player_report("PLAYER_A", result)

    assert len(report["missing_metrics"]) == 1
    assert report["missing_metrics"][0]["metric_id"] == "turnovers"


def test_metric_descriptions_preserved():
    result = make_ranking({"points_per_40": 90, "turnovers": 20})
    report = generate_player_report(
        "PLAYER_A",
        result,
        metric_descriptions={"points_per_40": "Scoring percentile"},
    )

    assert report["positive_indicators"][0]["description"] == "Scoring percentile"


def test_film_questions_deduplicated():
    result = make_ranking({"points_per_40": 90})
    report = generate_player_report(
        "PLAYER_A",
        result,
        film_questions={
            "points_per_40": ["Evaluate shot creation", "Evaluate shot creation"],
            "turnovers": ["Evaluate ball security"],
        },
    )

    assert report["film_questions"].count("Evaluate shot creation") == 1
    assert "Evaluate ball security" in report["film_questions"]


def test_report_includes_limitations_and_summary():
    result = make_ranking({"points_per_40": 90, "turnovers": 20})
    report = generate_player_report("PLAYER_A", result)

    assert report["archetype"] == "Two-Way Guard"
    assert report["fit_score"] is not None
    assert 0 <= report["coverage"] <= 1
    assert report["sample_reliability"] is not None
    assert any("professional potential" in item for item in report["limitations"])


def test_excluded_player_reported():
    profile = make_profile()
    add_hard_filter(profile, "minutes", "gte", 20)

    result = rank_players(
        profile,
        [{
            "player_id": "PLAYER_A",
            "percentiles": {"points_per_40": 90, "turnovers": 20},
            "raw_metrics": {"minutes": 10},
        }],
    )

    report = generate_player_report("PLAYER_A", result)

    assert report["eligible"] is False
    assert report["verdict"] == "NOT ELIGIBLE"
    assert "FAILED_REQUIRED_HARD_FILTER" in report["exclusion_reasons"]


def test_report_surfaces_opponent_evidence_separately():
    result = make_ranking({"points_per_40": 90, "turnovers": 20})
    player = result["all_results"][0]
    player["metric_evidence"] = {
        "points_per_40": {
            "opponent_difficulty": 0.88,
            "opponent_difficulty_sample": 8,
            "opponent_difficulty_coverage": 0.8,
            "coverage_adjusted_opponent_difficulty": 0.804,
            "evidence_confidence_index": 0.81,
        }
    }
    player["opponent_context_coverage"] = 1.0
    player["opponent_rating_coverage"] = 0.8
    result["evidence_confidence_method"] = "test method"

    report = generate_player_report("PLAYER_A", result)
    indicator = report["positive_indicators"][0]
    assert indicator["opponent_difficulty"] == 0.88
    assert indicator["opponent_difficulty_sample"] == 8
    assert indicator["opponent_difficulty_coverage"] == 0.8
    assert indicator["coverage_adjusted_opponent_difficulty"] == 0.804
    assert indicator["evidence_confidence_index"] == 0.81
    assert report["opponent_context_coverage"] == 1.0
    assert report["opponent_rating_coverage"] == 0.8
    assert report["evidence_confidence_method"] == "test method"


def test_unknown_player_rejected():
    result = make_ranking({"points_per_40": 90, "turnovers": 20})

    try:
        generate_player_report("UNKNOWN", result)
    except ValueError:
        return

    raise AssertionError("Unknown player was accepted")


if __name__ == "__main__":
    tests = [
        test_positive_and_negative_indicators,
        test_missing_metrics_reported,
        test_metric_descriptions_preserved,
        test_film_questions_deduplicated,
        test_report_includes_limitations_and_summary,
        test_excluded_player_reported,
        test_report_surfaces_opponent_evidence_separately,
        test_unknown_player_rejected,
    ]

    for test in tests:
        test()
        print(f"PASS: {test.__name__}")

    print(f"\nALL {len(tests)} REPORTING TESTS PASSED")
