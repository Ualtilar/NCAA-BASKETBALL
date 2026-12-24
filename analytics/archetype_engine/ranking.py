from analytics.archetype_engine.scoring import score_profile


def rank_players(
    profile,
    players,
    minimum_coverage=0.0,
    minimum_reliability=0.0,
):
    """
    Rank players using normalized percentiles and separate raw metrics.

    Each player requires:
      player_id
      percentiles
      raw_metrics
      optional metric_reliability
    """
    if not 0 <= minimum_coverage <= 1:
        raise ValueError("Minimum coverage must be between 0 and 1")

    if not 0 <= minimum_reliability <= 1:
        raise ValueError("Minimum reliability must be between 0 and 1")

    results = []
    seen_ids = set()

    for player in players:
        player_id = player.get("player_id")

        if player_id is None:
            raise ValueError("Every player requires a player_id")

        if player_id in seen_ids:
            raise ValueError(f"Duplicate player_id: {player_id}")

        seen_ids.add(player_id)

        result = score_profile(
            profile,
            player.get("percentiles", {}),
            player.get("metric_reliability", {}),
            player.get("raw_metrics", {}),
        )

        eligible = (
            result["eligible"]
            and result["coverage"] >= minimum_coverage
            and result["average_sample_reliability"] >= minimum_reliability
        )

        reasons = _exclusion_reasons(
            result,
            minimum_coverage,
            minimum_reliability,
        )

        results.append({
            "player_id": player_id,
            "fit_score": result["fit_score"],
            "coverage": result["coverage"],
            "average_sample_reliability": (
                result["average_sample_reliability"]
            ),
            "eligible": eligible,
            "exclusion_reasons": reasons,
            "scoring_evidence": result,
        })

    eligible_players = [
        player for player in results if player["eligible"]
    ]

    eligible_players.sort(
        key=lambda player: (
            -player["fit_score"],
            str(player["player_id"]),
        )
    )

    for rank, player in enumerate(eligible_players, start=1):
        player["rank"] = rank

    for player in results:
        if not player["eligible"]:
            player["rank"] = None

    return {
        "profile_name": profile["name"],
        "players_evaluated": len(results),
        "players_eligible": len(eligible_players),
        "players_excluded": len(results) - len(eligible_players),
        "ranked_players": eligible_players,
        "all_results": results,
    }


def _exclusion_reasons(
    result,
    minimum_coverage,
    minimum_reliability,
):
    reasons = []

    if not result["hard_filters"]["passed"]:
        reasons.append("FAILED_REQUIRED_HARD_FILTER")

    if result["fit_score"] is None:
        reasons.append("NO_SCORABLE_METRICS")

    if result["coverage"] < minimum_coverage:
        reasons.append("INSUFFICIENT_DATA_COVERAGE")

    if result["average_sample_reliability"] < minimum_reliability:
        reasons.append("INSUFFICIENT_SAMPLE_RELIABILITY")

    return reasons
