"""Behavioural tests for the 3-and-D scoring definition."""
import random
import unittest

from analytics.archetype_engine.app_profiles import PRESET_PROFILES, build_archetype_profile
from analytics.archetype_engine.pipeline import evaluate_profile
from analytics.archetype_engine.reporting import generate_player_report
from analytics.archetype_engine.three_and_d_wing import DEFAULT_CONFIG, evaluate_three_and_d_wings

GAMES = 10
BASE = dict(minutes=300, made=22, attempted=64, ftm=25, fta=34, points=120, fga=110,
            steals=11, blocks=3, dreb=30, fouls=24, turnovers=17)
STATS = {
    "minutes": "minutes", "made": "three_pointers_made", "attempted": "three_pointers_attempted",
    "ftm": "free_throws_made", "fta": "free_throws_attempted", "points": "points",
    "fga": "field_goals_attempted", "steals": "steals", "blocks": "blocks",
    "dreb": "defensive_rebounds", "fouls": "personal_fouls", "turnovers": "turnovers",
}


def player(pid, position="G", games=GAMES, missing=(), team="Team A", **values):
    """A season whose totals are spread evenly over game rows."""
    totals = {**BASE, **values}
    rows = []
    for index in range(games):
        row = {"data_quality": "COMPLETE_BOX_SCORE_WITH_MINUTES"}
        for short, stat in STATS.items():
            row[stat] = None if short in missing else totals[short] / games
        rows.append(row)
    return {"player_id": pid, "player_name": pid, "position": position,
            "team_name": team, "raw_features": {"game_features": rows}}


def make_cohort(size=300):
    rng = random.Random(7)
    players = []
    for i in range(size):
        minutes = rng.randint(160, 380)
        attempted = rng.randint(10, 100)
        players.append(player(
            f"c{i:03d}", position="G" if i % 3 else "F", minutes=minutes,
            attempted=attempted, made=round(attempted * rng.uniform(.22, .46)),
            fta=rng.randint(8, 50), ftm=rng.randint(4, 8) + 2,
            points=round(minutes * rng.uniform(.2, .6)), fga=round(minutes * rng.uniform(.2, .45)),
            steals=round(minutes * rng.uniform(.01, .07)), blocks=round(minutes * rng.uniform(0, .04) * (1 if i % 3 else 2.5)),
            dreb=round(minutes * rng.uniform(.05, .2) * (1 if i % 3 else 1.5)), fouls=round(minutes * rng.uniform(.04, .13)),
            turnovers=round(minutes * rng.uniform(.02, .1)),
        ))
    return {"season": "2026-27", "players": players}


COHORT = make_cohort()


def score(*players, config=None):
    """Evaluate players against a fixed comparison cohort."""
    result = evaluate_three_and_d_wings(
        {"season": "2026-27", "players": list(players)},
        config=config, comparison_dataset=COHORT,
    )
    return {row["player_id"]: row for row in result["results"]}


def one(config=None, **values):
    return score(player("x", **values), config=config)["x"]


SHOOTER = dict(made=36, attempted=85)
ACTIVE = dict(steals=18, blocks=8, dreb=48)
PASSIVE = dict(steals=3, blocks=0, dreb=15)




def close(actual, expected, tolerance=1e-6):
    """True when numbers, or dicts of numbers, agree within the tolerance."""
    if isinstance(expected, dict):
        return set(actual) == set(expected) and all(
            close(actual[k], expected[k], tolerance) for k in expected
        )
    return abs(actual - expected) <= tolerance

# 1-3: archetype profiles
def test_two_way_player_beats_one_dimensional_players():
    both = one(**SHOOTER, **ACTIVE)
    shooter = one(**SHOOTER, **PASSIVE)
    defender = one(made=12, attempted=60, **ACTIVE)
    assert both["eligible"]
    assert both["fit_score"] > shooter["fit_score"]
    assert both["fit_score"] > defender["fit_score"]


def test_elite_shooting_cannot_replace_missing_defense():
    row = one(made=45, attempted=90, **PASSIVE)
    assert not row["eligible"] and row["rank"] is None
    assert "DEFENSIVE_ACTIVITY_BELOW_STANDARD" in row["eligibility_reasons"]
    assert row["fit_score"] is not None  # still scored, just not classified


def test_elite_defender_with_weak_shooting_goes_to_watchlist_only():
    row = one(made=15, attempted=65, **{**ACTIVE, "steals": 30, "blocks": 14})
    assert row["archetype_status"] == "SHOOTING_UNPROVEN_WATCHLIST"
    assert not row["eligible"] and row["rank"] is None and row["watchlist_rank"] == 1
    non_shooter = one(made=1, attempted=4, steals=30, blocks=14)
    assert non_shooter["archetype_status"] == "NOT_QUALIFIED"


