from analytics.archetype_engine.three_and_d_wing import (
    defensive_weights,
    evaluate_three_and_d_wings,
)
from analytics.archetype_engine.metric_registry import get_metric
from analytics.archetype_engine.normalization import (
    normalize_metric,
    calculate_data_coverage,
)
from analytics.archetype_engine.ranking import rank_players
from analytics.archetype_engine.scoring import evaluate_hard_filters


def _is_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
    )


def _get_players(dataset):
    players = dataset.get("players", [])

    if isinstance(players, dict):
        result = []
        for player_id, player in players.items():
            if not isinstance(player, dict):
                continue
            item = dict(player)
            item.setdefault("player_id", player_id)
            result.append(item)
        return result

    if isinstance(players, list):
        return players

    raise ValueError("Dataset players must be a list or dictionary")


def _raw_features(player):
    return player.get("raw_features", player.get("features", {}))


def _metric_values(player):
    """Return season metrics, filling legacy minutes-per-game exports safely.

    Older cached feature exports stored minutes_per_game only under averages,
    while current feature builds also expose it in metrics. Hard filters and
    profile scoring must read the same value in either schema.
    """
    features = _raw_features(player)
    metrics = features.get("metrics", player.get("metrics", {}))
    if not isinstance(metrics, dict):
        return {}

    result = dict(metrics)
    averages = features.get("averages", {})
    if (
        result.get("minutes_per_game") is None
        and isinstance(averages, dict)
        and _is_number(averages.get("minutes_per_game"))
    ):
        result["minutes_per_game"] = averages["minutes_per_game"]

    return result


def _game_features(player):
    features = _raw_features(player)
    return features.get("game_features", player.get("game_features", []))


def _valid_game_observations(player, metric_id):
    """Count actual metric observations without counting DNPs as zeros.

    Metrics that require minutes need a positive minute value. Box-score
    metrics that do not require minutes may use a valid box score without a
    minutes field, but an explicit zero-minute record is not a performance
    appearance.
    """
    definition = get_metric(metric_id) or {}
    requires_minutes = bool(definition.get("requires_minutes", False))
    count = 0

    for game in _game_features(player):
        if not isinstance(game, dict) or game.get("data_quality") == "EXPLICIT_DNP":
            continue

        minutes = game.get("minutes")
        value = game.get(metric_id)
        if not _is_number(value):
            continue

        if requires_minutes:
            if not _is_number(minutes) or minutes <= 0:
                continue
        elif _is_number(minutes) and minutes <= 0:
            continue

        count += 1

    return count


def _metric_opponent_difficulty(player, metric_id):
    """Mean pregame opponent challenge over valid observations for a metric."""
    values = []
    for game in _game_features(player):
        if not isinstance(game, dict):
            continue
        if game.get("data_quality") == "EXPLICIT_DNP":
            continue
        if _valid_game_observations({"game_features": [game]}, metric_id) != 1:
            continue
        scores = game.get("opponent_difficulty") or {}
        score = scores.get(metric_id)
        if _is_number(score) and 0.0 <= score <= 1.0:
            values.append(float(score))
    if not values:
        return None, 0
    return sum(values) / len(values), len(values)


def _enabled_metrics(profile):
    metrics = []

    for category_id, category in profile.get("categories", {}).items():
        if not category.get("enabled", True):
            continue

        for metric_id, metric in category.get("metrics", {}).items():
            if metric.get("enabled", True):
                metrics.append({
                    "category_id": category_id,
                    "metric_id": metric_id,
                    "direction": metric.get("direction", "higher"),
                })

    return metrics


def _context_coverage(player, coverage_key, numerator_key, denominator_key):
    features = _raw_features(player)

    evidence = player.get(
        "contextual_evidence",
        features.get("contextual_evidence", {}),
    )

    if coverage_key in evidence:
        value = evidence[coverage_key]
        return value if _is_number(value) else None

    numerator = evidence.get(numerator_key)
    denominator = evidence.get(denominator_key)

    if (
        _is_number(numerator)
        and _is_number(denominator)
        and denominator > 0
    ):
        return numerator / denominator

    return None


