from analytics.archetype_engine.normalization import (
    empirical_percentile,
    sample_reliability,
    normalize_metric,
    calculate_data_coverage,
    historical_comparison_values,
    normalize_historical_metric,
)


def test_empirical_percentile():
    values = [10, 20, 30, 40, 50]
    assert empirical_percentile(30, values) == 50
    assert empirical_percentile(50, values) == 90
    assert empirical_percentile(10, values) == 10


def test_ties_use_average_rank():
    assert empirical_percentile(20, [10, 20, 20, 30]) == 50


def test_missing_comparison_values_are_excluded():
    assert empirical_percentile(20, [10, None, 20, 30]) == 50
    assert empirical_percentile(20, [None, None]) is None


def test_sample_reliability():
    assert sample_reliability(0) == 0
    assert sample_reliability(10) == 0.5
    assert abs(sample_reliability(90) - 0.9) < 1e-12


def test_shrinkage():
    result = normalize_metric(
        90, [10, 20, 30, 40, 50], sample_size=10
    )

    assert result["percentile"] == 100
    assert result["adjusted_percentile"] == 75
    assert result["eligible"] is True


def test_minimum_sample():
    result = normalize_metric(
        90, [10, 20, 30, 40, 50], sample_size=2
    )

    assert result["percentile"] == 100
    assert result["eligible"] is False


def test_data_coverage():
    result = calculate_data_coverage(
        ["points", "rebounds"],
        ["points", "rebounds", "assists", "steals"],
    )

    assert result["coverage"] == 0.5
    assert result["available_count"] == 2
    assert result["missing_metrics"] == ["assists", "steals"]


def test_historical_cutoff():
    records = [
        {"game_date": "2026-11-01", "points": 10},
        {"game_date": "2026-11-10", "points": 20},
        {"game_date": "2026-11-20", "points": 30},
        {"game_date": "2026-12-01", "points": 40},
    ]

    values = historical_comparison_values(
        records, "points", "2026-11-20"
    )

    assert values == [10, 20, 30]


def test_historical_normalization():
    records = [
        {"game_date": "2026-11-01", "points": 10},
        {"game_date": "2026-11-10", "points": 20},
        {"game_date": "2026-11-20", "points": 30},
        {"game_date": "2026-12-01", "points": 1000},
    ]

    result = normalize_historical_metric(
        25,
        records,
        "points",
        "2026-11-20",
        sample_size=10,
    )

    assert result["comparison_population"] == 3
    assert result["cutoff_date"] == "2026-11-20"
    assert abs(result["percentile"] - 66.6666666667) < 1e-8


if __name__ == "__main__":
    tests = [
        test_empirical_percentile,
        test_ties_use_average_rank,
        test_missing_comparison_values_are_excluded,
        test_sample_reliability,
        test_shrinkage,
        test_minimum_sample,
        test_data_coverage,
        test_historical_cutoff,
        test_historical_normalization,
    ]

    for test in tests:
        test()
        print(f"PASS: {test.__name__}")

    print(f"\nALL {len(tests)} NORMALIZATION TESTS PASSED")