# 4-5, 9, 11: exposure and reliability
def test_low_minute_outlier_is_shrunk_and_excluded():
    tiny = one(minutes=20, steals=4, blocks=2, dreb=8, made=5, attempted=6, points=20, fga=9)
    assert "INSUFFICIENT_MINUTES" in tiny["eligibility_reasons"]
    # 8 steals per 40 observed; the estimate sits far closer to the cohort.
    assert tiny["estimates"]["steals_per_40"] < 3.0
    assert tiny["metric_reliability"]["steals_per_40"] < 0.2


def test_same_rates_earn_less_extreme_scores_with_less_exposure():
    small = one(minutes=150, steals=15)
    large = one(minutes=375, steals=37.5)
    assert small["raw_metrics"]["steals_per_40"] == large["raw_metrics"]["steals_per_40"]
    assert small["percentiles"]["steals_per_40"] <= large["percentiles"]["steals_per_40"]
    assert small["estimates"]["steals_per_40"] < large["estimates"]["steals_per_40"]


def test_small_three_point_sample_is_not_taken_at_face_value():
    small = one(made=5, attempted=5)
    large = one(made=40, attempted=80)
    assert small["estimates"]["three_point_percentage"] < large["estimates"]["three_point_percentage"]
    assert "THREE_POINT_VOLUME_BELOW_MINIMUM" in small["shooting_gate_reasons"]


