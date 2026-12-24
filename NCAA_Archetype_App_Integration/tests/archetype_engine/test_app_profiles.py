from analytics.archetype_engine.app_profiles import (
    PRESET_PROFILES,
    build_archetype_profile,
    supported_metric_options,
)


def test_all_app_presets_build_valid_profiles():
    for name in PRESET_PROFILES:
        profile = build_archetype_profile(name)
        active_categories = [
            category for category in profile["categories"].values()
            if category["enabled"]
        ]
        assert abs(sum(item["weight"] for item in active_categories) - 100) < 1e-8


def test_custom_profile_normalizes_user_weights():
    profile = build_archetype_profile(
        "Agency Custom Guard",
        metric_weights={
            "assists_per_40": 60,
            "points_per_40": 40,
        },
    )
    weights = [
        category["weight"]
        for category in profile["categories"].values()
    ]
    assert abs(sum(weights) - 100) < 1e-8


def test_turnovers_are_oriented_as_lower_is_better():
    profile = build_archetype_profile(
        "Low Turnover Guard",
        metric_weights={"turnovers": 100},
    )
    metric = profile["categories"]["turnovers"]["metrics"]["turnovers"]
    assert metric["direction"] == "lower"


def test_unsupported_metrics_are_not_exposed_to_app_profiles():
    options = supported_metric_options()
    assert "defensive_impact" not in options
