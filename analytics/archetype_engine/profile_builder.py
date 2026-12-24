from copy import deepcopy
from analytics.archetype_engine.metric_registry import get_metric

class ProfileValidationError(ValueError):
    pass


def create_profile(
    name,
    description="",
    owner_id=None,
    visibility="private",
):
    if not isinstance(name, str) or not name.strip():
        raise ProfileValidationError("Profile name is required")

    if visibility not in ("private", "shared", "platform"):
        raise ProfileValidationError("Invalid visibility")

    return {
        "name": name.strip(),
        "description": description,
        "owner_id": owner_id,
        "visibility": visibility,
        "categories": {},
        "hard_filters": [],
        "version": 1,
    }


def add_category(profile, category_id, name, weight, enabled=True):
    if not category_id or category_id in profile["categories"]:
        raise ProfileValidationError("Invalid or duplicate category")

    if not isinstance(weight, (int, float)) or isinstance(weight, bool):
        raise ProfileValidationError("Category weight must be numeric")

    if weight < 0:
        raise ProfileValidationError("Category weight cannot be negative")

    profile["categories"][category_id] = {
        "name": name,
        "weight": float(weight),
        "enabled": bool(enabled),
        "metrics": {},
    }

    return profile


def add_metric(
    profile,
    category_id,
    metric_id,
    weight,
    enabled=True,
    direction=None,
):
    if category_id not in profile["categories"]:
        raise ProfileValidationError("Category does not exist")

    category = profile["categories"][category_id]

    if not metric_id or metric_id in category["metrics"]:
        raise ProfileValidationError("Invalid or duplicate metric")

    if not isinstance(weight, (int, float)) or isinstance(weight, bool):
        raise ProfileValidationError("Metric weight must be numeric")

    if weight < 0:
        raise ProfileValidationError("Metric weight cannot be negative")

    definition = get_metric(metric_id)
    if direction is None:
        direction = (definition or {}).get("default_direction", "higher")
    if direction not in ("higher", "lower", "target"):
        raise ProfileValidationError("Invalid metric direction")

    category["metrics"][metric_id] = {
        "weight": float(weight),
        "enabled": bool(enabled),
        "direction": direction,
        "target": None,
    }

    return profile


def set_metric_target(profile, category_id, metric_id, target):
    try:
        metric = profile["categories"][category_id]["metrics"][metric_id]
    except KeyError as exc:
        raise ProfileValidationError("Metric does not exist") from exc

    if metric["direction"] != "target":
        raise ProfileValidationError(
            "Target value requires direction='target'"
        )

    if not isinstance(target, (int, float)) or isinstance(target, bool):
        raise ProfileValidationError("Target must be numeric")

    metric["target"] = float(target)
    return profile


def add_hard_filter(
    profile,
    metric_id,
    operator,
    value,
    required=True,
):
    allowed_operators = ("gte", "lte", "eq", "in", "not_in")

    if operator not in allowed_operators:
        raise ProfileValidationError("Unsupported filter operator")

    if not metric_id:
        raise ProfileValidationError("Filter metric is required")

    profile["hard_filters"].append({
        "metric_id": metric_id,
        "operator": operator,
        "value": value,
        "required": bool(required),
    })

    return profile


def validate_profile(profile):
    errors = []

    if not profile.get("name"):
        errors.append("Profile name is required")

    categories = profile.get("categories", {})

    active_categories = [
        category for category in categories.values()
        if category["enabled"]
    ]

    category_weight_total = sum(
        category["weight"] for category in active_categories
    )

    if active_categories and abs(category_weight_total - 100) > 1e-8:
        errors.append("Active category weights must sum to 100")

    for category_id, category in categories.items():
        active_metrics = [
            metric for metric in category["metrics"].values()
            if metric["enabled"]
        ]

        if category["enabled"] and not active_metrics:
            errors.append(
                f"Enabled category '{category_id}' has no active metrics"
            )

        metric_weight_total = sum(
            metric["weight"] for metric in active_metrics
        )

        if active_metrics and abs(metric_weight_total - 100) > 1e-8:
            errors.append(
                f"Active metric weights in '{category_id}' must sum to 100"
            )

        for metric_id, metric in category["metrics"].items():
            if metric["direction"] not in ("higher", "lower", "target"):
                errors.append(f"Invalid direction for metric '{metric_id}'")

            if metric["enabled"]:
                definition = get_metric(metric_id)

                if definition is None:
                    errors.append(f"Unknown metric '{metric_id}'")
                elif definition["availability"] == "unsupported":
                    errors.append(f"Metric '{metric_id}' is unsupported")

            if (
                metric["enabled"]
                and metric["direction"] == "target"
                and metric["target"] is None
            ):
                errors.append(
                    f"Target metric '{metric_id}' requires a target value"
                )

    return {
        "valid": not errors,
        "errors": errors,
        "category_weight_total": category_weight_total,
    }

def build_profile(profile):
    """Return an independent, validated profile configuration."""
    result = validate_profile(profile)

    if not result["valid"]:
        raise ProfileValidationError("; ".join(result["errors"]))

    return deepcopy(profile)
