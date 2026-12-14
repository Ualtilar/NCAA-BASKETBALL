
from typing import Any
from analytics.role_development import analyze_role_development

def _safe_float(value: Any) -> float | None:
    """Convert a value to float, returning None when unavailable."""
    if value is None:
        return None

    try:
        result = float(value)

        if result != result:  # NaN check
            return None

        return result

    except (TypeError, ValueError):
        return None


def _per_40(
    value: float | None,
    minutes: float | None,
) -> float | None:
    """Calculate a statistic per 40 minutes."""
    if value is None or minutes is None or minutes <= 0:
        return None

    return (value / minutes) * 40

def identify_development_profiles(
    seasons: list[dict[str, Any]],
    improved_categories: list[str] | None = None,
) -> list[str]:
    """
    Identify overlapping player development profiles.

    These are preliminary statistical indicators, not final
    scouting judgments.
    """

    if not seasons:
        return []

    latest = seasons[-1]
    profiles = []

    age = _safe_float(latest.get("age"))
    games = _safe_float(latest.get("games_played"))
    minutes = _safe_float(latest.get("minutes_per_game"))
    points = _safe_float(latest.get("points_per_game"))

    improvements = improved_categories or []

    # Young player showing promising production.
    if (
        age is not None
        and age <= 20
        and games is not None
        and games >= 10
        and points is not None
        and points >= 14
    ):
        profiles.append("Early Upside")

    # Meaningful improvement across multiple dimensions.
    if len(improvements) >= 2:
        profiles.append("Rapid Developer")

    # Older player demonstrating measurable improvement.
    if (
        age is not None
        and age >= 22
        and len(improvements) >= 1
    ):
        profiles.append("Late Developer")

    # Established statistical production.
    if (
        games is not None
        and games >= 20
        and minutes is not None
        and minutes >= 25
        and points is not None
        and points >= 15
    ):
        profiles.append("Established Performer")

    return profiles

