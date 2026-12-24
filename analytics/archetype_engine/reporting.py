def generate_player_report(
    player_id,
    ranking_result,
    metric_descriptions=None,
    film_questions=None,
):
    """Generate an evidence-based archetype scouting report."""

    metric_descriptions = metric_descriptions or {}
    film_questions = film_questions or {}

    player = next(
        (
            item for item in ranking_result["all_results"]
            if item["player_id"] == player_id
        ),
        None,
    )

    if player is None:
        raise ValueError(f"Player not found: {player_id}")

    if ranking_result.get("evaluator") == "three_and_d_wing":
        score = player.get("overall_fit_score")
        eligible = bool(player.get("eligible"))
        reasons = list(player.get("exclusion_reasons", []))

        top = player.get("qualified_top_percent")
        if not eligible:
            verdict = "NOT ELIGIBLE"
        elif score is None:
            verdict = "INSUFFICIENT SCORING EVIDENCE"
        elif top is None:
            verdict = "QUALIFIED ARCHETYPE FIT"
        elif top <= 10:
            verdict = "STRONG ARCHETYPE FIT"
        elif top <= 33:
            verdict = "GOOD ARCHETYPE FIT"
        elif top <= 66:
            verdict = "MODERATE ARCHETYPE FIT"
        else:
            verdict = "LIMITED ARCHETYPE FIT"

        descriptions = {
            "three_point_percentage": "Three-point percentage",
            "three_point_attempts_per_40": "Three-point attempts per 40",
            "free_throw_percentage": "Free-throw percentage",
            "steals_per_40": "Steals per 40",
            "defensive_rebounds_per_40": "Defensive rebounds per 40",
            "blocks_per_40": "Blocks per 40",
            "fouls_per_40": "Personal fouls per 40",
            "points_per_40": "Points per 40",
            "true_shooting_percentage": "True shooting percentage",
            "turnovers_per_40": "Turnovers per 40",
        }

        # Indicators come from the evaluator's own contributions, so the report
        # can only describe metrics that actually enter the score.
        positive = []
        negative = []
        missing = []
        for entry in player.get("contributions", []):
            metric_id = entry["metric_id"]
            percentile = entry.get("percentile")
            item = {
                **entry,
                "description": descriptions.get(metric_id, metric_id),
                "oriented_score": percentile,
            }
            if percentile is None:
                missing.append(item)
            elif percentile >= 60:
                positive.append(item)
            elif percentile < 40:
                negative.append(item)

        if (player.get("archetype_status") == "SHOOTING_UNPROVEN_WATCHLIST"):
            verdict = "DEFENSE-FIRST WATCHLIST: SHOOTING NOT ESTABLISHED"

        questions = list(player.get("film_questions", []))
        if film_questions:
            for item in positive + negative + missing:
                for question in film_questions.get(item["metric_id"], []):
                    if question not in questions:
                        questions.append(question)

        limitations = list(player.get("limitations", []))
        limitations.extend([
            "Sample reliability describes how much the statistics can be trusted; it is not a measure of ability.",
            "Opponent-adjusted evidence confidence and opponent-rating coverage are not calculated by this specialized evaluator.",
            "Defensive box-score activity does not verify perimeter-defense ability.",
        ])

        return {
            "player_id": player_id,
            "archetype": "3-and-D Wing",
            "rank": player.get("rank"),
            "watchlist_rank": player.get("watchlist_rank"),
            "archetype_status": player.get("archetype_status"),
            "category_scores": {
                "shooting": player.get("shooting_score"),
                "defensive_activity": player.get("defensive_activity_score"),
                "offensive_production": player.get("offensive_production_score"),
                "ball_security": player.get("ball_security_score"),
            },
            "contributions": player.get("contributions", []),
            "verdict": verdict,
            "fit_score": score,
            "coverage": player.get("overall_coverage"),
            "sample_reliability": player.get("overall_sample_reliability"),
            "sample_reliability_label": "Weighted overall sample reliability",
            "three_point_sample_reliability": player.get("shooting_reliability"),
            "opponent_context_coverage": None,
            "opponent_rating_coverage": None,
            "evidence_confidence_method": ranking_result.get(
                "evidence_confidence_method"
            ),
            "eligible": eligible,
            "exclusion_reasons": reasons,
            "positive_indicators": positive,
            "negative_indicators": negative,
            "missing_metrics": missing,
            "film_questions": questions,
            "limitations": limitations,
        
            "film_review_recommended": True,
            "defensive_classification_status": "UNVERIFIED_PENDING_FILM",
            "defensive_film_assessment": {
                "status": "FILM_REVIEW_RECOMMENDED",
                "verified_by_box_score": False,
                "questions": [
                    "Can the player contain opposing guards and wings on the ball?",
                    "Can the player navigate screens and recover to assignments?",
                    "Are closeouts controlled and effective?",
                    "Does the player make correct off-ball rotations and help decisions?",
                    "Can the player defend multiple perimeter positions and switch?",
                ],
                "interpretation": (
                    "Statistical fit and box-score defensive activity do not verify "
                    "perimeter defense. Film review is required before a final "
                    "3-and-D classification."
                ),
            },
        }

    evidence = player["scoring_evidence"]
    contextual_metric_evidence = player.get("metric_evidence", {})

    positive = []
    negative = []
    missing = []

    for metric in evidence["metric_evidence"]:
        metric_id = metric["metric_id"]
        score = metric["score"]

        contextual = contextual_metric_evidence.get(metric_id, {})
        item = {
            "metric_id": metric_id,
            "description": metric_descriptions.get(metric_id, metric_id),
            "percentile": metric["percentile"],
            "oriented_score": score,
            "reliability": metric["reliability"],
            "category": metric["category_id"],
            "opponent_difficulty": contextual.get("opponent_difficulty"),
            "opponent_difficulty_sample": contextual.get(
                "opponent_difficulty_sample", 0
            ),
            "opponent_difficulty_coverage": contextual.get(
                "opponent_difficulty_coverage", 0.0
            ),
            "coverage_adjusted_opponent_difficulty": contextual.get(
                "coverage_adjusted_opponent_difficulty"
            ),
            "evidence_confidence_index": contextual.get(
                "evidence_confidence_index"
            ),
        }

        if score >= 60:
            positive.append(item)
        elif score < 40:
            negative.append(item)

    for category in evidence["categories"]:
        for metric in category["metrics"]:
            if metric["status"] == "MISSING":
                missing.append({
                    "metric_id": metric["metric_id"],
                    "category": category["category_id"],
                    "description": metric_descriptions.get(
                        metric["metric_id"],
                        metric["metric_id"],
                    ),
                })

    questions = []

    for item in positive + negative + missing:
        metric_id = item["metric_id"]

        for question in film_questions.get(metric_id, []):
            if question not in questions:
                questions.append(question)

    if not questions:
        questions.append(
            "Does game film support the statistical archetype fit?"
        )

    if not player["eligible"]:
        verdict = "NOT ELIGIBLE"
    elif player["fit_score"] >= 80:
        verdict = "STRONG ARCHETYPE FIT"
    elif player["fit_score"] >= 65:
        verdict = "GOOD ARCHETYPE FIT"
    elif player["fit_score"] >= 50:
        verdict = "MODERATE ARCHETYPE FIT"
    else:
        verdict = "LIMITED ARCHETYPE FIT"

    return {
        "player_id": player_id,
        "archetype": ranking_result["profile_name"],
        "rank": player["rank"],
        "verdict": verdict,
        "fit_score": player["fit_score"],
        "coverage": player["coverage"],
        "sample_reliability": player[
            "average_sample_reliability"
        ],
        "opponent_context_coverage": player.get(
            "opponent_context_coverage"
        ),
        "opponent_rating_coverage": player.get(
            "opponent_rating_coverage"
        ),
        "evidence_confidence_method": ranking_result.get(
            "evidence_confidence_method"
        ),
        "eligible": player["eligible"],
        "exclusion_reasons": player["exclusion_reasons"],
        "positive_indicators": positive,
        "negative_indicators": negative,
        "missing_metrics": missing,
        "film_questions": questions,
        "limitations": [
            "Archetype fit measures similarity to the selected profile.",
            "Fit does not establish professional potential.",
            "Statistical evidence requires film and contextual verification.",
        ],
    }