def test_reliability_rises_with_exposure():
    for metric in ["three_point_percentage", "steals_per_40", "blocks_per_40"]:
        values = [
            one(minutes=m, attempted=m // 4, made=m // 12)["metric_reliability"][metric]
            for m in (80, 160, 320, 640)
        ]
        assert values == sorted(values) and 0 < values[0] < values[-1] < 1


# 6-8: missing and incomplete data
def test_missing_shooting_is_not_zero():
    row = one(missing=("made", "attempted"))
    assert row["percentiles"]["three_point_percentage"] is None
    assert row["raw_metrics"]["three_point_percentage"] is None
    assert "CORE_EVIDENCE_MISSING" in row["eligibility_reasons"]


def test_missing_defense_is_not_zero():
    row = one(missing=("steals", "dreb"))
    assert row["percentiles"]["steals_per_40"] is None
    assert "CORE_EVIDENCE_MISSING" in row["eligibility_reasons"]
    assert row["overall_coverage"] < 1


def test_game_missing_one_stat_does_not_dilute_that_rate():
    partial = player("x")
    partial["raw_features"]["game_features"][0]["steals"] = None
    row = score(partial)["x"]
    assert row["raw_metrics"]["steals_per_40"] == 11 * 40 / 300


def test_zero_minute_and_minuteless_rows_do_not_inflate_rates():
    noisy = player("x")
    template = noisy["raw_features"]["game_features"][0]
    noisy["raw_features"]["game_features"] += [
        {**template, "minutes": 0, "steals": 9}, {**template, "minutes": None, "steals": 9},
    ]
    assert score(noisy)["x"]["raw_metrics"]["steals_per_40"] == 11 * 40 / 300


# 10: position
def test_position_eligibility_and_position_relative_defense():
    for position in ("G", "F", "SG", "SF", "PF"):
        assert "POSITION_OUTSIDE_WING_COHORT" not in one(position=position)["eligibility_reasons"], position

    for position in ("C", "PG"):
        assert "POSITION_OUTSIDE_WING_COHORT" in one(position=position)["eligibility_reasons"], position

    guard, forward = one(position="G"), one(position="F")
    # The same rebounding and blocks are worth more from a guard.
    assert guard["percentiles"]["defensive_rebounds_per_40"] > forward["percentiles"]["defensive_rebounds_per_40"]
    assert guard["percentiles"]["blocks_per_40"] > forward["percentiles"]["blocks_per_40"]


# 12, 16: ranking
def test_ranking_is_deterministic_and_ranks_differ_from_display_positions():
    players = [player("b"), player("a"), player("low", minutes=50), player("s", **SHOOTER, **ACTIVE)]
    first = evaluate_three_and_d_wings({"players": players}, comparison_dataset={"players": COHORT["players"]})
    second = evaluate_three_and_d_wings({"players": players[::-1]}, comparison_dataset={"players": COHORT["players"]})
    order = [row["player_id"] for row in first["results"]]
    assert order == [row["player_id"] for row in second["results"]]
    assert order.index("a") < order.index("b")  # ties break on player_id
    rows = {row["player_id"]: row for row in first["results"]}
    assert rows["low"]["rank"] is None and rows["low"]["display_position"] == 4
    assert sorted(r["rank"] for r in rows.values() if r["rank"]) == [1, 2, 3]


def test_duplicate_player_ids_are_rejected():
    try:
        evaluate_three_and_d_wings({"players": [player("a"), player("a")]})
    except ValueError:
        return
    raise AssertionError("duplicate player_id was accepted")


# 13 and invariants
def test_score_never_falls_when_a_positive_stat_improves():
    cases = (
        ("made", range(10, 61, 5)), ("steals", range(2, 40, 3)), ("blocks", range(0, 30, 3)),
        ("dreb", range(10, 80, 7)), ("attempted", [30, 45, 64]),
    )
    for field, values in cases:
        rows = []
        for v in values:
            if field == "attempted":  # volume at a constant percentage
                values_now = {"attempted": v, "made": v * 0.375}
            elif field == "made":  # made threes also add points
                values_now = {"made": v, "points": BASE["points"] + 3 * (v - BASE["made"])}
            else:
                values_now = {field: v}
            rows.append(one(**values_now))
        scores = [row["fit_score"] for row in rows]
        assert all(y >= x - 1e-9 for x, y in zip(scores, scores[1:])), (field, scores)
        assert scores[-1] > scores[0], (field, scores)


def test_more_fouls_or_turnovers_never_help():
    for field in ("fouls", "turnovers"):
        scores = [one(**{field: v})["fit_score"] for v in range(5, 60, 6)]
        assert scores == sorted(scores, reverse=True), (field, scores)


def test_team_does_not_change_score():
    assert one(team="A")["fit_score"] == one(team="B")["fit_score"]


# 14-15: transparent arithmetic
def test_weights_are_normalised():
    for key, weights in DEFAULT_CONFIG.items():
        if key.endswith("_weights"):
            assert close(sum(weights.values()), 1.0), key


def test_no_hidden_multipliers_contributions_add_to_score():
    for values in ({}, SHOOTER, PASSIVE, ACTIVE, {"minutes": 40}):
        row = one(**values)
        assert close(sum(c["overall_contribution"] for c in row["contributions"]), row["fit_score"], 0.01)
        categories = {
            "shooting": row["shooting_score"], "defensive_activity": row["defensive_activity_score"],
            "offensive_production": row["offensive_production_score"], "ball_security": row["ball_security_score"],
        }
        expected = sum(DEFAULT_CONFIG["overall_weights"][k] * v for k, v in categories.items())
        assert close(row["fit_score"], expected, 0.02)


# integration: app path, direct path and report agree
def test_app_preset_matches_direct_evaluator_and_report():
    profile = build_archetype_profile("3-and-D Wing", metric_weights=PRESET_PROFILES["3-and-D Wing"]["weights"])
    app = evaluate_profile(COHORT, profile, minimum_coverage=0.5, minimum_reliability=0.35)
    direct = evaluate_three_and_d_wings(COHORT)
    assert close(app["config"]["defensive_activity_weights"], direct["config"]["defensive_activity_weights"])
    assert [(r["player_id"], r["fit_score"], r["rank"]) for r in app["results"]] == \
           [(r["player_id"], r["fit_score"], r["rank"]) for r in direct["results"]]
    top = app["results"][0]
    report = generate_player_report(top["player_id"], app)
    assert report["rank"] == 1 and report["fit_score"] == top["fit_score"]
    assert report["contributions"] == top["contributions"]
    assert report["category_scores"]["shooting"] == top["shooting_score"]
    assert report["verdict"] == "STRONG ARCHETYPE FIT"


def test_slider_changes_reach_the_evaluator():
    weights = {**PRESET_PROFILES["3-and-D Wing"]["weights"], "steals_per_40": 60, "defensive_rebounds_per_40": 0}
    profile = build_archetype_profile("3-and-D Wing", metric_weights=weights)
    result = evaluate_profile(COHORT, profile)
    assert result["config"]["defensive_activity_weights"]["defensive_rebounds_per_40"] == 0
    assert close(result["config"]["overall_weights"]["defensive_activity"], 60 / 120)


def test_stale_data_is_warned():
    result = evaluate_three_and_d_wings({**COHORT, "cutoff_date": "2026-12-21", "data_end_date": "2026-12-15"})
    assert any(w.startswith("Game data ends 2026-12-15") for w in result["model_warnings"])


def load_tests(loader, tests, pattern):
    """Let ``python -m unittest`` run these plain test functions."""
    return unittest.TestSuite(
        unittest.FunctionTestCase(function)
        for name, function in sorted(globals().items())
        if name.startswith("test_") and callable(function)
    )


if __name__ == "__main__":
    unittest.main()
