from analytics.archetype_engine.metric_registry import (
    METRIC_REGISTRY,
    get_metric,
    get_metrics_by_availability,
    validate_registry,
)


def test_registry_validity():
    assert validate_registry() is True


def test_metric_count():
    assert len(METRIC_REGISTRY) == 34


def test_availability_counts():
    assert len(get_metrics_by_availability("direct")) == 9
    assert len(get_metrics_by_availability("derived")) == 6
    assert len(get_metrics_by_availability("calculated")) == 15
    assert len(get_metrics_by_availability("enrichment_required")) == 3
    assert len(get_metrics_by_availability("unsupported")) == 1


def test_minutes_restrictions():
    assert METRIC_REGISTRY["points_per_40"]["requires_minutes"] is True
    assert METRIC_REGISTRY["rebounds_per_40"]["requires_minutes"] is True
    assert METRIC_REGISTRY["true_shooting_percentage"]["requires_minutes"] is False


def test_zero_attempt_handling_is_documented():
    assert "undefined" in (
        METRIC_REGISTRY["assist_to_turnover_ratio"]["formula"]
    )


def test_lookup():
    assert get_metric("points")["unit"] == "points"
    assert get_metric("unknown_metric") is None

def test_new_per_40_metrics_require_minutes():
    for metric_id in (
        "turnovers_per_40", "steals_per_40",
        "blocks_per_40", "defensive_rebounds_per_40",
    ):
        assert METRIC_REGISTRY[metric_id]["requires_minutes"] is True

def test_assist_percentage_and_minutes_per_game_are_registered():
    assist_percentage = get_metric("assist_percentage")
    assert assist_percentage["availability"] == "calculated"
    assert assist_percentage["requires_minutes"] is True
    assert assist_percentage["default_direction"] == "higher"
    assert "TEAM_FGM" in assist_percentage["source_fields"]

    minutes_per_game = get_metric("minutes_per_game")
    assert minutes_per_game["availability"] == "calculated"
    assert minutes_per_game["requires_minutes"] is False

if __name__ == "__main__":
    tests = [
        test_registry_validity,
        test_metric_count,
        test_availability_counts,
        test_minutes_restrictions,
        test_zero_attempt_handling_is_documented,
        test_lookup,
        test_new_per_40_metrics_require_minutes,
        test_assist_percentage_and_minutes_per_game_are_registered,
    ]
    for test in tests:
        test()
        print(f"PASS: {test.__name__}")
    print(f"\nALL {len(tests)} REGISTRY TESTS PASSED")
