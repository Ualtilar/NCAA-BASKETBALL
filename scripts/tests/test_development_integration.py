
import unittest

from analytics.player_development import evaluate_player_development


class TestDevelopmentIntegration(unittest.TestCase):

    def test_single_season_includes_role_assessment(self):
        seasons = [
            {
                "season": "2025-26",
                "age": 20,
                "games_played": 15,
                "minutes_per_game": 20,
                "points_per_game": 14,
                "rebounds_per_game": 5,
                "assists_per_game": 3,
            }
        ]

        result = evaluate_player_development(seasons)

        # Role assessment is included, even with only one season.
        self.assertIn("role_development", result)
        self.assertEqual(
            result["role_development"]["status"],
            "Insufficient History",
        )

        # Existing development outputs remain available.
        self.assertIn("development_status", result)
        self.assertIn("development_profiles", result)
        self.assertIn("development_score", result)
        self.assertIn("confidence", result)

        self.assertIn("Early Upside", result["development_profiles"])

    def test_multiple_seasons_includes_role_assessment(self):
        seasons = [
            {
                "season": "2024-25",
                "age": 20,
                "games_played": 15,
                "minutes_per_game": 15,
                "points_per_game": 8,
                "rebounds_per_game": 3,
                "assists_per_game": 2,
                "starts": 0,
                "field_goal_attempts_per_game": 5,
                "free_throw_attempts_per_game": 2,
                "turnovers_per_game": 1.5,
                "true_shooting_percentage": 55,
            },
            {
                "season": "2025-26",
                "age": 21,
                "games_played": 20,
                "minutes_per_game": 25,
                "points_per_game": 14,
                "rebounds_per_game": 5,
                "assists_per_game": 4,
                "starts": 18,
                "field_goal_attempts_per_game": 9,
                "free_throw_attempts_per_game": 3,
                "turnovers_per_game": 2,
                "true_shooting_percentage": 54,
            },
        ]

        result = evaluate_player_development(seasons)

        # Role assessment is integrated into the main result.
        self.assertIn("role_development", result)
        role = result["role_development"]

        self.assertEqual(
            role["status"],
            "Increased Responsibility",
        )
        self.assertTrue(role["responsibility_changes"])
        self.assertTrue(role["development_indicators"])

        # Existing development outputs remain present and separate.
        self.assertIn("development_status", result)
        self.assertIn("development_profiles", result)
        self.assertIn("development_score", result)
        self.assertIn("season_comparison", result)
        self.assertIn("development_drivers", result)

        self.assertIsInstance(result["development_profiles"], list)
        self.assertIsInstance(result["season_comparison"], dict)

        # Role integration must not manufacture a development score.
        self.assertIsNone(result["development_score"])


if __name__ == "__main__":
    unittest.main()