def analyze_development_trajectory(
    seasons: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Analyze changes in per-40 production across multiple seasons.

    Seasons must be ordered from oldest to newest and contain
    validated numeric statistics.
    """

    result = {
        "trajectory_status": "Insufficient History",
        "season_changes": [],
        "metric_trends": {},
        "development_flags": [],
    }

    if len(seasons) < 2:
        result["development_flags"].append(
            "At least two seasons are required for trajectory analysis"
        )
        return result

    metrics = {
        "points_per_game": {
            "label": "Scoring",
            "threshold": 1.0,
        },
        "rebounds_per_game": {
            "label": "Rebounding",
            "threshold": 0.5,
        },
        "assists_per_game": {
            "label": "Playmaking",
            "threshold": 0.5,
        },
    }

    metric_changes = {
        field: []
        for field in metrics
    }

    for index in range(1, len(seasons)):

        previous = seasons[index - 1]
        current = seasons[index]

        comparison = {
            "from_season": previous["season"],
            "to_season": current["season"],
            "changes": {},
        }

        for field, details in metrics.items():

            old_rate = _per_40(
                previous[field],
                previous["minutes_per_game"],
            )

            new_rate = _per_40(
                current[field],
                current["minutes_per_game"],
            )

            if old_rate is None or new_rate is None:
                continue

            change = round(new_rate - old_rate, 2)

            comparison["changes"][field] = change
            metric_changes[field].append(change)

        result["season_changes"].append(comparison)

    # Identify the overall direction of each statistical dimension.
    for field, details in metrics.items():

        changes = metric_changes[field]

        if not changes:
            result["metric_trends"][field] = "Unassessed"
            continue

        positive = sum(
            change >= details["threshold"]
            for change in changes
        )

        negative = sum(
            change <= -details["threshold"]
            for change in changes
        )

        if positive > negative:
            trend = "Improving"

        elif negative > positive:
            trend = "Declining"

        else:
            trend = "Stable / Mixed"

        result["metric_trends"][field] = trend

    # Evaluate the most recent season transition.
    latest_changes = (
        result["season_changes"][-1]["changes"]
    )

    latest_improvements = []
    latest_declines = []

    for field, details in metrics.items():

        change = latest_changes.get(field)

        if change is None:
            continue

        if change >= details["threshold"]:
            latest_improvements.append(details["label"])

        elif change <= -details["threshold"]:
            latest_declines.append(details["label"])

    # Identify multi-season development patterns.
    improving_dimensions = sum(
        trend == "Improving"
        for trend in result["metric_trends"].values()
    )

    declining_dimensions = sum(
        trend == "Declining"
        for trend in result["metric_trends"].values()
    )

    # Count improvements in the season before the latest one.
    previous_improvements = []

    if len(result["season_changes"]) >= 2:

        previous_changes = (
            result["season_changes"][-2]["changes"]
        )

        for field, details in metrics.items():

            change = previous_changes.get(field)

            if (
                change is not None
                and change >= details["threshold"]
            ):
                previous_improvements.append(details["label"])

    # Check for a sudden breakout before consistent improvement.
    if (
        len(seasons) >= 3
        and len(latest_improvements) >= 2
        and len(previous_improvements) < 2
    ):
        result["trajectory_status"] = "Breakout Season"

    elif (
        len(seasons) >= 3
        and improving_dimensions >= 2
        and len(latest_improvements) >= 1
    ):
        result["trajectory_status"] = "Consistent Improvement"

    elif len(latest_declines) >= 2:
        result["trajectory_status"] = "Recent Regression"

    elif (
        len(seasons) >= 3
        and improving_dimensions == 0
        and declining_dimensions == 0
    ):
        result["trajectory_status"] = "Possible Plateau"

    else:
        result["trajectory_status"] = "Mixed Development"
    if latest_improvements:
        result["development_flags"].append(
            "Recent improvement in: "
            + ", ".join(latest_improvements)
        )

    if latest_declines:
        result["development_flags"].append(
            "Recent decline in: "
            + ", ".join(latest_declines)
        )

    return result

def evaluate_player_development(
    seasons: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Evaluate a player's development using season-level statistics.

    Seasons must be ordered from oldest to newest.

    Required fields per season:
        season
        age
        games_played
        minutes_per_game
        points_per_game
        rebounds_per_game
        assists_per_game

    Optional fields:
        fg_percentage
        three_point_percentage
        free_throw_percentage
        field_goal_attempts_per_game
        three_point_attempts_per_game
        free_throw_attempts_per_game

    Shooting percentages use a 0-100 scale.
    Shooting attempts are measured per game.
    """

    if not seasons:
        raise ValueError("At least one season is required.")

    normalized = []

    required_fields = [
        "season",
        "age",
        "games_played",
        "minutes_per_game",
        "points_per_game",
        "rebounds_per_game",
        "assists_per_game",
    ]

    numeric_fields = [
        "age",
        "games_played",
        "minutes_per_game",
        "points_per_game",
        "rebounds_per_game",
        "assists_per_game",
        "fg_percentage",
        "three_point_percentage",
        "free_throw_percentage",
        "field_goal_attempts_per_game",
        "three_point_attempts_per_game",
        "free_throw_attempts_per_game",
    ]

    required_numeric_fields = [
        "games_played",
        "minutes_per_game",
        "points_per_game",
        "rebounds_per_game",
        "assists_per_game",
    ]

    percentage_fields = [
        "fg_percentage",
        "three_point_percentage",
        "free_throw_percentage",
    ]

    attempt_fields = [
        "field_goal_attempts_per_game",
        "three_point_attempts_per_game",
        "free_throw_attempts_per_game",
    ]

    for season in seasons:

        missing = [
            field
            for field in required_fields
            if field not in season
        ]

        if missing:
            raise ValueError(
                f"Missing required season fields: {missing}"
            )

        record = dict(season)

        # Convert numeric inputs safely.
        for field in numeric_fields:
            record[field] = _safe_float(record.get(field))

        # Validate required statistics.
        for field in required_numeric_fields:

            if record[field] is None:
                raise ValueError(
                    f"{field} must be a valid number."
                )

            if record[field] < 0:
                raise ValueError(
                    f"{field} cannot be negative."
                )

        # Age is optional, but must be positive when provided.
        if record["age"] is not None and record["age"] <= 0:
            raise ValueError(
                "Age must be positive when provided."
            )

        # Validate shooting percentages.
        for field in percentage_fields:
            value = record[field]

            if value is not None and not 0 <= value <= 100:
                raise ValueError(
                    f"{field} must be between 0 and 100."
                )

        # Validate shooting attempt volume.
        for field in attempt_fields:
            value = record[field]

            if value is not None and value < 0:
                raise ValueError(
                    f"{field} cannot be negative."
                )

        normalized.append(record)

    # Prevent duplicate seasons.
    season_names = [
        str(season["season"])
        for season in normalized
    ]

    if len(season_names) != len(set(season_names)):
        raise ValueError(
            "Duplicate seasons are not allowed."
        )
    role_development = analyze_role_development(normalized)
    result = {
        "development_status": "Insufficient Development History",
        "development_profiles": [],
        "role_development": role_development,
        "development_score": None,
        "confidence": "Insufficient",
        "season_comparison": {},
        "development_drivers": [],
        "investigation_flags": [],
        "notes": [],
        "unassessed_dimensions": [
            "Competition strength and translation",
            "Team role and offensive responsibility",
            "Shot volume and shot selection",
            "Physical profile and athleticism",
            "Film-based skill evaluation",
        ],
    }

    latest = normalized[-1]

    # A single season cannot establish a development trajectory.
    if len(normalized) < 2:

        age = latest["age"]

        if (
            age is not None
            and age <= 20
            and latest["games_played"] >= 10
            and latest["points_per_game"] >= 14
        ):
            result["development_status"] = "Early Upside"
            result["confidence"] = "Low"

            result["development_drivers"].append(
                "Strong production at a young age"
            )

            result["investigation_flags"].append(
                "No previous season available to measure development"
            )

        else:
            result["investigation_flags"].append(
                "At least two seasons are needed to assess development"
            )

        result["development_profiles"] = (
            identify_development_profiles(normalized)
        )
        return result

    previous = normalized[-2]

    result["season_comparison"] = {
        "from_season": previous["season"],
        "to_season": latest["season"],
    }
    # Check whether both seasons have sufficient sample size.
    minimum_games = 10
    minimum_total_minutes = 150

    insufficient_seasons = []

    for season in [previous, latest]:

        total_minutes = (
            season["games_played"]
            * season["minutes_per_game"]
        )

        if (
            season["games_played"] < minimum_games
            or total_minutes < minimum_total_minutes
        ):
            insufficient_seasons.append({
                "season": season["season"],
                "games_played": season["games_played"],
                "total_minutes": round(total_minutes, 1),
            })

    result["season_comparison"]["sample_quality"] = {
        "minimum_games": minimum_games,
        "minimum_total_minutes": minimum_total_minutes,
        "insufficient_seasons": insufficient_seasons,
    }

    if insufficient_seasons:

        result["development_status"] = "Insufficient Sample"
        result["confidence"] = "Low"

        result["investigation_flags"].append(
            "Insufficient games or total playing time "
            "to reliably evaluate development"
        )

        return result
    # Flag limited season samples.
    if (
        previous["games_played"] < 10
        or latest["games_played"] < 10
    ):
        result["investigation_flags"].append(
            "One or both seasons have fewer than 10 games"
        )

    # Compare per-40 production.
    per_40_changes = {}

    for field in [
        "points_per_game",
        "rebounds_per_game",
        "assists_per_game",
    ]:

        old_rate = _per_40(
            previous[field],
            previous["minutes_per_game"],
        )

        new_rate = _per_40(
            latest[field],
            latest["minutes_per_game"],
        )

        if old_rate is not None and new_rate is not None:
            per_40_changes[field] = round(
                new_rate - old_rate,
                2,
            )

    result["season_comparison"]["per_40_changes"] = (
        per_40_changes
    )

    # Identify improvements in per-40 production.
    counting_metrics = [
        ("points_per_game", "points_per_game_change", "Scoring"),
        ("rebounds_per_game", "rebounds_per_game_change", "Rebounding"),
        ("assists_per_game", "assists_per_game_change", "Playmaking"),
    ]

    improved_categories = []
    opportunity_driven_categories = []

    for field, output_key, label in counting_metrics:

        old = previous[field]
        new = latest[field]

        result["season_comparison"][output_key] = round(
            new - old,
            2,
        )

        rate_change = per_40_changes.get(field)

        if rate_change is None:
            continue

        if rate_change >= 1.0:
            improved_categories.append(label)

        elif (
            latest["minutes_per_game"]
            > previous["minutes_per_game"]
            and new > old
            and rate_change < 1.0
        ):
            opportunity_driven_categories.append(label)

    if opportunity_driven_categories:
        result["investigation_flags"].append(
            "Some counting-stat increases may be driven "
            "primarily by increased playing opportunity: "
            + ", ".join(opportunity_driven_categories)
        )

    # Compare shooting percentages, accounting for attempt volume.
    shooting_metrics = [
        (
            "fg_percentage",
            "field_goal_attempts_per_game",
            "fg_percentage_change",
            "Field goal shooting",
            100,
        ),
        (
            "three_point_percentage",
            "three_point_attempts_per_game",
            "three_point_percentage_change",
            "Three-point shooting",
            40,
        ),
        (
            "free_throw_percentage",
            "free_throw_attempts_per_game",
            "free_throw_percentage_change",
            "Free-throw shooting",
            30,
        ),
    ]

    for (
        percentage_field,
        attempts_field,
        output_key,
        label,
        minimum_attempts,
    ) in shooting_metrics:

        old_percentage = previous[percentage_field]
        new_percentage = latest[percentage_field]

        if old_percentage is None or new_percentage is None:
            continue

        change = new_percentage - old_percentage

        result["season_comparison"][output_key] = round(
            change,
            2,
        )

        old_attempts = previous[attempts_field]
        new_attempts = latest[attempts_field]

        old_total_attempts = (
            old_attempts * previous["games_played"]
            if old_attempts is not None
            else None
        )

        new_total_attempts = (
            new_attempts * latest["games_played"]
            if new_attempts is not None
            else None
        )

        sufficient_volume = (
            old_total_attempts is not None
            and new_total_attempts is not None
            and old_total_attempts >= minimum_attempts
            and new_total_attempts >= minimum_attempts
        )

        if not sufficient_volume:
            result["investigation_flags"].append(
                f"{label} improvement cannot be confirmed "
                "because attempt volume is missing or insufficient"
            )
            continue

        if change >= 3:
            improved_categories.append(label)

    # Compare playing time.
    minutes_change = (
        latest["minutes_per_game"]
        - previous["minutes_per_game"]
    )

    result["season_comparison"]["minutes_per_game_change"] = (
        round(minutes_change, 2)
    )

    # Identify potentially opportunity-driven scoring increases.
    ppg_change = (
        latest["points_per_game"]
        - previous["points_per_game"]
    )

    points_per_40_change = per_40_changes.get(
        "points_per_game"
    )

    opportunity_driven = (
        minutes_change >= 5
        and ppg_change > 1
        and points_per_40_change is not None
        and points_per_40_change <= 1
    )

    if opportunity_driven:

        result["investigation_flags"].append(
            "Scoring growth may be largely opportunity-driven"
        )

    elif (
        points_per_40_change is not None
        and points_per_40_change > 1
    ):

        result["development_drivers"].append(
            "Scoring production improved relative to playing time"
        )

    # Record identified improvements.
    for category in improved_categories:

        result["development_drivers"].append(
            f"Improved {category.lower()}"
        )
    result["development_profiles"] = (
    identify_development_profiles(
        normalized,
        improved_categories,
    )
)
    # Classify development.
    age = latest["age"]

    if age is not None and age >= 22 and improved_categories:

        result["development_status"] = "Late Developer"

    elif len(improved_categories) >= 2:

        result["development_status"] = "Rapid Developer"

    elif improved_categories:

        result["development_status"] = "Showing Improvement"

    else:

        result["development_status"] = (
            "Stable / No Clear Improvement"
        )

    # Estimate confidence using game sample size.
    if (
        latest["games_played"] >= 20
        and previous["games_played"] >= 20
    ):

        result["confidence"] = "Moderate"

    else:

        result["confidence"] = "Low"

        result["investigation_flags"].append(
            "Limited game sample reduces confidence"
        )

    # Flag substantial playing-time changes.
    if minutes_change >= 5:

        result["investigation_flags"].append(
            "Playing time increased substantially"
        )

    # Add a note when no improvements are identified.
    if not result["development_drivers"]:

        result["notes"].append(
            "No sufficiently large improvement was identified "
            "in the supplied statistics."
        )

    # Competition translation is not yet evaluated.
    result["investigation_flags"].append(
        "Competition translation has not been evaluated"
    )

    return result
