"""
Evidence-aware 3-and-D Wing evaluation.

Scoring definition (the only one; the app, report and ranking all read it):

1. Every rate is rebuilt from played games. A game missing a statistic adds no
   exposure for that statistic, so missing is never read as zero.
2. Every rate is shrunk toward its cohort mean (empirical Bayes):
   estimate = (successes + k * cohort_mean) / (exposure + k)
   k is estimated from the cohort, so noisy statistics are shrunk harder.
3. A metric score is where the player's estimate falls in the cohort's observed
   spread (defensive events: within guards or forwards). A noisy statistic has
   a narrow spread of estimates, so it moves the score less.
4. A category score is the weighted mean of its metric scores; the overall
   score is the weighted mean of the category scores. No multipliers.
5. Archetype standards are yes/no eligibility rules, reported as reasons.

Defensive box-score statistics are activity proxies only; they do not establish
perimeter-defense quality.
"""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from copy import deepcopy
from math import isfinite
from typing import Any


# Weight of the "core" defensive events that the two coach sliders divide.
DEFENSE_CORE_SHARE = 0.75


def defensive_weights(steals_slider: float, rebound_slider: float) -> dict:
    """Defensive metric weights for the given steals/rebounding slider values."""
    core = steals_slider + rebound_slider
    return {
        "steals_per_40": DEFENSE_CORE_SHARE * steals_slider / core if core > 0 else 0.0,
        "defensive_rebounds_per_40": DEFENSE_CORE_SHARE * rebound_slider / core if core > 0 else 0.0,
        "blocks_per_40": 0.18,
        "fouls_per_40": 0.07,
    }


DEFAULT_CONFIG = {
    "minimum_games": 8,
    "minimum_minutes": 200.0,
    "minimum_minutes_per_game": 15.0,
    "minimum_three_point_attempts": 40,
    "minimum_three_point_attempts_per_40": 5.0,
    "minimum_three_point_percentage": 0.30,
    "minimum_metric_sample_games": 1,
    # Share of the comparison cohort a player's defensive composite must beat.
    "minimum_defensive_percentile": 25.0,
    "watchlist_defensive_percentile": 75.0,
    # Cohort-relative standards and estimates need a real cohort.
    "minimum_cohort_for_estimates": 50,
    "wing_positions": {"G", "F", "G-F", "F-G", "GF", "FG", "W", "SG", "SF", "PF"},
    "preferred_height_inches": (76, 81),
    "shooting_weights": {
        "three_point_percentage": 0.50,
        "three_point_attempts_per_40": 0.35,
        "free_throw_percentage": 0.15,
    },
    "defensive_activity_weights": defensive_weights(25, 15),
    "offensive_production_weights": {
        "points_per_40": 0.50,
        "true_shooting_percentage": 0.50,
    },
    "ball_security_weights": {"turnovers_per_40": 1.0},
    "overall_weights": {
        "shooting": 0.40,
        "defensive_activity": 0.40,
        "offensive_production": 0.10,
        "ball_security": 0.10,
    },
    "minimum_overall_sample_reliability": 0.0,
    "minimum_overall_coverage": 0.0,
}

CATEGORIES = (
    ("shooting", "shooting_weights"),
    ("defensive_activity", "defensive_activity_weights"),
    ("offensive_production", "offensive_production_weights"),
    ("ball_security", "ball_security_weights"),
)

# metric -> (numerator stats, exposure stats, kind, lower_is_better)
METRICS = {
    "three_point_percentage": ("three_pointers_made", "three_pointers_attempted", "proportion", False),
    "three_point_attempts_per_40": ("three_pointers_attempted", "minutes", "rate", False),
    "free_throw_percentage": ("free_throws_made", "free_throws_attempted", "proportion", False),
    "steals_per_40": ("steals", "minutes", "rate", False),
    "defensive_rebounds_per_40": ("defensive_rebounds", "minutes", "rate", False),
    "blocks_per_40": ("blocks", "minutes", "rate", False),
    "fouls_per_40": ("personal_fouls", "minutes", "rate", True),
    "points_per_40": ("points", "minutes", "rate", False),
    "true_shooting_percentage": ("half_points", "true_shot_attempts", "proportion", False),
    "turnovers_per_40": ("turnovers", "minutes", "rate", True),
}
# Guards and forwards differ in every defensive event (guards steal more;
# forwards rebound, block and foul more), so all four are position-relative.
POSITION_RELATIVE = (
    "steals_per_40", "defensive_rebounds_per_40", "blocks_per_40", "fouls_per_40",
)
CORE_METRICS = (
    "three_point_percentage", "three_point_attempts_per_40",
    "steals_per_40", "defensive_rebounds_per_40",
)