def evaluate_profile(
    feature_dataset,
    profile,
    comparison_dataset=None,
    minimum_coverage=0.0,
    minimum_reliability=0.0,
    min_sample=5,
    shrinkage_games=10,
):
    """
    Normalize season player features, score an archetype profile,
    and rank the evaluated players.

    feature_dataset and comparison_dataset must be outputs of
    build_season_player_features().

    Comparison values are player-season aggregates, not individual games.
    """

    if isinstance(profile, dict) and profile.get("evaluator") == "three_and_d_wing":
        evaluator_config = dict(profile.get("evaluator_config") or {})
        preset_weights = {
            category_name: category.get("weight", 0)
            for category_name, category in profile.get("categories", {}).items()
            if category.get("enabled", True)
        }

        # Coach sliders set the four category allocations and the split
        # between steals and defensive rebounding. Every other metric weight
        # is defined once, in the evaluator.
        if preset_weights:
            shooting_total = preset_weights.get("three_point_percentage", 0)
            steals_total = preset_weights.get("steals_per_40", preset_weights.get("steals", 0))
            rebounds_total = preset_weights.get("defensive_rebounds_per_40", preset_weights.get("defensive_rebounds", 0))
            scoring_total = preset_weights.get("points_per_40", 0)
            ball_security_total = preset_weights.get("turnovers_per_40", preset_weights.get("turnovers", 0))

            original_total = sum(preset_weights.values())
            if original_total <= 0:
                raise ValueError("3-and-D preset must contain positive metric weights")

            evaluator_config["defensive_activity_weights"] = defensive_weights(
                steals_total, rebounds_total
            )
            evaluator_config["overall_weights"] = {
                "shooting": shooting_total / original_total,
                "defensive_activity": (steals_total + rebounds_total) / original_total,
                "offensive_production": scoring_total / original_total,
                "ball_security": ball_security_total / original_total,
            }
        if "position_group" in profile:
            evaluator_config["wing_positions"] = profile["position_group"].get(
                "positions", evaluator_config.get("wing_positions", [])
            )
        evaluator_config["minimum_overall_sample_reliability"] = minimum_reliability
        evaluator_config["minimum_overall_coverage"] = minimum_coverage
        return evaluate_three_and_d_wings(
            feature_dataset=feature_dataset,
            config=evaluator_config,
            comparison_dataset=comparison_dataset,
        )

    if not isinstance(profile, dict):
        raise TypeError("profile must be the dictionary returned by build_profile()")

    if min_sample < 1:
        raise ValueError("min_sample must be positive")

    if shrinkage_games <= 0:
        raise ValueError("shrinkage_games must be positive")

    comparison_dataset = comparison_dataset or feature_dataset

    evaluation_season = feature_dataset.get("season")
    comparison_season = comparison_dataset.get("season")

    if (
        evaluation_season is not None
        and comparison_season is not None
        and evaluation_season != comparison_season
    ):
        raise ValueError("Evaluation and comparison datasets must use the same season")

    evaluation_cutoff = feature_dataset.get("cutoff_date")
    comparison_cutoff = comparison_dataset.get("cutoff_date")

    if (
        evaluation_cutoff is not None
        and comparison_cutoff is not None
        and evaluation_cutoff != comparison_cutoff
    ):
        raise ValueError("Evaluation and comparison datasets must use the same cutoff date")

    evaluation_players_all = _get_players(feature_dataset)
    comparison_players_all = _get_players(comparison_dataset)

    position_group = profile.get("position_group")

    if position_group is not None:
        if not isinstance(position_group, dict):
            raise ValueError("position_group must be a dictionary")

        allowed_positions = position_group.get("positions")

        if (
            not isinstance(allowed_positions, list)
            or not allowed_positions
            or any(
                not isinstance(position, str) or not position.strip()
                for position in allowed_positions
            )
        ):
            raise ValueError(
                "position_group.positions must be a non-empty list of strings"
            )

        allowed_positions = {
            position.strip().upper()
            for position in allowed_positions
        }

        def belongs_to_position_group(player):
            position = player.get("position")
            if not isinstance(position, str):
                return False
            return position.strip().upper() in allowed_positions

        evaluation_players = [
            player for player in evaluation_players_all
            if belongs_to_position_group(player)
        ]

        comparison_players = [
            player for player in comparison_players_all
            if belongs_to_position_group(player)
        ]

        position_group_metadata = {
            "label": position_group.get("label", "Custom position group"),
            "positions": sorted(allowed_positions),
            "evaluation_players_total": len(evaluation_players_all),
            "evaluation_players_included": len(evaluation_players),
            "evaluation_players_excluded": (
                len(evaluation_players_all) - len(evaluation_players)
            ),
            "comparison_players_total": len(comparison_players_all),
            "comparison_players_included": len(comparison_players),
            "comparison_players_excluded": (
                len(comparison_players_all) - len(comparison_players)
            ),
        }
    else:
        evaluation_players = evaluation_players_all
        comparison_players = comparison_players_all
        position_group_metadata = None

    comparison_players_after_position_filter = len(comparison_players)

    # The comparison population must satisfy the same role/eligibility rules
    # as the evaluated profile. Otherwise low-minute or low-volume players can
    # distort percentiles even though they can never qualify for the ranking.
    if profile.get("hard_filters"):
        comparison_players = [
            player for player in comparison_players
            if evaluate_hard_filters(
                profile, _metric_values(player)
            )["passed"]
        ]

    comparison_population_metadata = {
        "players_total": len(comparison_players_all),
        "players_after_position_filter": comparison_players_after_position_filter,
        "players_after_hard_filters": len(comparison_players),
        "players_excluded_by_hard_filters": (
            comparison_players_after_position_filter - len(comparison_players)
        ),
    }

    if position_group_metadata is not None:
        position_group_metadata.update({
            "comparison_players_before_hard_filters": (
                comparison_players_after_position_filter
            ),
            "comparison_players_included": len(comparison_players),
            "comparison_players_excluded": (
                len(comparison_players_all) - len(comparison_players)
            ),
            "comparison_players_excluded_by_hard_filters": (
                comparison_players_after_position_filter - len(comparison_players)
            ),
        })

    metric_definitions = _enabled_metrics(profile)

    if not metric_definitions:
        raise ValueError("Profile has no enabled metrics")

    # Prepare the player-season comparison population for every metric.
    comparison_values = {}

    for definition in metric_definitions:
        metric_id = definition["metric_id"]
        registry_entry = get_metric(metric_id)

        if registry_entry is None:
            raise ValueError(f"Unknown metric in profile: {metric_id}")

        if registry_entry.get("availability") == "unsupported":
            raise ValueError(f"Unsupported metric in profile: {metric_id}")

        values = []

        for player in comparison_players:
            value = _metric_values(player).get(metric_id)
            sample_size = _valid_game_observations(player, metric_id)

            if _is_number(value) and sample_size >= min_sample:
                values.append(value)

        comparison_values[metric_id] = values

    scoring_players = []
    evidence_by_player = {}

    for player in evaluation_players:
        player_id = player.get("player_id")

        if player_id is None:
            raise ValueError("Every evaluated player requires player_id")

        raw_metrics = _metric_values(player)
        percentiles = {}
        reliability = {}
        metric_evidence = {}
        available_metrics = []

        for definition in metric_definitions:
            metric_id = definition["metric_id"]
            direction = definition["direction"]
            registry_entry = get_metric(metric_id)
            raw_value = raw_metrics.get(metric_id)

            evidence = {
                "metric_id": metric_id,
                "raw_value": raw_value,
                "direction": direction,
                "availability": registry_entry.get("availability"),
                "comparison_population": len(
                    comparison_values[metric_id]
                ),
                "sample_size": 0,
                "percentile": None,
                "adjusted_percentile": None,
                "scoring_percentile": None,
                "sample_reliability": 0.0,
                "opponent_difficulty": None,
                "opponent_difficulty_sample": 0,
                "opponent_difficulty_coverage": 0.0,
                "evidence_confidence_index": None,
                "eligible": False,
                "status": "UNAVAILABLE",
            }

            if (
                not _is_number(raw_value)
                and registry_entry.get("availability") == "enrichment_required"
            ):
                evidence["status"] = "ENRICHMENT_REQUIRED"

            elif not _is_number(raw_value):
                evidence["status"] = "MISSING_PLAYER_METRIC"

            elif registry_entry.get("availability") == "unsupported":
                evidence["status"] = "UNSUPPORTED"

            else:
                sample_size = _valid_game_observations(
                    player,
                    metric_id,
                )

                normalized = normalize_metric(
                    raw_value,
                    comparison_values[metric_id],
                    sample_size,
                    min_sample=min_sample,
                    shrinkage_games=shrinkage_games,
                )

                opponent_difficulty, contextual_sample = (
                    _metric_opponent_difficulty(player, metric_id)
                )
                opponent_difficulty_coverage = (
                    contextual_sample / sample_size
                    if sample_size > 0 else 0.0
                )
                # Missing opponent ratings are unknown, not weak opponents.
                # Shrink the observed difficulty toward neutral in proportion
                # to how many valid player-game observations have ratings.
                coverage_adjusted_difficulty = (
                    0.5 + (opponent_difficulty - 0.5)
                    * opponent_difficulty_coverage
                    if opponent_difficulty is not None
                    else None
                )
                evidence.update({
                    "sample_size": sample_size,
                    "percentile": normalized["percentile"],
                    "adjusted_percentile": normalized["adjusted_percentile"],
                    "sample_reliability": normalized["sample_reliability"],
                    "opponent_difficulty": opponent_difficulty,
                    "opponent_difficulty_sample": contextual_sample,
                    "opponent_difficulty_coverage": opponent_difficulty_coverage,
                    "coverage_adjusted_opponent_difficulty": coverage_adjusted_difficulty,
                    # Confidence is deliberately not calculated from opponent
                    # ratings. Sample reliability and opponent context are
                    # separate evidence dimensions.
                    "evidence_confidence_index": None,
                    "eligible": normalized["eligible"],
                })

                if not comparison_values[metric_id]:
                    evidence["status"] = "NO_COMPARISON_POPULATION"

                elif sample_size == 0:
                    evidence["status"] = "NO_VALID_GAME_OBSERVATIONS"

                elif not normalized["eligible"]:
                    evidence["status"] = "INSUFFICIENT_SAMPLE"

                else:
                    adjusted = normalized["adjusted_percentile"]

                    percentiles[metric_id] = adjusted
                    reliability[metric_id] = normalized["sample_reliability"]
                    available_metrics.append(metric_id)

                    evidence["scoring_percentile"] = (
                        100.0 - adjusted if direction == "lower" else adjusted
                    )
                    evidence["status"] = "AVAILABLE"

            metric_evidence[metric_id] = evidence

        coverage = calculate_data_coverage(
            available_metrics,
            [item["metric_id"] for item in metric_definitions],
        )

        scoring_players.append({
            "player_id": player_id,
            "percentiles": percentiles,
            "metric_reliability": reliability,
            "raw_metrics": raw_metrics,
        })

        evidence_by_player[player_id] = {
            "metric_evidence": metric_evidence,
            "data_coverage": coverage,
            "opponent_context_coverage": _context_coverage(
                player,
                "opponent_context_coverage",
                "games_with_opponent_context",
                "games",
            ),
            "opponent_rating_coverage": _context_coverage(
                player,
                "opponent_rating_coverage",
                "games_with_opponent_ratings",
                "games",
            ),
        }

    ranking = rank_players(
        profile,
        scoring_players,
        minimum_coverage=minimum_coverage,
        minimum_reliability=minimum_reliability,
    )

    # Attach the detailed evidence to the existing ranking results.
    for result in ranking["all_results"]:
        evidence = evidence_by_player[result["player_id"]]
        result.update(evidence)

    ranking.update({
        "season": evaluation_season,
        "cutoff_date": evaluation_cutoff,
        "comparison_season": comparison_season,
        "comparison_cutoff_date": comparison_cutoff,
        "position_group": position_group_metadata,
        "comparison_population": comparison_population_metadata,
        "metrics_evaluated": len(metric_definitions),
        "minimum_sample": min_sample,
        "evidence_confidence_method": (
            "Not calculated: statistical sample reliability, data coverage, "
            "and opponent context are reported separately."
        ),
        "shrinkage_games": shrinkage_games,
    })

    return ranking


