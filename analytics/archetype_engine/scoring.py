from analytics.archetype_engine.profile_builder import validate_profile


def _orient_score(percentile, direction, target=None):
    if percentile is None:
        return None

    if direction == "higher":
        return percentile

    if direction == "lower":
        return 100.0 - percentile

    if direction == "target":
        if target is None:
            return None
        distance = abs(percentile - target)
        return max(0.0, 100.0 - distance)

    raise ValueError(f"Unsupported direction: {direction}")


def evaluate_hard_filters(profile, raw_metrics):
    """Evaluate profile filters separately from weighted preferences."""
    results = []

    for rule in profile.get("hard_filters", []):
        metric_id = rule["metric_id"]
        actual = raw_metrics.get(metric_id)
        operator = rule["operator"]
        expected = rule["value"]

        if actual is None:
            passed = not rule["required"]
            status = "MISSING"
        else:
            if operator == "gte":
                passed = actual >= expected
            elif operator == "lte":
                passed = actual <= expected
            elif operator == "eq":
                passed = actual == expected
            elif operator == "in":
                passed = actual in expected
            elif operator == "not_in":
                passed = actual not in expected
            else:
                raise ValueError(f"Unsupported filter operator: {operator}")

            status = "PASS" if passed else "FAIL"

        results.append({
            "metric_id": metric_id,
            "status": status,
            "passed": passed,
            "required": rule["required"],
            "actual": actual,
            "expected": expected,
        })

    required_pass = all(
        result["passed"]
        for result in results
        if result["required"]
    )

    return {
        "passed": required_pass,
        "results": results,
    }


def score_profile(profile, player_metrics, metric_reliability=None, raw_metrics=None):
    """
    Score a player against a validated archetype profile.

    player_metrics values are expected to be percentiles from 0 to 100.
    Missing metrics are excluded and remaining weights are renormalized.
    """
    validation = validate_profile(profile)

    if not validation["valid"]:
        raise ValueError(
            "Invalid profile: " + "; ".join(validation["errors"])
        )

    metric_reliability = metric_reliability or {}

    filters = evaluate_hard_filters(profile, raw_metrics or {})

    category_results = []
    total_weighted_score = 0.0
    total_available_weight = 0.0
    total_configured_weight = 0.0
    metric_evidence = []

    for category_id, category in profile["categories"].items():
        if not category["enabled"]:
            continue

        category_weight = category["weight"]
        category_score = 0.0
        category_available_weight = 0.0
        category_configured_weight = 0.0
        category_metrics = []

        for metric_id, config in category["metrics"].items():
            if not config["enabled"]:
                continue

            effective_weight = (
                category_weight * config["weight"] / 100.0
            )

            category_configured_weight += config["weight"]

            percentile = player_metrics.get(metric_id)
            # Missing reliability is unknown evidence, not perfect evidence.
            reliability = metric_reliability.get(metric_id, 0.0)

            if percentile is None:
                category_metrics.append({
                    "metric_id": metric_id,
                    "status": "MISSING",
                    "score": None,
                    "effective_weight": effective_weight,
                })
                continue

            if (
                isinstance(percentile, bool)
                or not isinstance(percentile, (int, float))
                or not 0 <= percentile <= 100
            ):
                raise ValueError(
                    f"Invalid percentile for {metric_id}"
                )

            if (
                isinstance(reliability, bool)
                or not isinstance(reliability, (int, float))
                or not 0 <= reliability <= 1
            ):
                raise ValueError(
                    f"Invalid reliability for {metric_id}"
                )

            oriented_score = _orient_score(
                percentile,
                config["direction"],
                config.get("target"),
            )

            category_score += oriented_score * config["weight"]
            category_available_weight += config["weight"]

            category_metrics.append({
                "metric_id": metric_id,
                "status": "AVAILABLE",
                "percentile": percentile,
                "score": oriented_score,
                "reliability": reliability,
                "effective_weight": effective_weight,
                "weighted_contribution": (
                    oriented_score * effective_weight
                ),
            })

            metric_evidence.append({
                "metric_id": metric_id,
                "category_id": category_id,
                "percentile": percentile,
                "score": oriented_score,
                "reliability": reliability,
                "effective_weight": effective_weight,
            })

        if category_available_weight:
            normalized_category_score = (
                category_score / category_available_weight
            )

            available_category_weight = (
                category_weight
                * category_available_weight
                / 100.0
            )

            total_weighted_score += (
                normalized_category_score * available_category_weight
            )

            total_available_weight += available_category_weight

        else:
            normalized_category_score = None
            available_category_weight = 0.0

        total_configured_weight += category_weight

        category_results.append({
            "category_id": category_id,
            "name": category["name"],
            "score": normalized_category_score,
            "configured_weight": category_weight,
            "available_metric_weight": category_available_weight,
            "coverage": (
                category_available_weight / category_configured_weight
                if category_configured_weight else 0.0
            ),
            "metrics": category_metrics,
        })

    fit_score = (
        total_weighted_score / total_available_weight
        if total_available_weight else None
    )

    coverage = (
        total_available_weight / total_configured_weight
        if total_configured_weight else 0.0
    )

    # Reliability must follow each metric's contribution to the configured
    # archetype, not give a tiny-weight metric the same influence as a major one.
    reliability_weight = sum(
        item["effective_weight"] for item in metric_evidence
    )
    average_reliability = (
        sum(item["reliability"] * item["effective_weight"]
            for item in metric_evidence) / reliability_weight
        if reliability_weight > 0 else 0.0
    )

    eligible = (
        filters["passed"]
        and fit_score is not None
        and coverage > 0
    )

    return {
        "profile_name": profile["name"],
        "fit_score": fit_score,
        "coverage": coverage,
        "average_sample_reliability": average_reliability,
        "eligible": eligible,
        "hard_filters": filters,
        "categories": category_results,
        "metric_evidence": metric_evidence,
        "configured_weight": total_configured_weight,
        "available_weight": total_available_weight,
    }

