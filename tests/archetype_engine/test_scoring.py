from analytics.archetype_engine.profile_builder import (
    create_profile,
    add_category,
    add_metric,
    add_hard_filter,
)
from analytics.archetype_engine.scoring import (
    score_profile,
    evaluate_hard_filters,
)


def make_profile():
    profile = create_profile("Pass-First Point Guard")

    add_category(profile, "playmaking", "Playmaking", 60)
    add_category(profile, "scoring", "Scoring", 40)

    add_metric(profile, "playmaking", "assists_per_40", 70)
    add_metric(profile, "playmaking", "assist_to_turnover_ratio", 30)
    add_metric(
        profile,
        "scoring",
        "true_shooting_percentage",
        100,
    )

    return profile


def test_balanced_weighted_score():
    profile = make_profile()

    result = score_profile(profile, {
        "assists_per_40": 90,
        "assist_to_turnover_ratio": 70,
        "true_shooting_percentage": 50,
    })

    expected = (0.6 * (0.7 * 90 + 0.3 * 70)) + (0.4 * 50)

    assert abs(result["fit_score"] - expected) < 1e-12
    assert result["coverage"] == 1.0
    assert result["eligible"] is True


def test_lower_is_better():
    profile = create_profile("Low Turnover Guard")
    add_category(profile, "security", "Ball Security", 100)
    add_metric(
        profile,
        "security",
        "turnovers",
        100,
        direction="lower",
    )

    result = score_profile(profile, {
        "turnovers": 80,
    })

    assert result["fit_score"] == 20


def test_missing_metric_renormalizes_available_weight():
    profile = make_profile()

    result = score_profile(profile, {
        "assists_per_40": 80,
        "true_shooting_percentage": 60,
    })

    expected = (80 * 42 + 60 * 40) / 82

    assert abs(result["fit_score"] - expected) < 1e-12
    assert abs(result["coverage"] - 0.82) < 1e-12


def test_all_metrics_missing():
    profile = make_profile()

    result = score_profile(profile, {})

    assert result["fit_score"] is None
    assert result["coverage"] == 0
    assert result["eligible"] is False


def test_hard_filter_failure():
    profile = make_profile()
    add_hard_filter(profile, "minutes_per_game", "gte", 20)

    result = score_profile(profile, {
        "assists_per_40": 90,
        "assist_to_turnover_ratio": 80,
        "true_shooting_percentage": 70,
        "minutes_per_game": 15,
    })

    assert result["fit_score"] is not None
    assert result["eligible"] is False
    assert result["hard_filters"]["passed"] is False


def test_optional_missing_filter():
    profile = make_profile()
    add_hard_filter(
        profile,
        "height_inches",
        "gte",
        72,
        required=False,
    )

    result = evaluate_hard_filters(profile, {})

    assert result["passed"] is True
    assert result["results"][0]["status"] == "MISSING"


def test_metric_reliability_is_reported():
    profile = make_profile()

    result = score_profile(
        profile,
        {
            "assists_per_40": 90,
            "assist_to_turnover_ratio": 70,
            "true_shooting_percentage": 50,
        },
        {
            "assists_per_40": 0.5,
            "assist_to_turnover_ratio": 0.8,
            "true_shooting_percentage": 1.0,
        },
    )

    # Reliability follows configured metric contribution (42%, 18%, 40%),
    # rather than treating all three metrics as equally important.
    assert abs(result["average_sample_reliability"] - 0.754) < 1e-12


def test_invalid_percentile_rejected():
    profile = make_profile()

    try:
        score_profile(profile, {
            "assists_per_40": 120,
            "assist_to_turnover_ratio": 70,
            "true_shooting_percentage": 50,
        })
    except ValueError:
        return

    raise AssertionError("Invalid percentile was accepted")


def test_target_metric():
    profile = create_profile("Target Shooting Profile")
    add_category(profile, "shooting", "Shooting", 100)
    add_metric(
        profile,
        "shooting",
        "three_point_percentage",
        100,
        direction="target",
    )

    profile["categories"]["shooting"]["metrics"]["three_point_percentage"]["target"] = 75

    result = score_profile(profile, {
        "three_point_percentage": 80,
    })

    assert result["fit_score"] == 95


if __name__ == "__main__":
    tests = [
        test_balanced_weighted_score,
        test_lower_is_better,
        test_missing_metric_renormalizes_available_weight,
        test_all_metrics_missing,
        test_hard_filter_failure,
        test_optional_missing_filter,
        test_metric_reliability_is_reported,
        test_invalid_percentile_rejected,
        test_target_metric,
    ]

    for test in tests:
        test()
        print(f"PASS: {test.__name__}")

    print(f"\nALL {len(tests)} SCORING TESTS PASSED")



def test_missing_metric_reliability_is_not_assumed_perfect():
    profile = make_profile()
    result = score_profile(
        profile,
        {
            "assists_per_40": 80,
            "assist_to_turnover_ratio": 70,
            "true_shooting_percentage": 60,
        },
    )
    assert result["average_sample_reliability"] == 0.0
