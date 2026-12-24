"""App-facing archetype presets and validated custom profile construction."""

from math import isfinite

from analytics.archetype_engine.metric_registry import METRIC_REGISTRY
from analytics.archetype_engine.profile_builder import (
    add_category,
    add_metric,
    add_hard_filter,
    build_profile,
    create_profile,
)


PRESET_PROFILES = {
    "Pass-First Point Guard": {
        "description": "Prioritizes assist creation, playmaking volume, decision-making, and ball security.",
        "weights": {
            "assist_percentage": 20,
            "assists": 30,
            "assist_to_turnover_ratio": 15,
            "assists_per_40": 30,
            "turnovers_per_40": 5,
        },
    },
    "Scoring Guard": {
        "description": "Prioritizes scoring volume, efficiency, and perimeter shooting.",
        "weights": {
            "points": 50,
            "true_shooting_percentage": 20,
            "three_point_percentage": 10,
            "free_throws_attempted": 10,
            "assists_per_40": 10,
        },
    },
    "3-and-D Wing": {
        "description": "Weighs perimeter shooting and defensive activity equally, with small offense and ball-security components.",
        "weights": {
            "three_point_percentage": 40,
            "steals_per_40": 25,
            "defensive_rebounds_per_40": 15,
            "points_per_40": 10,
            "turnovers_per_40": 10,
        },
    },
    "Two-Way Big": {
        "description": "Prioritizes rebounding, rim protection, and efficient interior production.",
        "weights": {
            "points": 15,
            "rebounds_per_40": 25,
            "blocks_per_40": 20,
            "defensive_rebounds_per_40": 15,
            "true_shooting_percentage": 15,
            "assists_per_40": 5,
            "turnovers_per_40": 5,
        },
    },
}


def supported_metric_options():
    """Return app-selectable metrics supported by the current feature engine."""
    return {
        metric_id: definition
        for metric_id, definition in METRIC_REGISTRY.items()
        if definition.get("availability") in {
            "direct", "derived", "calculated"
        }
    }


def build_archetype_profile(name, metric_weights=None):
    """Build a validated profile from a preset or user-supplied metric weights.

    Metrics are represented as one-metric categories so users can directly
    control each metric's share of the overall fit score.
    """
    if name in PRESET_PROFILES and metric_weights is None:
        weights = dict(PRESET_PROFILES[name]["weights"])
        description = PRESET_PROFILES[name]["description"]
    else:
        weights = dict(metric_weights or {})
        description = "User-configured metric weights."

    if not weights:
        raise ValueError("Select at least one metric for the archetype profile")

    cleaned = {}
    for metric_id, weight in weights.items():
        if metric_id not in supported_metric_options():
            raise ValueError(f"Metric is not supported by the app: {metric_id}")
        if isinstance(weight, bool) or not isinstance(weight, (int, float)):
            raise ValueError(f"Weight for {metric_id} must be numeric")
        if not isfinite(float(weight)) or weight < 0:
            raise ValueError(f"Weight for {metric_id} must be finite and non-negative")
        if weight > 0:
            cleaned[metric_id] = float(weight)

    total = sum(cleaned.values())
    if total <= 0:
        raise ValueError("At least one selected metric must have a positive weight")

    profile = create_profile(name, description=description, visibility="platform")
    options = supported_metric_options()

    for metric_id, weight in cleaned.items():
        definition = options[metric_id]
        category_weight = weight * 100.0 / total
        direction = definition.get("default_direction", "higher")
        add_category(
            profile,
            metric_id,
            definition["label"],
            category_weight,
        )
        add_metric(
            profile,
            metric_id,
            metric_id,
            100,
            direction=direction,
        )

    if name == "Pass-First Point Guard":
        # ESPN's available position field is a broad guard label, not a true
        # PG/SG distinction. These minimum thresholds define a high-volume
        # primary-creator comparison cohort using observable box-score data.
        profile["position_group"] = {
            "label": "Guards",
            "positions": ["G", "PG", "SG"],
        }
        add_hard_filter(profile, "minutes_per_game", "gte", 15)
        add_hard_filter(profile, "assists", "gte", 6)
        add_hard_filter(profile, "assist_percentage", "gte", 30)

    if name == "Scoring Guard":
        profile["position_group"] = {
            "label": "Guards",
            "positions": ["G", "PG", "SG", "G-F", "F-G", "GF", "FG"],
        }
        add_hard_filter(profile, "minutes_per_game", "gte", 15)

    if name == "Two-Way Big":
        profile["position_group"] = {
            "label": "Forwards and centers",
            "positions": ["F", "C", "PF", "F-C", "C-F", "FC", "CF"],
        }

    if name == "3-and-D Wing":
        # Specialized evaluator for the 3-and-D wing archetype.
        profile["evaluator"] = "three_and_d_wing"
        profile["position_group"] = {
            "label": "Wings",
            "positions": [
                "G", "F", "G-F", "F-G", "GF", "FG",
                "W", "SG", "SF", "PF",
            ],
        }

    return build_profile(profile)
