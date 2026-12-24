from analytics.archetype_engine.profile_builder import (
    create_profile,
    add_category,
    add_metric,
    set_metric_target,
    add_hard_filter,
    validate_profile,
    build_profile,
    ProfileValidationError,
)


def make_valid_profile():
    profile = create_profile("Pass-First Point Guard")
    add_category(profile, "playmaking", "Playmaking", 60)
    add_category(profile, "scoring", "Scoring", 40)

    add_metric(profile, "playmaking", "assists_per_40", 70)
    add_metric(profile, "playmaking", "assist_to_turnover_ratio", 30)
    add_metric(profile, "scoring", "true_shooting_percentage", 100)

    return profile


def test_profile_creation():
    profile = create_profile("Rim Protector")

    assert profile["name"] == "Rim Protector"
    assert profile["visibility"] == "private"
    assert profile["version"] == 1


def test_valid_profile():
    result = validate_profile(make_valid_profile())
    assert result["valid"] is True
    assert result["category_weight_total"] == 100


def test_invalid_category_weights():
    profile = make_valid_profile()
    profile["categories"]["scoring"]["weight"] = 30

    result = validate_profile(profile)
    assert result["valid"] is False
    assert any("category weights" in error for error in result["errors"])


def test_invalid_metric_weights():
    profile = make_valid_profile()
    profile["categories"]["playmaking"]["metrics"]["assists_per_40"]["weight"] = 80

    result = validate_profile(profile)
    assert result["valid"] is False
    assert any("metric weights" in error for error in result["errors"])


def test_hard_filters():
    profile = make_valid_profile()
    add_hard_filter(profile, "minutes_per_game", "gte", 20)

    assert len(profile["hard_filters"]) == 1
    assert profile["hard_filters"][0]["operator"] == "gte"
    assert profile["hard_filters"][0]["value"] == 20


def test_invalid_filter_operator():
    profile = make_valid_profile()

    try:
        add_hard_filter(profile, "points", "approximately", 20)
    except ProfileValidationError:
        return

    raise AssertionError("Invalid filter operator was accepted")


def test_target_metric():
    profile = create_profile("Target Test")
    add_category(profile, "shooting", "Shooting", 100)
    add_metric(
        profile,
        "shooting",
        "three_point_percentage",
        100,
        direction="target",
    )

    try:
        validate_profile(profile)
    except Exception:
        raise AssertionError("Validation should return errors, not raise")

    assert validate_profile(profile)["valid"] is False

    set_metric_target(
        profile,
        "shooting",
        "three_point_percentage",
        0.38,
    )

    assert validate_profile(profile)["valid"] is True


def test_build_profile_returns_independent_copy():
    profile = make_valid_profile()
    built = build_profile(profile)

    built["name"] = "Changed Name"

    assert profile["name"] == "Pass-First Point Guard"


def test_build_rejects_invalid_profile():
    profile = make_valid_profile()
    profile["categories"]["scoring"]["weight"] = 20

    try:
        build_profile(profile)
    except ProfileValidationError:
        return

    raise AssertionError("Invalid profile was accepted")
def test_unknown_enabled_metric_rejected():
    profile = make_valid_profile()
    add_metric(profile, "scoring", "unknown_metric", 0, enabled=True)

    result = validate_profile(profile)

    assert result["valid"] is False
    assert any("Unknown metric" in error for error in result["errors"])


def test_unsupported_enabled_metric_rejected():
    profile = make_valid_profile()
    add_metric(profile, "scoring", "defensive_impact", 0, enabled=True)

    result = validate_profile(profile)

    assert result["valid"] is False
    assert any("unsupported" in error for error in result["errors"])


def test_enrichment_required_metric_allowed():
    profile = create_profile("Rebounding Profile")
    add_category(profile, "rebounding", "Rebounding", 100)
    add_metric(profile, "rebounding", "offensive_rebound_percentage", 100)

    result = validate_profile(profile)

    assert result["valid"] is True
def test_disabled_unknown_metric_allowed():
    profile = make_valid_profile()
    add_metric(profile, "scoring", "future_metric", 0, enabled=False)

    assert validate_profile(profile)["valid"] is True


def test_metric_default_direction_comes_from_registry():
    profile = create_profile("Default Direction Test")
    add_category(profile, "security", "Security", 100)
    add_metric(profile, "security", "turnovers", 100)
    assert profile["categories"]["security"]["metrics"]["turnovers"]["direction"] == "lower"


