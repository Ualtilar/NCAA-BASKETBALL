import unittest

from analytics.archetype_engine.three_and_d_wing import evaluate_three_and_d_wings


def player(pid, name, **overrides):
    raw = {
        "games_with_minutes": 12,
        "games_with_performance_data": 12,
        "totals": {
            "minutes": 360,
            "three_pointers_made": 24,
            "three_pointers_attempted": 60,
            "free_throws_made": 18,
            "free_throws_attempted": 20,
            "steals": 15,
            "blocks": 5,
            "defensive_rebounds": 48,
            "personal_fouls": 24,
        },
        "metrics": {
            "three_point_percentage": 0.40,
            "free_throw_percentage": 0.90,
            "effective_field_goal_percentage": 0.58,
        },
        "metric_sample_counts": {
            "three_pointers_attempted": 12,
            "free_throws_attempted": 12,
            "field_goals_attempted": 12,
        },
    }
    record = {
        "player_id": pid,
        "player_name": name,
        "position": "SF",
        "height": "6-7",
        "weight": 215,
        "raw_features": raw,
    }
    record.update(overrides)
    return record


class ThreeAndDWingTests(unittest.TestCase):
    def test_uses_actual_totals_and_does_not_reconstruct_from_averages(self):
        p = player("1", "A")
        p["raw_features"]["totals"].pop("three_pointers_attempted")
        p["raw_features"]["averages"] = {"three_pointers_attempted": 5}
        result = evaluate_three_and_d_wings({"season": "2026-27", "players": [p]})["results"][0]
        self.assertIsNone(result["raw_metrics"]["three_point_attempts"])
        self.assertIn("THREE_POINT_ATTEMPTS_UNAVAILABLE", result["shooting_gate_reasons"])

    def test_free_throw_reliability_uses_free_throw_attempts(self):
        p = player("1", "A")
        result = evaluate_three_and_d_wings({"players": [p]})["results"][0]
        # 20 attempts against the small-cohort prior strength of 25 attempts.
        self.assertAlmostEqual(result["free_throw_reliability"], 20 / 45, places=3)

    def test_height_and_weight_do_not_change_skill_score(self):
        a = player("1", "A")
        b = player("2", "B", height="6-11", weight=250)
        data = {"players": [a, b]}
        result = evaluate_three_and_d_wings(data)
        rows = {r["player_id"]: r for r in result["results"]}
        self.assertEqual(rows["1"]["shooting_score"], rows["2"]["shooting_score"])
        self.assertEqual(rows["1"]["defensive_activity_score"], rows["2"]["defensive_activity_score"])
        self.assertFalse(rows["2"]["physical_context"]["used_in_skill_score"])

    def test_position_missing_is_not_assumed_to_be_wing(self):
        p = player("1", "A", position=None)
        result = evaluate_three_and_d_wings({"players": [p]})["results"][0]
        self.assertFalse(result["eligible"])
        self.assertIn("POSITION_UNAVAILABLE", result["eligibility_reasons"])

    def test_perimeter_defense_is_never_marked_verified(self):
        result = evaluate_three_and_d_wings({"players": [player("1", "A")]})["results"][0]
        self.assertFalse(result["perimeter_defense_verified"])
        self.assertEqual(result["defense_label"], "BOX_SCORE_ACTIVITY_PROXY_ONLY")

    def test_missing_stats_are_not_zero(self):
        p = player("1", "A")
        p["raw_features"]["totals"].pop("steals")
        result = evaluate_three_and_d_wings({"players": [p]})["results"][0]
        self.assertIsNone(result["raw_metrics"]["steals_per_40"])
        self.assertIsNone(result["percentiles"]["steals_per_40"])

    def test_comparison_dataset_must_match_season(self):
        with self.assertRaises(ValueError):
            evaluate_three_and_d_wings(
                {"season": "2025-26", "players": []},
                comparison_dataset={"season": "2026-27", "players": []},
            )

    def test_default_overall_weights_match_preset_allocation(self):
        from analytics.archetype_engine.three_and_d_wing import DEFAULT_CONFIG
        self.assertEqual(DEFAULT_CONFIG["overall_weights"], {
            "shooting": 0.40,
            "defensive_activity": 0.40,
            "offensive_production": 0.10,
            "ball_security": 0.10,
        })

    def test_ineligible_players_do_not_receive_ranks(self):
        eligible = player("1", "A")
        ineligible = player("2", "B", position="C")
        result = evaluate_three_and_d_wings({"players": [eligible, ineligible]})
        rows = {row["player_id"]: row for row in result["results"]}
        self.assertTrue(rows["1"]["eligible"])
        self.assertEqual(rows["1"]["rank"], 1)
        self.assertFalse(rows["2"]["eligible"])
        self.assertIsNone(rows["2"]["rank"])

    def test_minimum_metric_sample_games_is_enforced(self):
        p = player("1", "A")
        p["raw_features"]["metric_sample_counts"]["steals"] = 0
        result = evaluate_three_and_d_wings(
            {"players": [p]}, config={"minimum_metric_sample_games": 2}
        )["results"][0]
        self.assertIsNone(result["raw_metrics"]["steals_per_40"])
        self.assertIsNone(result["percentiles"]["steals_per_40"])

    def test_overall_sample_reliability_is_not_shooting_reliability_alias(self):
        p = player("1", "A")
        result = evaluate_three_and_d_wings({"players": [p]})["results"][0]
        self.assertEqual(
            result["average_sample_reliability"],
            result["overall_sample_reliability"],
        )
        self.assertAlmostEqual(result["shooting_reliability"], 60 / 510, places=3)
        self.assertNotEqual(
            result["shooting_reliability"], result["overall_sample_reliability"]
        )


