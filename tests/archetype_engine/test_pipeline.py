import unittest

from analytics.archetype_engine.pipeline import evaluate_profile
from analytics.archetype_engine.profile_builder import (
    create_profile,
    add_category,
    add_metric,
    build_profile,
)


def make_profile(direction="higher"):
    profile = create_profile("Pipeline Test")
    add_category(profile, "scoring", "Scoring", 100)
    add_metric(
        profile, "scoring", "points_per_40", 100,
        direction=direction,
    )
    return build_profile(profile)


def make_game(value, dnp=False):
    return {
        "points_per_40": value,
        "minutes": None if dnp else 30,
        "data_quality": "EXPLICIT_DNP" if dnp
        else "COMPLETE_BOX_SCORE_WITH_MINUTES",
    }


def make_player(player_id, value, games, position=None):
    player = {
        "player_id": player_id,
        "raw_features": {
            "metrics": {"points_per_40": value},
            "game_features": games,
        },
    }

    if position is not None:
        player["position"] = position

    return player


def make_dataset(players, cutoff="2026-12-18"):
    return {
        "season": "2026-27",
        "cutoff_date": cutoff,
        "players": players,
    }


class TestPipeline(unittest.TestCase):



    def test_position_group_filters_evaluation_and_comparison_populations(self):
        profile = make_profile()
        profile["position_group"] = {
            "label": "Perimeter / Forward",
            "positions": ["G", "F", "SG", "SF", "PF", "G-F"],
        }

        players = [
            make_player(
                "forward", 30.0,
                [make_game(30.0) for _ in range(10)],
                position="F",
            ),
            make_player(
                "guard", 25.0,
                [make_game(25.0) for _ in range(10)],
                position="G",
            ),
            make_player(
                "center", 100.0,
                [make_game(100.0) for _ in range(10)],
                position="C",
            ),
            make_player(
                "unknown", 200.0,
                [make_game(200.0) for _ in range(10)],
            ),
        ]

        result = evaluate_profile(
            make_dataset(players),
            profile,
            min_sample=5,
        )

        self.assertEqual(result["players_evaluated"], 2)
        self.assertEqual(result["players_eligible"], 2)

        result_ids = {
            player["player_id"] for player in result["all_results"]
        }
        self.assertEqual(result_ids, {"forward", "guard"})

        metadata = result["position_group"]
        self.assertEqual(metadata["evaluation_players_total"], 4)
        self.assertEqual(metadata["evaluation_players_included"], 2)
        self.assertEqual(metadata["evaluation_players_excluded"], 2)
        self.assertEqual(metadata["comparison_players_total"], 4)
        self.assertEqual(metadata["comparison_players_included"], 2)
        self.assertEqual(metadata["comparison_players_excluded"], 2)

        for player in result["all_results"]:
            evidence = player["metric_evidence"]["points_per_40"]
            self.assertEqual(evidence["comparison_population"], 2)

    def test_profiles_without_position_group_keep_all_players(self):
        players = [
            make_player(
                "forward", 30.0,
                [make_game(30.0) for _ in range(10)],
                position="F",
            ),
            make_player(
                "center", 20.0,
                [make_game(20.0) for _ in range(10)],
                position="C",
            ),
        ]

        result = evaluate_profile(
            make_dataset(players),
            make_profile(),
            min_sample=5,
        )

        self.assertEqual(result["players_evaluated"], 2)
        self.assertIsNone(result["position_group"])

    def test_dnp_does_not_inflate_sample_reliability(self):
        player = make_player("p1", 20.0, [
            make_game(20.0),
            make_game(25.0),
            make_game(0.0, dnp=True),
        ])

        result = evaluate_profile(
            make_dataset([player]), make_profile(), min_sample=1
        )

        evidence = result["all_results"][0]["metric_evidence"]["points_per_40"]
        self.assertEqual(evidence["sample_size"], 2)
        self.assertAlmostEqual(evidence["sample_reliability"], 2 / 12)

    def test_pipeline_normalizes_and_ranks_players(self):
        players = [
            make_player("higher", 30.0, [make_game(30.0) for _ in range(10)]),
            make_player("lower", 15.0, [make_game(15.0) for _ in range(10)]),
        ]

        result = evaluate_profile(
            make_dataset(players), make_profile(), min_sample=5
        )

        self.assertEqual(result["players_evaluated"], 2)
        self.assertEqual(result["players_eligible"], 2)
        self.assertEqual(result["ranked_players"][0]["player_id"], "higher")
        self.assertEqual(result["ranked_players"][0]["rank"], 1)

    def test_lower_direction_reverses_scoring_percentile(self):
        players = [
            make_player("low", 2.0, [make_game(2.0) for _ in range(10)]),
            make_player("high", 8.0, [make_game(8.0) for _ in range(10)]),
        ]

        result = evaluate_profile(
            make_dataset(players),
            make_profile(direction="lower"),
            min_sample=5,
        )

        low = next(x for x in result["all_results"] if x["player_id"] == "low")
        high = next(x for x in result["all_results"] if x["player_id"] == "high")

        self.assertGreater(
            low["metric_evidence"]["points_per_40"]["scoring_percentile"],
            high["metric_evidence"]["points_per_40"]["scoring_percentile"],
        )
        self.assertGreater(low["fit_score"], high["fit_score"])

    def test_insufficient_sample_is_not_scored(self):
        player = make_player("small", 20.0, [make_game(20.0) for _ in range(2)])
        qualified = make_player(
            "qualified", 30.0, [make_game(30.0) for _ in range(5)]
        )

        result = evaluate_profile(
            make_dataset([player]),
            make_profile(),
            comparison_dataset=make_dataset([qualified]),
            min_sample=5,
        )

        evidence = result["all_results"][0]["metric_evidence"]["points_per_40"]
        self.assertEqual(evidence["status"], "INSUFFICIENT_SAMPLE")
        self.assertFalse(evidence["eligible"])
        self.assertEqual(result["players_eligible"], 0)

    def test_comparison_population_excludes_insufficient_samples(self):
        target = make_player(
            "target", 20.0, [make_game(20.0) for _ in range(5)]
        )
        qualified = make_player(
            "qualified", 30.0, [make_game(30.0) for _ in range(5)]
        )
        insufficient = make_player(
            "insufficient", 1000.0, [make_game(1000.0)]
        )

        result = evaluate_profile(
            make_dataset([target]),
            make_profile(),
            comparison_dataset=make_dataset(
                [target, qualified, insufficient]
            ),
            min_sample=5,
        )

        evidence = result["all_results"][0]["metric_evidence"]["points_per_40"]
        self.assertEqual(evidence["comparison_population"], 2)

    def test_missing_enrichment_metric_is_identified(self):
        profile = create_profile("Enrichment Test")
        add_category(profile, "role", "Role", 100)
        add_metric(profile, "role", "usage_percentage", 100)
        profile = build_profile(profile)

        player = {
            "player_id": "p1",
            "raw_features": {
                "metrics": {},
                "game_features": [make_game(20.0) for _ in range(5)],
            },
        }

        result = evaluate_profile(
            make_dataset([player]), profile, min_sample=5
        )

        evidence = result["all_results"][0]["metric_evidence"]["usage_percentage"]
        self.assertEqual(evidence["status"], "ENRICHMENT_REQUIRED")
        self.assertIsNone(evidence["scoring_percentile"])

    def test_enrichment_metric_can_be_scored_when_data_exists(self):
        profile = create_profile("Enrichment Test")
        add_category(profile, "role", "Role", 100)
        add_metric(profile, "role", "usage_percentage", 100)
        profile = build_profile(profile)

        def enriched_player(player_id, value):
            games = [
                {
                    "usage_percentage": value,
                    "minutes": 30,
                    "data_quality": "COMPLETE_BOX_SCORE_WITH_MINUTES",
                }
                for _ in range(5)
            ]
            return {
                "player_id": player_id,
                "raw_features": {
                    "metrics": {"usage_percentage": value},
                    "game_features": games,
                },
            }

        players = [
            enriched_player("p1", 20.0),
            enriched_player("p2", 30.0),
        ]

        result = evaluate_profile(
            make_dataset(players), profile, min_sample=5
        )

        self.assertEqual(result["players_eligible"], 2)
        for item in result["all_results"]:
            evidence = item["metric_evidence"]["usage_percentage"]
            self.assertEqual(evidence["status"], "AVAILABLE")

    def test_missing_direct_metric_is_not_scored(self):
        player = {
            "player_id": "p1",
            "raw_features": {
                "metrics": {},
                "game_features": [make_game(20.0) for _ in range(5)],
            },
        }

        result = evaluate_profile(
            make_dataset([player]), make_profile(), min_sample=5
        )

        evidence = result["all_results"][0]["metric_evidence"]["points_per_40"]
        self.assertEqual(evidence["status"], "MISSING_PLAYER_METRIC")
        self.assertIsNone(evidence["scoring_percentile"])

    def test_opponent_difficulty_is_separate_from_confidence_and_fit(self):
        tough = make_player(
            "tough", 25.0,
            [{**make_game(25.0), "opponent_difficulty": {"points_per_40": 0.95}}
             for _ in range(10)],
        )
        weak = make_player(
            "weak", 25.0,
            [{**make_game(25.0), "opponent_difficulty": {"points_per_40": 0.45}}
             for _ in range(10)],
        )

        result = evaluate_profile(
            make_dataset([tough, weak]), make_profile(), min_sample=5
        )
        tough_result = next(x for x in result["all_results"] if x["player_id"] == "tough")
        weak_result = next(x for x in result["all_results"] if x["player_id"] == "weak")
        tough_evidence = tough_result["metric_evidence"]["points_per_40"]
        weak_evidence = weak_result["metric_evidence"]["points_per_40"]

        self.assertEqual(tough_evidence["sample_reliability"], weak_evidence["sample_reliability"])
        self.assertEqual(tough_evidence["opponent_difficulty"], 0.95)
        self.assertEqual(weak_evidence["opponent_difficulty"], 0.45)
        self.assertIsNone(tough_evidence["evidence_confidence_index"])
        self.assertIsNone(weak_evidence["evidence_confidence_index"])
        self.assertEqual(tough_result["fit_score"], weak_result["fit_score"])
        self.assertEqual(tough_evidence["raw_value"], 25.0)
        self.assertEqual(weak_evidence["raw_value"], 25.0)

    def test_opponent_context_never_changes_evidence_confidence_index(self):
        games = [
            {**make_game(25.0), "opponent_difficulty": {"points_per_40": 0.9}},
            *[make_game(25.0) for _ in range(9)],
        ]
        player = make_player("partial", 25.0, games)

        result = evaluate_profile(
            make_dataset([player]), make_profile(), min_sample=5
        )
        evidence = result["all_results"][0]["metric_evidence"]["points_per_40"]

        self.assertEqual(evidence["sample_size"], 10)
        self.assertEqual(evidence["opponent_difficulty_sample"], 1)
        self.assertAlmostEqual(evidence["opponent_difficulty_coverage"], 0.1)
        self.assertAlmostEqual(evidence["coverage_adjusted_opponent_difficulty"], 0.54)
        self.assertIsNone(evidence["evidence_confidence_index"])

    def test_opponent_coverage_is_separate_from_statistical_data_coverage(self):
        with_context = make_player(
            "with_context", 25.0,
            [{**make_game(25.0), "opponent_difficulty": {"points_per_40": 0.9}}
             for _ in range(10)],
        )
        with_context["contextual_evidence"] = {
            "games": 10,
            "games_with_opponent_context": 10,
            "games_with_opponent_ratings": 8,
            "opponent_context_coverage": 1.0,
            "opponent_rating_coverage": 0.8,
        }
        without_context = make_player(
            "without_context", 25.0,
            [make_game(25.0) for _ in range(10)],
        )

        result = evaluate_profile(
            make_dataset([with_context, without_context]),
            make_profile(),
            min_sample=5,
        )
        present = next(x for x in result["all_results"] if x["player_id"] == "with_context")
        absent = next(x for x in result["all_results"] if x["player_id"] == "without_context")
        self.assertEqual(present["data_coverage"], absent["data_coverage"])
        self.assertEqual(present["opponent_context_coverage"], 1.0)
        self.assertEqual(present["opponent_rating_coverage"], 0.8)
        self.assertIsNone(absent["opponent_context_coverage"])
        self.assertIsNone(absent["opponent_rating_coverage"])

    def test_neutral_opponent_preserves_sample_reliability(self):
        player = make_player(
            "neutral", 25.0,
            [{**make_game(25.0), "opponent_difficulty": {"points_per_40": 0.5}}
             for _ in range(10)],
        )
        result = evaluate_profile(
            make_dataset([player]), make_profile(), min_sample=5
        )
        evidence = result["all_results"][0]["metric_evidence"]["points_per_40"]
        self.assertIsNone(evidence["evidence_confidence_index"])
        self.assertEqual(evidence["opponent_difficulty"], 0.5)
        self.assertGreater(evidence["sample_reliability"], 0)

    def test_missing_opponent_context_does_not_invent_confidence_index(self):
        player = make_player(
            "no_context", 25.0, [make_game(25.0) for _ in range(10)]
        )
        result = evaluate_profile(
            make_dataset([player]), make_profile(), min_sample=5
        )
        evidence = result["all_results"][0]["metric_evidence"]["points_per_40"]
        self.assertIsNone(evidence["opponent_difficulty"])
        self.assertIsNone(evidence["evidence_confidence_index"])
        self.assertGreater(evidence["sample_reliability"], 0)

    def test_cutoff_mismatch_is_rejected(self):
        player = make_player("p1", 20.0, [make_game(20.0) for _ in range(10)])

        with self.assertRaisesRegex(ValueError, "same cutoff"):
            evaluate_profile(
                make_dataset([player], "2026-12-10"),
                make_profile(),
                comparison_dataset=make_dataset([player], "2026-12-11"),
            )


    def test_hard_filters_also_restrict_comparison_population(self):
        profile = make_profile()
        profile["hard_filters"] = [{
            "metric_id": "minutes_per_game",
            "operator": "gte",
            "value": 20,
            "required": True,
        }]

        eligible = make_player(
            "eligible", 30.0, [make_game(30.0) for _ in range(10)]
        )
        eligible["raw_features"]["metrics"]["minutes_per_game"] = 30.0

        eligible_comparison = make_player(
            "eligible_comparison", 20.0,
            [make_game(20.0) for _ in range(10)]
        )
        eligible_comparison["raw_features"]["metrics"]["minutes_per_game"] = 25.0

        excluded_comparison = make_player(
            "low_minutes", 1000.0,
            [make_game(1000.0) for _ in range(10)]
        )
        excluded_comparison["raw_features"]["metrics"]["minutes_per_game"] = 10.0

        result = evaluate_profile(
            make_dataset([eligible]),
            profile,
            comparison_dataset=make_dataset([
                eligible, eligible_comparison, excluded_comparison
            ]),
            min_sample=5,
        )

        evidence = result["all_results"][0]["metric_evidence"]["points_per_40"]
        self.assertEqual(evidence["comparison_population"], 2)
        self.assertEqual(
            result["comparison_population"]["players_after_hard_filters"], 2
        )
        self.assertEqual(
            result["comparison_population"]["players_excluded_by_hard_filters"], 1
        )

    def test_hard_filter_reads_legacy_minutes_per_game_from_averages(self):
        profile = make_profile()
        profile["hard_filters"] = [{
            "metric_id": "minutes_per_game",
            "operator": "gte",
            "value": 15,
            "required": True,
        }]
        player = make_player(
            "legacy", 30.0, [make_game(30.0) for _ in range(10)]
        )
        player["raw_features"]["averages"] = {"minutes_per_game": 28.5}

        result = evaluate_profile(
            make_dataset([player]),
            profile,
            min_sample=5,
        )

        self.assertTrue(result["all_results"][0]["scoring_evidence"]["hard_filters"]["passed"])
        self.assertEqual(result["players_eligible"], 1)

    def test_minimum_reliability_excludes_five_game_sample_at_point_three_five(self):
        player = make_player(
            "five_games", 30.0, [make_game(30.0) for _ in range(5)]
        )
        result = evaluate_profile(
            make_dataset([player]),
            make_profile(),
            min_sample=5,
            shrinkage_games=10,
            minimum_reliability=0.35,
        )
        evidence = result["all_results"][0]
        self.assertAlmostEqual(evidence["average_sample_reliability"], 5 / 15)
        self.assertFalse(evidence["eligible"])
        self.assertIn("INSUFFICIENT_SAMPLE_RELIABILITY", evidence["exclusion_reasons"])


if __name__ == "__main__":
    unittest.main()