def test_all_current_archetype_presets_build_with_opportunity_adjusted_metrics():
    from analytics.archetype_engine.app_profiles import build_archetype_profile

    expected = {
        "Pass-First Point Guard": "turnovers_per_40",
        "Scoring Guard": "points",
        "3-and-D Wing": "steals_per_40",
        "Two-Way Big": "blocks_per_40",
    }
    for name, metric_id in expected.items():
        profile = build_archetype_profile(name)
        assert any(
            metric_id in category["metrics"]
            for category in profile["categories"].values()
        ), name


def test_pass_first_pg_preset_uses_creation_metrics_and_role_filters():
    from analytics.archetype_engine.app_profiles import build_archetype_profile

    profile = build_archetype_profile("Pass-First Point Guard")
    weights = {
        metric_id: category["weight"]
        for metric_id, category in profile["categories"].items()
    }

    assert weights == {
        "assist_percentage": 20.0,
        "assists": 30.0,
        "assist_to_turnover_ratio": 15.0,
        "assists_per_40": 30.0,
        "turnovers_per_40": 5.0,
    }
    assert profile["position_group"]["positions"] == ["G", "PG", "SG"]
    assert {
        (rule["metric_id"], rule["operator"], rule["value"])
        for rule in profile["hard_filters"]
    } == {
        ("minutes_per_game", "gte", 15),
        ("assists", "gte", 6),
        ("assist_percentage", "gte", 30),
    }

if __name__ == "__main__":
    tests = [
        test_profile_creation,
        test_valid_profile,
        test_invalid_category_weights,
        test_invalid_metric_weights,
        test_hard_filters,
        test_invalid_filter_operator,
        test_target_metric,
        test_build_profile_returns_independent_copy,
        test_build_rejects_invalid_profile,
        test_unknown_enabled_metric_rejected,
        test_unsupported_enabled_metric_rejected,
        test_enrichment_required_metric_allowed,
        test_disabled_unknown_metric_allowed,
        test_metric_default_direction_comes_from_registry,
        test_all_current_archetype_presets_build_with_opportunity_adjusted_metrics,
        test_pass_first_pg_preset_uses_creation_metrics_and_role_filters,
    ]
    for test in tests:
        test()
        print(f"PASS: {test.__name__}")
    print(f"\nALL {len(tests)} PROFILE BUILDER TESTS PASSED")


def test_archetype_role_constraints_survive_custom_weight_sliders():
    from analytics.archetype_engine.app_profiles import (
        PRESET_PROFILES,
        build_archetype_profile,
    )

    pg = build_archetype_profile(
        "Pass-First Point Guard",
        metric_weights=PRESET_PROFILES["Pass-First Point Guard"]["weights"],
    )
    scoring_guard = build_archetype_profile(
        "Scoring Guard",
        metric_weights=PRESET_PROFILES["Scoring Guard"]["weights"],
    )
    wing = build_archetype_profile(
        "3-and-D Wing",
        metric_weights=PRESET_PROFILES["3-and-D Wing"]["weights"],
    )
    big = build_archetype_profile(
        "Two-Way Big",
        metric_weights=PRESET_PROFILES["Two-Way Big"]["weights"],
    )

    assert pg["position_group"]["positions"] == ["G", "PG", "SG"]
    assert any(rule["metric_id"] == "assist_percentage" for rule in pg["hard_filters"])
    assert scoring_guard["position_group"]["positions"] == [
        "G", "PG", "SG", "G-F", "F-G", "GF", "FG"
    ]
    assert wing["evaluator"] == "three_and_d_wing"
    assert big["position_group"]["positions"] == [
        "F", "C", "PF", "F-C", "C-F", "FC", "CF"
    ]


def test_scoring_guard_and_two_way_big_cover_both_sides_of_the_role():
    from analytics.archetype_engine.app_profiles import build_archetype_profile

    scoring = build_archetype_profile("Scoring Guard")
    scoring_metrics = {
        metric_id
        for category in scoring["categories"].values()
        for metric_id in category["metrics"]
    }
    assert "points" in scoring_metrics
    assert "true_shooting_percentage" in scoring_metrics
    assert "free_throws_attempted" in scoring_metrics
    assert any(rule["metric_id"] == "minutes_per_game" for rule in scoring["hard_filters"])

    big = build_archetype_profile("Two-Way Big")
    big_metrics = {
        metric_id
        for category in big["categories"].values()
        for metric_id in category["metrics"]
    }
    assert {"points", "rebounds_per_40", "blocks_per_40", "assists_per_40"}.issubset(big_metrics)