if __name__ == "__main__":
    unittest.main()



def test_zero_minute_rows_do_not_satisfy_minimum_games():
    from analytics.archetype_engine.three_and_d_wing import _games

    p = player("1", "A")
    p["raw_features"]["game_features"] = [
        {"minutes": 30, "data_quality": "COMPLETE_BOX_SCORE_WITH_MINUTES"}
        for _ in range(9)
    ] + [{"minutes": 0, "data_quality": "COMPLETE_BOX_SCORE_WITH_MINUTES"}]
    # The cached aggregate says ten appearances, but only nine contain playing time.
    p["raw_features"]["games_with_minutes"] = 10
    assert _games(p) == 9


def test_pipeline_keeps_specialized_evaluator_when_app_passes_slider_weights():
    from analytics.archetype_engine.app_profiles import (
        PRESET_PROFILES,
        build_archetype_profile,
    )
    from analytics.archetype_engine.pipeline import evaluate_profile

    profile = build_archetype_profile(
        "3-and-D Wing",
        metric_weights=PRESET_PROFILES["3-and-D Wing"]["weights"],
    )
    result = evaluate_profile({"season": "2026-27", "players": [player("1", "A")]}, profile)

    assert result["evaluator"] == "three_and_d_wing"
    assert result["players_evaluated"] == 1
    assert result["all_results"][0]["defense_label"] == "BOX_SCORE_ACTIVITY_PROXY_ONLY"


def test_minimum_overall_sample_reliability_is_enforced():
    result = evaluate_three_and_d_wings(
        {"players": [player("1", "A")]},
        config={"minimum_overall_sample_reliability": 0.90},
    )
    row = result["results"][0]
    assert not row["eligible"]
    assert "INSUFFICIENT_SAMPLE_RELIABILITY" in row["eligibility_reasons"]


def test_minimum_overall_coverage_is_enforced():
    p = player("1", "A")
    p["raw_features"]["totals"].pop("steals")
    p["raw_features"]["metric_sample_counts"].pop("steals", None)
    result = evaluate_three_and_d_wings(
        {"players": [p]},
        config={"minimum_overall_coverage": 1.0},
    )
    row = result["results"][0]
    assert not row["eligible"]
    assert "INSUFFICIENT_DATA_COVERAGE" in row["eligibility_reasons"]


def test_zero_minute_rows_do_not_inflate_specialized_metric_sample_counts():
    from analytics.archetype_engine.three_and_d_wing import _sample_count

    p = player("1", "A")
    p["raw_features"]["metric_sample_counts"]["steals"] = 10
    p["raw_features"]["game_features"] = [
        {"minutes": 25, "data_quality": "COMPLETE_BOX_SCORE_WITH_MINUTES", "steals": 1}
        for _ in range(9)
    ] + [{"minutes": 0, "data_quality": "COMPLETE_BOX_SCORE_WITH_MINUTES", "steals": 5}]
    assert _sample_count(p, "steals") == 9


def test_specialized_totals_prefer_positive_minute_totals():
    from analytics.archetype_engine.three_and_d_wing import _totals

    p = player("1", "A")
    p["raw_features"]["totals_with_minutes"] = {
        "steals": 9,
        "minutes": 300,
    }
    p["raw_features"]["totals"]["steals"] = 14
    assert _totals(p)["steals"] == 9


def test_specialized_rate_metrics_use_positive_minute_totals():
    from analytics.archetype_engine.three_and_d_wing import _player_metrics

    p = player("1", "A")
    p["raw_features"]["totals_with_minutes"] = {
        "minutes": 20,
        "points": 10,
        "field_goals_made": 4,
        "field_goals_attempted": 8,
        "three_pointers_made": 2,
        "three_pointers_attempted": 5,
        "free_throws_made": 0,
        "free_throws_attempted": 0,
        "steals": 2,
        "blocks": 1,
        "defensive_rebounds": 4,
        "personal_fouls": 2,
        "turnovers": 1,
        "assists": 2,
    }
    # Deliberately stale aggregate metrics should not override minute-based totals.
    p["raw_features"]["metrics"]["points_per_40"] = 999
    p["raw_features"]["metrics"]["effective_field_goal_percentage"] = 0.99
    metrics = _player_metrics(p)
    assert metrics["points_per_40"] == 20
    assert metrics["effective_field_goal_percentage"] == 0.625


class EmpiricalBayesPriorTests(unittest.TestCase):
    def test_rate_prior_sampling_noise_uses_each_players_observed_rate(self):
        from analytics.archetype_engine.three_and_d_wing import _estimate_prior

        pairs = [(2.0, 50.0), (10.0, 100.0), (4.0, 200.0), (20.0, 400.0)]
        mean = sum(s for s, _ in pairs) / sum(n for _, n in pairs)
        total = sum(n for _, n in pairs)
        observed_var = sum(
            n * (s / n - mean) ** 2 for s, n in pairs
        ) / total
        noise_var = sum(s / n for s, n in pairs) / total
        talent_var = observed_var - noise_var
        expected_k = min(1000.0, max(10.0, mean / talent_var))

        actual_mean, actual_k, source = _estimate_prior(
            "steals_per_40", pairs, minimum_cohort=4
        )

        self.assertAlmostEqual(actual_mean, mean)
        self.assertAlmostEqual(actual_k, expected_k)
        self.assertEqual(source, "COHORT")
