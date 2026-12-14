
from typing import Any


def _safe_float(value: Any) -> float | None:
    """Convert a value to float safely."""
    if value is None:
        return None

    try:
        result = float(value)

        if result != result:
            return None

        return result

    except (TypeError, ValueError):
        return None


def analyze_role_development(
    seasons: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Analyze changes in player responsibilities and role adaptation.

    Seasons must be ordered from oldest to newest.

    Supported optional fields:
        starts
        field_goal_attempts_per_game
        free_throw_attempts_per_game
        assists_per_game
        turnovers_per_game
        true_shooting_percentage
        role_label

    Role labels must come from verified scouting observations.
    """

    result = {
        "status": "Insufficient History",
        "responsibility_changes": {},
        "role_transition": "Unassessed",
        "adaptation_assessment": "Unassessed",
        "development_indicators": [],
        "investigation_flags": [],
        "film_required": [
            "Primary ball-handling responsibility",
            "Offensive role and decision-making",
            "Defensive assignments and versatility",
            "Ability to perform new responsibilities",
        ],
    }

    if len(seasons) < 2:
        result["investigation_flags"].append(
            "At least two seasons are required for role comparison"
        )
        return result

    previous = seasons[-2]
    latest = seasons[-1]

    required_fields = [
        "season",
        "games_played",
        "minutes_per_game",
        "points_per_game",
        "assists_per_game",
    ]

    for season in [previous, latest]:
        missing = [
            field
            for field in required_fields
            if field not in season
        ]

        if missing:
            raise ValueError(
                f"Missing required role-analysis fields: {missing}"
            )

    numeric_fields = [
        "games_played",
        "minutes_per_game",
        "points_per_game",
        "assists_per_game",
        "starts",
        "field_goal_attempts_per_game",
        "free_throw_attempts_per_game",
        "turnovers_per_game",
        "true_shooting_percentage",
    ]

    old = {}
    new = {}

    for field in numeric_fields:
        old[field] = _safe_float(previous.get(field))
        new[field] = _safe_float(latest.get(field))

    for field in [
        "games_played",
        "minutes_per_game",
        "points_per_game",
        "assists_per_game",
    ]:
        if old[field] is None or new[field] is None:
            raise ValueError(
                f"{field} must contain valid numeric values"
            )

        if old[field] < 0 or new[field] < 0:
            raise ValueError(
                f"{field} cannot be negative"
            )

    if old["games_played"] <= 0 or new["games_played"] <= 0:
        raise ValueError("Games played must be positive")

    # Compare playing opportunity.
    changes = {}

    for field in [
        "minutes_per_game",
        "points_per_game",
        "assists_per_game",
    ]:
        changes[field] = round(
            new[field] - old[field],
            2,
        )
    if changes["minutes_per_game"] <= -5:
        result["investigation_flags"].append(
            "Reduced playing time"
        )
    # Compare starting responsibility.
    if old["starts"] is not None and new["starts"] is not None:

        old_start_rate = old["starts"] / old["games_played"]
        new_start_rate = new["starts"] / new["games_played"]

        changes["starting_rate_change"] = round(
            (new_start_rate - old_start_rate) * 100,
            2,
        )

    else:
        result["investigation_flags"].append(
            "Starting-role data unavailable"
        )

    # Compare shot responsibility.
    shot_fields = [
        "field_goal_attempts_per_game",
        "free_throw_attempts_per_game",
    ]

    available_shot_fields = [
        field
        for field in shot_fields
        if old[field] is not None and new[field] is not None
    ]

    if available_shot_fields:

        old_shot_volume = sum(
            old[field] for field in available_shot_fields
        )

        new_shot_volume = sum(
            new[field] for field in available_shot_fields
        )

        changes["shot_volume_change"] = round(
            new_shot_volume - old_shot_volume,
            2,
        )

    else:
        result["investigation_flags"].append(
            "Shot responsibility cannot be fully assessed"
        )

    result["responsibility_changes"] = changes

    # Identify changes in observed role labels.
    old_role = previous.get("role_label")
    new_role = latest.get("role_label")

    if old_role and new_role:

        if old_role != new_role:
            result["role_transition"] = (
                f"{old_role} -> {new_role}"
            )
        else:
            result["role_transition"] = "No recorded role change"

    else:
        result["investigation_flags"].append(
            "Verified role labels unavailable; "
            "box-score statistics cannot establish tactical role"
        )

    # Identify increases in measurable responsibility.
    increased_responsibilities = []

    if changes["minutes_per_game"] >= 5:
        increased_responsibilities.append("Playing time")

    if (
        changes.get("starting_rate_change") is not None
        and changes["starting_rate_change"] >= 20
    ):
        increased_responsibilities.append("Starting responsibility")

    if (
        changes.get("shot_volume_change") is not None
        and changes["shot_volume_change"] >= 2
    ):
        increased_responsibilities.append("Shot responsibility")

    if changes["assists_per_game"] >= 1:
        increased_responsibilities.append("Playmaking production")

    result["development_indicators"].extend(
        f"Increased {item.lower()}"
        for item in increased_responsibilities
    )

    # Assess production relative to playing time.
    old_points_per_40 = (
        old["points_per_game"] / old["minutes_per_game"] * 40
        if old["minutes_per_game"] > 0
        else None
    )

    new_points_per_40 = (
        new["points_per_game"] / new["minutes_per_game"] * 40
        if new["minutes_per_game"] > 0
        else None
    )

    if (
        old_points_per_40 is not None
        and new_points_per_40 is not None
    ):
        changes["points_per_40_change"] = round(
            new_points_per_40 - old_points_per_40,
            2,
        )

    # Assess adaptation using multiple performance indicators.
    turnover_concern = False
    adaptation_signals = []

    old_ts = old["true_shooting_percentage"]
    new_ts = new["true_shooting_percentage"]

    if old_ts is not None and new_ts is not None:

        if not (0 <= old_ts <= 100 and 0 <= new_ts <= 100):
            raise ValueError(
                "True shooting percentage must be between 0 and 100"
            )

        ts_change = new_ts - old_ts

        changes["true_shooting_percentage_change"] = round(
            ts_change,
            2,
        )

        if ts_change >= -2:
            adaptation_signals.append(
                "Maintained shooting efficiency"
            )
        else:
            result["investigation_flags"].append(
                "Shooting efficiency declined; investigate "
                "whether increased responsibility contributed"
            )

    else:
        result["investigation_flags"].append(
            "Shooting efficiency unavailable"
        )

    # Evaluate playmaking responsibility.
    old_assists = old["assists_per_game"]
    new_assists = new["assists_per_game"]

    if new_assists > old_assists:
        adaptation_signals.append(
            "Increased assist production"
        )

    # Evaluate turnover responsibility relative to minutes.
    old_turnovers = old["turnovers_per_game"]
    new_turnovers = new["turnovers_per_game"]

    turnover_rate_change = None

    if old_turnovers is not None and new_turnovers is not None:

        old_turnovers_per_40 = (
            old_turnovers / old["minutes_per_game"] * 40
            if old["minutes_per_game"] > 0
            else None
        )

        new_turnovers_per_40 = (
            new_turnovers / new["minutes_per_game"] * 40
            if new["minutes_per_game"] > 0
            else None
        )

        if (
            old_turnovers_per_40 is not None
            and new_turnovers_per_40 is not None
        ):
            turnover_rate_change = (
                new_turnovers_per_40 - old_turnovers_per_40
            )

            changes["turnovers_per_40_change"] = round(
                turnover_rate_change,
                2,
            )

            if turnover_rate_change <= 0.5:
                adaptation_signals.append(
                    "Maintained control of turnovers relative to playing time"
                )

            else:
                turnover_concern = True
                result["investigation_flags"].append(
                    "Turnover rate increased; decision-making "
                    "under greater responsibility needs review"
                )

    else:
        result["investigation_flags"].append(
            "Turnover data unavailable"
        )

    result["adaptation_evidence"] = adaptation_signals

    if increased_responsibilities:

        if turnover_concern:
            result["adaptation_assessment"] = (
                "Mixed evidence; increased turnover burden requires review"
            )

            result["development_indicators"].extend(
                adaptation_signals
            )

        elif len(adaptation_signals) >= 2:
            result["adaptation_assessment"] = (
                "Positive evidence of adaptation to increased responsibility"
            )

            result["development_indicators"].extend(
                adaptation_signals
            )

        elif len(adaptation_signals) == 1:
            result["adaptation_assessment"] = (
                "Some evidence of adaptation; additional evidence needed"
            )

            result["development_indicators"].extend(
                adaptation_signals
            )

        else:
            result["adaptation_assessment"] = (
                "Insufficient evidence to assess adaptation"
            )

    else:
        result["adaptation_assessment"] = (
            "No clear increase in responsibility to evaluate"
        )
    # Final status.
    if increased_responsibilities:
        result["status"] = "Increased Responsibility"

    else:
        result["status"] = "No Clear Responsibility Increase"

    return result
