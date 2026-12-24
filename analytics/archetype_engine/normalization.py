from datetime import date, datetime


def _to_date(value):
    """Convert supported date values into comparable dates."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        ).date()
    raise ValueError(f"Unsupported date value: {value!r}")


def empirical_percentile(value, comparison_values):
    """
    Calculate an empirical percentile using average ranks for ties.
    Missing and non-numeric comparison values are excluded.
    """
    if value is None:
        return None

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Value must be numeric")

    population = [
        item for item in comparison_values
        if item is not None
        and not isinstance(item, bool)
        and isinstance(item, (int, float))
    ]

    if not population:
        return None

    below = sum(item < value for item in population)
    equal = sum(item == value for item in population)

    return 100.0 * (below + 0.5 * equal) / len(population)


def sample_reliability(sample_size, shrinkage_games=10):
    """Return a reliability factor between zero and one."""
    if sample_size < 0:
        raise ValueError("Sample size cannot be negative")

    if shrinkage_games <= 0:
        raise ValueError("Shrinkage games must be positive")

    return sample_size / (sample_size + shrinkage_games)


def normalize_metric(
    value,
    comparison_values,
    sample_size,
    min_sample=5,
    shrinkage_games=10,
):
    """
    Normalize a metric and shrink uncertain percentiles toward 50.

    The raw percentile and adjusted percentile remain separate.
    """
    if min_sample < 1:
        raise ValueError("Minimum sample must be positive")

    percentile = empirical_percentile(value, comparison_values)

    reliability = sample_reliability(
        sample_size,
        shrinkage_games,
    )

    adjusted = (
        50.0 + (percentile - 50.0) * reliability
        if percentile is not None
        else None
    )

    return {
        "percentile": percentile,
        "adjusted_percentile": adjusted,
        "sample_size": sample_size,
        "sample_reliability": reliability,
        "eligible": (
            percentile is not None
            and sample_size >= min_sample
        ),
    }


def calculate_data_coverage(available_metrics, required_metrics):
    """Calculate the fraction of required metrics with valid data."""
    required = list(required_metrics)

    if not required:
        return {
            "coverage": None,
            "available_count": 0,
            "required_count": 0,
            "missing_metrics": [],
        }

    available = set(available_metrics)

    present = [
        metric for metric in required
        if metric in available
    ]

    missing = [
        metric for metric in required
        if metric not in available
    ]

    return {
        "coverage": len(present) / len(required),
        "available_count": len(present),
        "required_count": len(required),
        "missing_metrics": missing,
    }


def historical_comparison_values(
    comparison_records,
    metric,
    cutoff_date,
    date_key="game_date",
    value_key=None,
):
    """
    Extract comparison observations available on or before a cutoff.

    By default, the metric name is used as the value field.
    Records without dates or valid metric values are excluded.
    """
    cutoff = _to_date(cutoff_date)
    field = value_key or metric
    values = []

    for record in comparison_records:
        record_date = record.get(date_key)
        value = record.get(field)

        if record_date is None or value is None:
            continue

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue

        if _to_date(record_date) <= cutoff:
            values.append(value)

    return values


def normalize_historical_metric(
    value,
    comparison_records,
    metric,
    cutoff_date,
    sample_size,
    min_sample=5,
    shrinkage_games=10,
    date_key="game_date",
):
    """Normalize against observations available by the historical cutoff."""
    observations = historical_comparison_values(
        comparison_records,
        metric,
        cutoff_date,
        date_key=date_key,
        value_key=metric,
    )

    result = normalize_metric(
        value,
        observations,
        sample_size,
        min_sample=min_sample,
        shrinkage_games=shrinkage_games,
    )

    result["comparison_population"] = len(observations)
    result["cutoff_date"] = str(_to_date(cutoff_date))

    return result
