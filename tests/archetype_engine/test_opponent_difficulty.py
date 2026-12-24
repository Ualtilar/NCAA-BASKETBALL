import unittest

from analytics.archetype_engine.opponent_difficulty import (
    SKILL_RATING_MAP,
    _rank_score,
    calculate_opponent_difficulty,
    rank_team_ratings,
)


class TestOpponentDifficulty(unittest.TestCase):
    def test_top_50_has_more_rank_separation_than_lower_tiers(self):
        self.assertGreater(_rank_score(1) - _rank_score(50),
                           _rank_score(51) - _rank_score(100))
        self.assertGreater(_rank_score(100) - _rank_score(200),
                           _rank_score(200) - _rank_score(365))

    def test_rank_365_is_not_zero_and_is_soft_compressed(self):
        self.assertGreater(_rank_score(365), 0.0)
        self.assertLess(_rank_score(365), _rank_score(201))
        self.assertLess(_rank_score(365) - _rank_score(300), 0.05)

    def test_skill_mapping_uses_defense_for_offense_and_offense_for_defense(self):
        self.assertIn("defensive_efficiency", SKILL_RATING_MAP["points"])
        self.assertIn("defensive_rebound_percentage",
                      SKILL_RATING_MAP["offensive_rebounds"])
        self.assertIn("offensive_rebound_percentage",
                      SKILL_RATING_MAP["defensive_rebounds"])
        self.assertIn("offensive_efficiency", SKILL_RATING_MAP["blocks"])
        self.assertEqual(
            SKILL_RATING_MAP["turnovers"],
            {"defensive_turnover_rate": False},
        )

    def test_equal_team_ratings_receive_equal_ranks(self):
        ranks = rank_team_ratings({
            "team_a": {"defensive_efficiency": 100.0},
            "team_b": {"defensive_efficiency": 100.0},
            "team_c": {"defensive_efficiency": 110.0},
        })
        self.assertEqual(
            ranks["team_a"]["defensive_efficiency"],
            ranks["team_b"]["defensive_efficiency"],
        )

    def test_tough_defense_gets_higher_offensive_difficulty(self):
        ratings = {
            "elite": {
                "defensive_efficiency": 90.0,
                "opponent_effective_field_goal_percentage": 0.42,
                "offensive_efficiency": 120.0,
                "effective_field_goal_percentage": 0.58,
                "defensive_rebound_percentage": 0.78,
                "offensive_rebound_percentage": 0.35,
                "turnover_rate": 0.12,
            },
            "weak": {
                "defensive_efficiency": 115.0,
                "opponent_effective_field_goal_percentage": 0.55,
                "offensive_efficiency": 95.0,
                "effective_field_goal_percentage": 0.45,
                "defensive_rebound_percentage": 0.65,
                "offensive_rebound_percentage": 0.22,
                "turnover_rate": 0.20,
            },
        }
        ranks = rank_team_ratings(ratings)
        elite = calculate_opponent_difficulty(
            {"games_played": 8, **ratings["elite"]}, ranks, "elite"
        )
        weak = calculate_opponent_difficulty(
            {"games_played": 8, **ratings["weak"]}, ranks, "weak"
        )
        self.assertGreater(
            elite["scores"]["points_per_40"],
            weak["scores"]["points_per_40"],
        )
        self.assertGreater(
            elite["scores"]["offensive_rebounds"],
            weak["scores"]["offensive_rebounds"],
        )
        self.assertGreater(
            elite["scores"]["blocks"],
            weak["scores"]["blocks"],
        )

    def test_stronger_turnover_forcing_defense_is_tougher_for_ball_security(self):
        ratings = {
            "pressure_defense": {
                "defensive_turnover_rate": 0.25,
            },
            "low_pressure_defense": {
                "defensive_turnover_rate": 0.10,
            },
        }
        ranks = rank_team_ratings(ratings)

        pressure = calculate_opponent_difficulty(
            {"games_played": 10, **ratings["pressure_defense"]},
            ranks,
            "pressure_defense",
        )
        low_pressure = calculate_opponent_difficulty(
            {"games_played": 10, **ratings["low_pressure_defense"]},
            ranks,
            "low_pressure_defense",
        )

        self.assertGreater(
            pressure["scores"]["turnovers"],
            low_pressure["scores"]["turnovers"],
        )

    def test_early_opponent_ratings_are_shrunk_toward_neutral(self):
        ratings = {
            "elite": {
                "defensive_efficiency": 90.0,
                "opponent_effective_field_goal_percentage": 0.42,
            },
            "weak": {
                "defensive_efficiency": 115.0,
                "opponent_effective_field_goal_percentage": 0.55,
            },
        }
        ranks = rank_team_ratings(ratings)
        one_game = calculate_opponent_difficulty(
            {"games_played": 1, **ratings["elite"]}, ranks, "elite"
        )
        ten_games = calculate_opponent_difficulty(
            {"games_played": 10, **ratings["elite"]}, ranks, "elite"
        )
        self.assertLess(
            one_game["scores"]["points_per_40"],
            ten_games["scores"]["points_per_40"],
        )
        self.assertLess(
            one_game["opponent_rating_reliability"],
            ten_games["opponent_rating_reliability"],
        )


    def test_partial_league_rating_coverage_shrinks_rank_effect_toward_neutral(self):
        # Ten teams have usable ratings, but the season contains 365 D-I teams.
        ratings = {f"team_{i}": {} for i in range(365)}
        for i in range(10):
            ratings[f"team_{i}"] = {
                "defensive_efficiency": 90.0 + i,
            }
        ranks = rank_team_ratings(ratings)

        result = calculate_opponent_difficulty(
            {
                "games_played": 10,
                "defensive_efficiency": 99.0,
            },
            ranks,
            "team_9",
        )
        component = result["rating_ranks"]["points"]["defensive_efficiency"]

        self.assertEqual(component["teams_ranked"], 10)
        self.assertEqual(component["league_population"], 365)
        self.assertAlmostEqual(component["league_rating_coverage"], 10 / 365)
        self.assertAlmostEqual(component["projected_league_rank"], 365.0)
        self.assertAlmostEqual(result["scores"]["points_per_40"], 0.5 - (0.05 * 0.5 * 10 / 365))
        self.assertLess(result["scores"]["points_per_40"], 0.501)

    def test_full_365_team_population_preserves_absolute_rank_curve(self):
        ratings = {
            f"team_{i}": {"defensive_efficiency": 90.0 + i}
            for i in range(365)
        }
        ranks = rank_team_ratings(ratings)
        result = calculate_opponent_difficulty(
            {
                "games_played": 10,
                "defensive_efficiency": 454.0,
            },
            ranks,
            "team_364",
        )
        component = result["rating_ranks"]["points"]["defensive_efficiency"]

        self.assertEqual(component["teams_ranked"], 365)
        self.assertEqual(component["league_population"], 365)
        self.assertEqual(component["projected_league_rank"], 365.0)
        self.assertAlmostEqual(result["scores"]["points_per_40"], 0.475)

    def test_missing_ratings_remain_missing(self):
        result = calculate_opponent_difficulty(
            {"games_played": 0}, {}, "unknown"
        )
        self.assertFalse(result["available"])
        self.assertEqual(result["scores"], {})


if __name__ == "__main__":
    unittest.main()