# Used only when the cohort is too small to estimate from: (mean, k).
# Rate means are per minute and k is in minutes; proportion k is in attempts.
FALLBACK_PRIORS = {
    "three_point_percentage": (0.340, 450.0),
    "three_point_attempts_per_40": (0.128, 27.0),
    "free_throw_percentage": (0.733, 25.0),
    "steals_per_40": (0.036, 200.0),
    "defensive_rebounds_per_40": (0.109, 110.0),
    "blocks_per_40": (0.014, 90.0),
    "fouls_per_40": (0.082, 170.0),
    "points_per_40": (0.390, 31.0),
    "true_shooting_percentage": (0.550, 150.0),
    "turnovers_per_40": (0.058, 170.0),
}
K_BOUNDS = {"rate": (10.0, 1000.0), "proportion": (10.0, 750.0)}


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(float(value))


def _safe_div(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or denominator is None or denominator <= 0:
        return None
    return numerator / denominator


def _raw(player: dict) -> dict:
    return player.get("raw_features") or player.get("features") or {}


def _dict(player: dict, key: str) -> dict:
    value = _raw(player).get(key)
    return value if isinstance(value, dict) else {}


def _totals(player: dict) -> dict:
    # This evaluator scores opportunity-adjusted rates, so use totals from
    # positive-minute appearances whenever the feature builder supplies them.
    return _dict(player, "totals_with_minutes") or _dict(player, "totals")


def _samples(player: dict) -> dict:
    """Merge direct-stat and ratio sample counts from feature aggregation."""
    result = dict(_dict(player, "metric_sample_counts"))
    result.update(_dict(player, "ratio_sample_counts"))
    return result


def _sample_count(player: dict, key: str) -> int | None:
    raw = _raw(player)
    records = raw.get("game_features") or player.get("game_features") or []
    if isinstance(records, list) and records:
        # Prefer observed game rows over cached aggregates so MIN=0 rows do
        # not inflate the metric's participation sample.
        return sum(
            1 for game in records
            if isinstance(game, dict)
            and game.get("data_quality") != "EXPLICIT_DNP"
            and _number(game.get("minutes"))
            and game.get("minutes") > 0
            and _number(game.get(key))
        )

    count = _samples(player).get(key)
    if _number(count):
        return int(count)
    return None


def _games(player: dict) -> int:
    raw = _raw(player)
    records = raw.get("game_features") or player.get("game_features") or []
    if isinstance(records, list) and records:
        # Cached aggregate counts can include a recorded MIN=0 row. A player
        # did not log playing time in that game, so it must not satisfy the
        # evaluator's minimum-games participation gate.
        return sum(
            1 for game in records
            if isinstance(game, dict)
            and _number(game.get("minutes"))
            and game["minutes"] > 0
            and game.get("data_quality") != "EXPLICIT_DNP"
        )
    for key in ("games_with_minutes", "games_with_performance_data"):
        if _number(raw.get(key)):
            return int(raw[key])
    return int(player.get("games_played", 0)) if _number(player.get("games_played")) else 0


def _minutes(player: dict) -> float:
    raw = _raw(player)
    total = _totals(player).get("minutes")
    if _number(total):
        return float(total)
    if _number(raw.get("total_minutes")):
        return float(raw["total_minutes"])
    records = raw.get("game_features") or player.get("game_features") or []
    if isinstance(records, list):
        return sum(float(g["minutes"]) for g in records if isinstance(g, dict) and _number(g.get("minutes")))
    return 0.0


def _total(
    player: dict, key: str, minimum_sample_games: int = 1
) -> float | None:
    """Return an actual total only; never multiply an average by GP."""
    value = _totals(player).get(key)
    count = _sample_count(player, key)
    if count is not None and count < minimum_sample_games:
        return None
    return float(value) if _number(value) else None


def _parse_height(value: Any) -> float | None:
    if _number(value):
        n = float(value)
        if 5 <= n <= 7.5:
            return n * 12
        return n if 60 <= n <= 90 else None
    if not isinstance(value, str) or not value.strip():
        return None
    s = value.strip().lower().replace(" ", "")
    try:
        if "'" in s:
            feet, rest = s.split("'", 1)
            return int(feet) * 12 + float(rest.replace('"', '').replace("in", "") or 0)
        if "-" in s:
            feet, inches = s.split("-", 1)
            return int(feet) * 12 + float(inches)
        n = float(s.replace('"', '').replace("in", ""))
        return n if 60 <= n <= 90 else None
    except (ValueError, TypeError):
        return None


def _position(player: dict) -> str | None:
    value = player.get("position", _raw(player).get("position"))
    if not isinstance(value, str) or not value.strip():
        return None
    return value.upper().replace("/", "-").replace(" ", "")


def _physical(player: dict, cfg: dict) -> dict:
    height = _parse_height(player.get("height_inches", player.get("height")))
    weight = player.get("weight_lbs", player.get("weight"))
    weight = float(weight) if _number(weight) else None
    low, high = cfg["preferred_height_inches"]
    height_context = (
        "UNKNOWN" if height is None else
        "TYPICAL_WING_RANGE" if low <= height <= high else
        "SMALLER_WING" if height < low else "LARGE_WING"
    )
    return {
        "position": _position(player),
        "height_inches": height,
        "height_display": f"{int(height // 12)}'{int(round(height % 12))}\"" if height is not None else None,
        "weight_lbs": weight,
        "height_context": height_context,
        "position_available": _position(player) is not None,
        "physical_data_available": height is not None or weight is not None,
        "used_in_skill_score": False,
    }


def _is_wing(player: dict, cfg: dict) -> tuple[bool, list[str]]:
    position = _position(player)
    if position is None:
        return False, ["POSITION_UNAVAILABLE"]
    if position not in cfg["wing_positions"]:
        return False, ["POSITION_OUTSIDE_WING_COHORT"]
    return True, []


def _observed(player: dict, minimum_sample_games: int = 1) -> dict:
    """Return {metric: (successes, exposure)} from positive-minute games."""
    raw = _raw(player)
    records = raw.get("game_features") or player.get("game_features") or []
    games = [
        g for g in records
        if isinstance(g, dict) and g.get("data_quality") != "EXPLICIT_DNP"
        and _number(g.get("minutes")) and g["minutes"] > 0
    ] if isinstance(records, list) else []

    def pair(*stats, needs_minutes=False):
        """Sums over games where every listed stat is present."""
        if records:
            rows = [g for g in games if all(_number(g.get(s)) for s in stats)]
            if len(rows) < max(1, minimum_sample_games):
                return None
            sums = [float(sum(g[s] for g in rows)) for s in stats]
            minutes = float(sum(g["minutes"] for g in rows))
        else:
            values = [_total(player, s, minimum_sample_games) for s in stats]
            if any(v is None for v in values):
                return None
            sums, minutes = values, _minutes(player)
        return (sums, minutes) if minutes > 0 or not needs_minutes else None

    result = {}
    for metric, (numerator, exposure, kind, _) in METRICS.items():
        if metric == "true_shooting_percentage":
            found = pair("points", "field_goals_attempted", "free_throws_attempted")
            if found:
                points, fga, fta = found[0]
                attempts = fga + 0.44 * fta
                if attempts > 0:
                    result[metric] = (points / 2.0, attempts)
        elif kind == "rate":
            found = pair(numerator, needs_minutes=True)
            if found:
                result[metric] = (found[0][0], found[1])
        else:
            found = pair(numerator, exposure)
            if found and found[0][1] > 0:
                result[metric] = (found[0][0], found[0][1])
    return result


def _raw_value(metric: str, pair: tuple | None) -> float | None:
    if pair is None:
        return None
    successes, exposure = pair
    scale = 40.0 if METRICS[metric][2] == "rate" else 1.0
    return successes * scale / exposure


def _player_metrics(player: dict, minimum_metric_sample_games: int = 1) -> dict:
    """Observed (unshrunk) values, for display and eligibility rules."""
    observed = _observed(player, minimum_metric_sample_games)
    values = {metric: _raw_value(metric, observed.get(metric)) for metric in METRICS}
    values["games_played"] = _games(player)
    values["minutes"] = _minutes(player)
    values["three_point_attempts"] = (
        observed["three_point_percentage"][1] if "three_point_percentage" in observed
        else _total(player, "three_pointers_attempted", minimum_metric_sample_games)
    )
    values["three_pointers_made"] = (
        observed["three_point_percentage"][0] if "three_point_percentage" in observed else None
    )
    values["free_throw_attempts"] = (
        observed["free_throw_percentage"][1] if "free_throw_percentage" in observed
        else _total(player, "free_throws_attempted", minimum_metric_sample_games)
    )
    fgm = _total(player, "field_goals_made", minimum_metric_sample_games)
    fga = _total(player, "field_goals_attempted", minimum_metric_sample_games)
    threes = _total(player, "three_pointers_made", minimum_metric_sample_games)
    values["effective_field_goal_percentage"] = _safe_div(
        fgm + 0.5 * threes if fgm is not None and threes is not None else None, fga
    )
    return values


def _estimate_prior(metric: str, pairs: list, minimum_cohort: int) -> tuple[float, float, str]:
    """Method-of-moments beta-binomial / gamma-Poisson prior: (mean, k, source)."""
    kind = METRICS[metric][2]
    pairs = [(s, n) for s, n in pairs if n > 0]
    total = sum(n for _, n in pairs)
    if len(pairs) < minimum_cohort or total <= 0:
        return (*FALLBACK_PRIORS[metric], "FALLBACK_SMALL_COHORT")
    mean = sum(s for s, _ in pairs) / total
    observed_var = sum(n * (s / n - mean) ** 2 for s, n in pairs) / total
    unit_var = mean * (1.0 - mean) if kind == "proportion" else mean
    noise_var = sum(
        (s / n) * (1.0 - s / n) if kind == "proportion" else (s / n)
        for s, n in pairs
    ) / total
    talent_var = observed_var - noise_var
    low, high = K_BOUNDS[kind]
    if talent_var <= 0:
        k = high
    else:
        k = unit_var / talent_var - (1.0 if kind == "proportion" else 0.0)
    return mean, min(high, max(low, k)), "COHORT"


def _position_group(position: str | None) -> str:
    return "F" if position and position.split("-")[0] in ("F", "SF", "PF", "C") else "G"


def _midrank(value: float, ordered: list) -> float:
    less = bisect_left(ordered, value)
    equal = bisect_right(ordered, value) - less
    return 100.0 * (less + 0.5 * equal) / len(ordered)


def _weighted_score(parts: dict, weights: dict) -> tuple[float | None, float]:
    numerator = denominator = 0.0
    total_weight = sum(w for w in weights.values() if _number(w) and w > 0)
    for key, weight in weights.items():
        value = parts.get(key)
        if _number(value) and _number(weight) and weight > 0:
            numerator += float(value) * float(weight)
            denominator += float(weight)
    if denominator <= 0 or total_weight <= 0:
        return None, 0.0
    return numerator / denominator, denominator / total_weight


class _Cohort:
    """Priors and observed distributions built from the comparison players."""

    def __init__(self, players: list, cfg: dict):
        self.cfg = cfg
        minimum = cfg["minimum_cohort_for_estimates"]
        self.rows = []
        for p in players:
            if not isinstance(p, dict) or not _is_wing(p, cfg)[0]:
                continue
            games = _games(p)
            minutes = _minutes(p)
            if (
                games < cfg["minimum_games"]
                or minutes < cfg["minimum_minutes"]
                or minutes / games < cfg["minimum_minutes_per_game"]
            ):
                continue
            self.rows.append((
                _position_group(_position(p)),
                _observed(p, cfg["minimum_metric_sample_games"]),
            ))

        self.priors, self.populations = {}, {}
        for metric in METRICS:
            groups = ("G", "F") if metric in POSITION_RELATIVE else ("ALL",)
            for group in groups:
                group_members = [
                    o for g, o in self.rows
                    if metric in o and group in ("ALL", g)
                ]
                prior_members = group_members
                if group != "ALL" and len(group_members) < minimum:
                    prior_members = [
                        o for _, o in self.rows if metric in o
                    ]
                prior = _estimate_prior(
                    metric, [o[metric] for o in prior_members], minimum
                )
                self.priors[metric, group] = prior
                # Compare posterior estimates within the actual position group.
                self.populations[metric, group] = sorted(
                    self._shrink(metric, o[metric], prior)
                    for o in group_members
                )

        # Defensive standard: always the archetype's own weights, so that coach
        # sliders change ranking emphasis but not who counts as active.
        composites = []
        for group, observed in self.rows:
            score = self.defense_composite(group, observed)
            if score is not None:
                composites.append(score)
        self.defense_composites = sorted(composites)

    @staticmethod
    def _shrink(metric: str, pair: tuple, prior: tuple) -> float:
        successes, exposure = pair
        mean, k = prior[0], prior[1]
        scale = 40.0 if METRICS[metric][2] == "rate" else 1.0
        return scale * (successes + k * mean) / (exposure + k)

    def score_metric(self, metric: str, group: str, observed: dict) -> dict | None:
        if metric not in observed:
            return None
        key = (metric, group if metric in POSITION_RELATIVE else "ALL")
        prior, population = self.priors[key], self.populations[key]
        if not population:
            return None
        estimate = self._shrink(metric, observed[metric], prior)
        percentile = _midrank(estimate, population)
        exposure = observed[metric][1]
        return {
            "estimate": estimate,
            "percentile": 100.0 - percentile if METRICS[metric][3] else percentile,
            "reliability": exposure / (exposure + prior[1]),
            "exposure": exposure,
            "shrinkage_k": prior[1],
            "comparison_group": key[1],
            "comparison_size": len(population),
        }

    def defense_composite(self, group: str, observed: dict) -> float | None:
        if not {"steals_per_40", "defensive_rebounds_per_40"} <= set(observed):
            return None
        weights = self.cfg["defensive_activity_weights"]
        parts = {}
        for metric in weights:
            scored = self.score_metric(metric, group, observed)
            parts[metric] = scored["percentile"] if scored else None
        return _weighted_score(parts, weights)[0]


def evaluate_three_and_d_wings(
    feature_dataset: dict,
    config: dict | None = None,
    comparison_dataset: dict | None = None,
) -> dict:
    """Evaluate season feature records against a same-season wing cohort."""
    cfg = deepcopy(DEFAULT_CONFIG)
    if config:
        for key, value in config.items():
            if key in {name for _, name in CATEGORIES} | {"overall_weights"}:
                cfg[key].update(value)
            else:
                cfg[key] = value
    cfg["wing_positions"] = set(cfg["wing_positions"])
    for key in ("minimum_overall_sample_reliability", "minimum_overall_coverage"):
        if not _number(cfg[key]) or not 0.0 <= cfg[key] <= 1.0:
            raise ValueError(f"{key} must be between 0 and 1")
    for name in [name for _, name in CATEGORIES] + ["overall_weights"]:
        weights = cfg[name]
        if any(not _number(w) or w < 0 for w in weights.values()):
            raise ValueError(f"{name} must be finite and non-negative")
    if sum(cfg["overall_weights"].values()) <= 0:
        raise ValueError("overall_weights must contain a positive weight")
    for category, name in CATEGORIES:
        unknown = [m for m, w in cfg[name].items() if w > 0 and m not in METRICS]
        if unknown:
            raise ValueError(f"Unscorable metrics in {name}: {unknown}")

    if not isinstance(feature_dataset, dict):
        raise TypeError("feature_dataset must be a dictionary")

    def player_list(dataset):
        value = dataset.get("players", [])
        if isinstance(value, dict):
            return [{**v, "player_id": v.get("player_id", k)} for k, v in value.items() if isinstance(v, dict)]
        if not isinstance(value, list):
            raise ValueError("dataset['players'] must be a list or dictionary")
        return value

    players = player_list(feature_dataset)
    comparison_dataset = comparison_dataset or feature_dataset
    comparison_players = player_list(comparison_dataset)
    for key in ("season", "cutoff_date"):
        left, right = feature_dataset.get(key), comparison_dataset.get(key)
        if left and right and left != right:
            raise ValueError(f"Evaluation and comparison datasets must use the same {key}")

    ids = [str(p.get("player_id")) for p in players
           if isinstance(p, dict) and p.get("player_id") is not None]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate player_id in feature dataset")

    cohort = _Cohort(comparison_players, cfg)
    standards_active = len(cohort.rows) >= cfg["minimum_cohort_for_estimates"]
    total_overall = sum(cfg["overall_weights"].values())

    results = []
    for p in players:
        if not isinstance(p, dict):
            continue
        minimum_games = cfg["minimum_metric_sample_games"]
        observed = _observed(p, minimum_games)
        m = _player_metrics(p, minimum_games)
        physical = _physical(p, cfg)
        wing, reasons = _is_wing(p, cfg)
        eligibility_reasons = list(reasons)
        if m["games_played"] < cfg["minimum_games"]:
            eligibility_reasons.append("INSUFFICIENT_GAMES")
        if m["minutes"] < cfg["minimum_minutes"]:
            eligibility_reasons.append("INSUFFICIENT_MINUTES")
        if (
            m["games_played"] > 0
            and m["minutes"] / m["games_played"]
            < cfg["minimum_minutes_per_game"]
        ):
            eligibility_reasons.append("INSUFFICIENT_MINUTES_PER_GAME")
        group = _position_group(_position(p))

        scored = {metric: cohort.score_metric(metric, group, observed) for metric in METRICS}
        percentiles = {k: (v["percentile"] if v else None) for k, v in scored.items()}

        category_scores, category_coverage, category_reliability = {}, {}, {}
        for category, name in CATEGORIES:
            weights = cfg[name]
            score, coverage = _weighted_score(percentiles, weights)
            category_scores[category] = score
            category_coverage[category] = coverage
            category_reliability[category] = _weighted_score(
                {k: (v["reliability"] if v else None) for k, v in scored.items()}, weights
            )[0]

        core_missing = [k for k in CORE_METRICS if scored[k] is None]
        overall_score = None
        if category_scores["shooting"] is not None and category_scores["defensive_activity"] is not None:
            overall_score = _weighted_score(category_scores, cfg["overall_weights"])[0]
        overall_coverage = sum(
            cfg["overall_weights"][c] * category_coverage[c] for c, _ in CATEGORIES
        ) / total_overall
        overall_reliability = _weighted_score(category_reliability, cfg["overall_weights"])[0]

        # Exact additive decomposition of the overall score.
        contributions = []
        available_category_weight = sum(
            cfg["overall_weights"][c] for c, _ in CATEGORIES if category_scores[c] is not None
        )
        for category, name in CATEGORIES:
            weights = cfg[name]
            available = sum(w for k, w in weights.items() if scored.get(k) and w > 0)
            category_share = (
                cfg["overall_weights"][category] / available_category_weight
                if category_scores[category] is not None and available_category_weight > 0 else 0.0
            )
            for metric, weight in weights.items():
                if weight <= 0:
                    continue
                item = scored[metric]
                points = item["percentile"] * weight / available if item else None
                contributions.append({
                    "metric_id": metric,
                    "category": category,
                    "raw_value": m.get(metric),
                    "estimate": item["estimate"] if item else None,
                    "percentile": item["percentile"] if item else None,
                    "reliability": item["reliability"] if item else None,
                    "exposure": item["exposure"] if item else None,
                    "shrinkage_k": item["shrinkage_k"] if item else None,
                    "comparison_group": item["comparison_group"] if item else None,
                    "lower_is_better": METRICS[metric][3],
                    "metric_weight": weight,
                    "category_weight": cfg["overall_weights"][category],
                    "category_contribution": points,
                    "overall_contribution": (
                        points * category_share
                        if points is not None and overall_score is not None else None
                    ),
                })

        composite = cohort.defense_composite(group, observed)
        defense_percentile = (
            _midrank(composite, cohort.defense_composites)
            if composite is not None and cohort.defense_composites else None
        )

        if core_missing:
            eligibility_reasons.append("CORE_EVIDENCE_MISSING")
        if (standards_active and defense_percentile is not None
                and defense_percentile < cfg["minimum_defensive_percentile"]):
            eligibility_reasons.append("DEFENSIVE_ACTIVITY_BELOW_STANDARD")
        if (overall_reliability is not None
                and overall_reliability < cfg["minimum_overall_sample_reliability"]):
            eligibility_reasons.append("INSUFFICIENT_SAMPLE_RELIABILITY")
        if overall_coverage + 1e-9 < cfg["minimum_overall_coverage"]:
            eligibility_reasons.append("INSUFFICIENT_DATA_COVERAGE")

        attempts = m["three_point_attempts"]
        gate_reasons = []
        if attempts is None:
            gate_reasons.append("THREE_POINT_ATTEMPTS_UNAVAILABLE")
        elif attempts < cfg["minimum_three_point_attempts"]:
            gate_reasons.append("THREE_POINT_VOLUME_BELOW_MINIMUM")
        if m["three_point_attempts_per_40"] is None:
            gate_reasons.append("THREE_POINT_RATE_UNAVAILABLE")
        elif m["three_point_attempts_per_40"] < cfg["minimum_three_point_attempts_per_40"]:
            gate_reasons.append("THREE_POINT_RATE_BELOW_MINIMUM")
        if m["three_point_percentage"] is None:
            gate_reasons.append("THREE_POINT_PERCENTAGE_UNAVAILABLE")
        elif m["three_point_percentage"] < cfg["minimum_three_point_percentage"]:
            gate_reasons.append("THREE_POINT_PERCENTAGE_BELOW_MINIMUM")

        eligible = not eligibility_reasons and not gate_reasons
        watchlist = (
            not eligibility_reasons
            and gate_reasons == ["THREE_POINT_PERCENTAGE_BELOW_MINIMUM"]
            and defense_percentile is not None
            and defense_percentile >= cfg["watchlist_defensive_percentile"]
        )

        def rounded(value, digits=2):
            return None if value is None else round(value, digits)

        three = scored["three_point_percentage"]
        free = scored["free_throw_percentage"]
        results.append({
            "player_id": p.get("player_id"),
            "player_name": p.get("player_name", p.get("name")),
            "team_name": p.get("team_name"),
            "position": physical["position"],
            "position_group": group,
            "physical_context": physical,
            "games_played": m["games_played"],
            "minutes": round(m["minutes"], 2),
            "raw_metrics": m,
            "percentiles": percentiles,
            "estimates": {k: (v["estimate"] if v else None) for k, v in scored.items()},
            "metric_reliability": {k: (v["reliability"] if v else None) for k, v in scored.items()},
            "contributions": contributions,
            "shooting_score": rounded(category_scores["shooting"]),
            "shooting_reliability": round(three["reliability"], 3) if three else 0.0,
            "free_throw_reliability": round(free["reliability"], 3) if free else 0.0,
            "overall_sample_reliability": rounded(overall_reliability, 3),
            "category_reliability": {k: rounded(v, 3) for k, v in category_reliability.items()},
            "minimum_sample_reliability": cfg["minimum_overall_sample_reliability"],
            "minimum_coverage": cfg["minimum_overall_coverage"],
            "shooting_coverage": round(category_coverage["shooting"], 3),
            "defensive_activity_score": rounded(category_scores["defensive_activity"]),
            "defensive_activity_coverage": round(category_coverage["defensive_activity"], 3),
            "defensive_standard_percentile": rounded(defense_percentile),
            "ball_security_score": rounded(category_scores["ball_security"]),
            "ball_security_coverage": round(category_coverage["ball_security"], 3),
            "offensive_production_score": rounded(category_scores["offensive_production"]),
            "offensive_production_coverage": round(category_coverage["offensive_production"], 3),
            "overall_fit_score": rounded(overall_score),
            "_sort_score": overall_score if overall_score is not None else -1.0,
            "overall_coverage": round(overall_coverage, 3),
            "eligible": eligible,
            "archetype_status": (
                "QUALIFIED" if eligible
                else "SHOOTING_UNPROVEN_WATCHLIST" if watchlist
                else "NOT_QUALIFIED"
            ),
            "eligibility_reasons": eligibility_reasons,
            "shooting_gate_reasons": gate_reasons,
            "defense_label": "BOX_SCORE_ACTIVITY_PROXY_ONLY",
            "perimeter_defense_verified": False,
            "missing_evidence": [
                "Perimeter matchup results",
                "Opponent field-goal percentage while guarded",
                "Screen navigation and point-of-attack containment",
                "Switchability across positions",
                "Defensive film grading",
            ],
            "film_questions": [
                "Can he stay in front of quick guards and contain the ball?",
                "Does he navigate screens and recover to shooters?",
                "Can he defend both guard and wing matchups?",
                "Does he contest without fouling or breaking team positioning?",
                "Are steals generated by sound reads rather than gambling?",
                "Can he make corner and above-the-break catch-and-shoot threes?",
                "Does his accuracy hold when guarded or fatigued?",
            ],
            "limitations": [
                "Box-score defensive events are activity proxies, not perimeter-defense impact.",
                "Height and weight are context only and never enter the skill score.",
                "Percentiles are relative to the available wing cohort.",
                "Missing metrics are not treated as zero.",
                "Scores are not adjusted for opponent strength.",
                "Early-season three-point percentage is very weak evidence of true accuracy.",
            ],
        })

    order = {"QUALIFIED": 0, "SHOOTING_UNPROVEN_WATCHLIST": 1, "NOT_QUALIFIED": 2}
    results.sort(key=lambda row: (
        order[row["archetype_status"]],
        -row["_sort_score"],
        -(row["overall_sample_reliability"] or 0.0),
        str(row["player_id"]),
    ))
    rank = watchlist_rank = 0
    for position, row in enumerate(results, 1):
        row.pop("_sort_score")
        row["display_position"] = position
        row["qualified_top_percent"] = None
        row["rank"] = row["watchlist_rank"] = None
        if row["archetype_status"] == "QUALIFIED":
            rank += 1
            row["rank"] = rank
        elif row["archetype_status"] == "SHOOTING_UNPROVEN_WATCHLIST":
            watchlist_rank += 1
            row["watchlist_rank"] = watchlist_rank
        # Compatibility aliases for shared app/report consumers.
        row["fit_score"] = row["overall_fit_score"]
        row["coverage"] = row["overall_coverage"]
        row["average_sample_reliability"] = row["overall_sample_reliability"]
        row["exclusion_reasons"] = (
            list(row["eligibility_reasons"]) + list(row["shooting_gate_reasons"])
        )

    for row in results:
        # Scores are relative, so verdict tiers come from standing among
        # qualified players. A small list has no meaningful tiers.
        if row["rank"] is not None and rank >= cfg["minimum_cohort_for_estimates"]:
            row["qualified_top_percent"] = round(100.0 * row["rank"] / rank, 1)

    warnings = [
        "This evaluates shooting and defensive activity, not verified perimeter-defense impact.",
        "Position, height, and weight are not guessed when absent.",
    ]
    cutoff, data_end = feature_dataset.get("cutoff_date"), feature_dataset.get("data_end_date")
    if cutoff and data_end and str(data_end)[:10] < str(cutoff)[:10]:
        warnings.append(
            f"Game data ends {str(data_end)[:10]}, before the requested cutoff "
            f"{str(cutoff)[:10]}. Later games are not included."
        )
    if not standards_active:
        warnings.append(
            "Comparison cohort is too small: default shrinkage priors are used and "
            "the defensive standard is not applied."
        )

    return {
        "archetype": "3-and-D Wing",
        "profile_name": "3-and-D Wing",
        "evaluator": "three_and_d_wing",
        "players_evaluated": len(results),
        "players_eligible": rank,
        "players_excluded": len(results) - rank,
        "players_watchlist": watchlist_rank,
        "evidence_confidence_method": (
            "Sample reliability of each metric is exposure / (exposure + k), where "
            "exposure is minutes or attempts and k is estimated from the cohort. "
            "It is averaged with the scoring weights. Coverage (data completeness) "
            "is reported separately, and opponent context is not used."
        ),
        "season": feature_dataset.get("season"),
        "cutoff_date": cutoff,
        "data_end_date": data_end,
        "comparison_population": len(cohort.rows),
        "comparison_definition": (
            "Wing-position players meeting minimum games and minutes; defensive "
            "events are compared within guards or forwards."
        ),
        "priors": {
            f"{metric}|{group}": {"mean": mean, "k": k, "source": source}
            for (metric, group), (mean, k, source) in cohort.priors.items()
        },
        "config": cfg,
        "results": results,
        "all_results": results,
        "model_warnings": warnings,
    }

