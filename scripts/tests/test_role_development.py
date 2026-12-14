
import unittest

from analytics.role_development import analyze_role_development


class TestRoleDevelopment(unittest.TestCase):

    def test_increased_responsibility_with_efficiency_maintained(self):
        seasons = [
            {
                "season": "2024-25",
                "games_played": 25,
                "minutes_per_game": 18,
                "points_per_game": 7,
                "assists_per_game": 2,
                "starts": 2,
                "field_goal_attempts_per_game": 5,
                "free_throw_attempts_per_game": 2,
                "true_shooting_percentage": 55,
                "role_label": "Bench Guard",
            },
            {
                "season": "2025-26",
                "games_played": 28,
                "minutes_per_game": 28,
                "points_per_game": 12,
                "assists_per_game": 4,
                "starts": 25,
                "field_goal_attempts_per_game": 10,
                "free_throw_attempts_per_game": 4,
                "true_shooting_percentage": 54,
                "role_label": "Starting Guard",
            },
        ]

        result = analyze_role_development(seasons)

        self.assertEqual(
            result["status"],
            "Increased Responsibility",
        )

        self.assertIn(
            "Maintained shooting efficiency",
            result["development_indicators"],
        )

        self.assertEqual(
            result["role_transition"],
            "Bench Guard -> Starting Guard",
        )

    def test_increased_minutes_without_efficiency_data(self):
        seasons = [
            {
                "season": "2024-25",
                "games_played": 20,
                "minutes_per_game": 15,
                "points_per_game": 5,
                "assists_per_game": 1,
            },
            {
                "season": "2025-26",
                "games_played": 25,
                "minutes_per_game": 25,
                "points_per_game": 9,
                "assists_per_game": 2,
            },
        ]

        result = analyze_role_development(seasons)

        self.assertEqual(
            result["status"],
            "Increased Responsibility",
        )

        self.assertEqual(
            result["adaptation_assessment"],
            "Some evidence of adaptation; additional evidence needed",
        )

    def test_no_clear_responsibility_increase(self):
        seasons = [
            {
                "season": "2024-25",
                "games_played": 25,
                "minutes_per_game": 25,
                "points_per_game": 12,
                "assists_per_game": 3,
            },
            {
                "season": "2025-26",
                "games_played": 25,
                "minutes_per_game": 25,
                "points_per_game": 12,
                "assists_per_game": 3,
            },
        ]

        result = analyze_role_development(seasons)

        self.assertEqual(
            result["status"],
            "No Clear Responsibility Increase",
        )

    def test_role_change_is_recorded(self):
        seasons = [
            {
                "season": "2024-25",
                "games_played": 20,
                "minutes_per_game": 20,
                "points_per_game": 8,
                "assists_per_game": 2,
                "role_label": "Secondary Creator",
            },
            {
                "season": "2025-26",
                "games_played": 25,
                "minutes_per_game": 20,
                "points_per_game": 8,
                "assists_per_game": 2,
                "role_label": "Primary Creator",
            },
        ]

        result = analyze_role_development(seasons)

        self.assertEqual(
            result["role_transition"],
            "Secondary Creator -> Primary Creator",
        )

    def test_insufficient_history(self):
        result = analyze_role_development([])

        self.assertEqual(
            result["status"],
            "Insufficient History",
        )

    def test_missing_required_data_is_rejected(self):
        seasons = [
            {
                "season": "2024-25",
                "games_played": 20,
                "minutes_per_game": 20,
                "points_per_game": 8,
            },
            {
                "season": "2025-26",
                "games_played": 25,
                "minutes_per_game": 25,
                "points_per_game": 10,
            },
        ]

        with self.assertRaises(ValueError):
            analyze_role_development(seasons)

    def test_successful_adaptation_despite_efficiency_decline(self):
        seasons = [
            {
                "season": "2024-25",
                "games_played": 25,
                "minutes_per_game": 20,
                "points_per_game": 8,
                "assists_per_game": 2,
                "turnovers_per_game": 2,
                "true_shooting_percentage": 55,
            },
            {
                "season": "2025-26",
                "games_played": 28,
                "minutes_per_game": 30,
                "points_per_game": 12,
                "assists_per_game": 5,
                "turnovers_per_game": 2.5,
                "true_shooting_percentage": 51,
            },
        ]

        result = analyze_role_development(seasons)

        self.assertEqual(
            result["adaptation_assessment"],
            "Positive evidence of adaptation to increased responsibility",
        )

        self.assertIn(
            "Increased assist production",
            result["adaptation_evidence"],
        )

        self.assertIn(
            "Maintained control of turnovers relative to playing time",
            result["adaptation_evidence"],
        )

        self.assertTrue(
            any(
                "Shooting efficiency declined" in flag
                for flag in result["investigation_flags"]
            )
        )


    def test_reduced_responsibility_is_not_automatically_regression(self):
        seasons = [
            {
                "season": "2024-25",
                "games_played": 28,
                "minutes_per_game": 30,
                "points_per_game": 14,
                "assists_per_game": 4,
                "starts": 26,
                "field_goal_attempts_per_game": 11,
                "free_throw_attempts_per_game": 4,
                "true_shooting_percentage": 57,
                "role_label": "Starting Guard",
            },
            {
                "season": "2025-26",
                "games_played": 25,
                "minutes_per_game": 18,
                "points_per_game": 9,
                "assists_per_game": 2,
                "starts": 3,
                "field_goal_attempts_per_game": 6,
                "free_throw_attempts_per_game": 2,
                "true_shooting_percentage": 58,
                "role_label": "Bench Guard",
            },
        ]

        result = analyze_role_development(seasons)

        self.assertEqual(
            result["status"],
            "No Clear Responsibility Increase",
        )

        self.assertEqual(
            result["role_transition"],
            "Starting Guard -> Bench Guard",
        )

        self.assertEqual(
            result["adaptation_assessment"],
            "No clear increase in responsibility to evaluate",
        )

        self.assertNotIn(
            "Regression",
            result["adaptation_assessment"],
        )

        self.assertIn(
            "Reduced playing time",
            result["investigation_flags"],
        )

    def test_scoring_improves_despite_reduced_playing_time(self):
        seasons = [
            {
                "season": "2024-25",
                "games_played": 28,
                "minutes_per_game": 30,
                "points_per_game": 12,
                "assists_per_game": 3,
                "starts": 25,
                "field_goal_attempts_per_game": 10,
                "free_throw_attempts_per_game": 4,
                "true_shooting_percentage": 55,
            },
            {
                "season": "2025-26",
                "games_played": 25,
                "minutes_per_game": 18,
                "points_per_game": 9,
                "assists_per_game": 2,
                "starts": 5,
                "field_goal_attempts_per_game": 7,
                "free_throw_attempts_per_game": 3,
                "true_shooting_percentage": 56,
            },
        ]

        result = analyze_role_development(seasons)

        self.assertEqual(
            result["status"],
            "No Clear Responsibility Increase",
        )

        self.assertIn(
            "Reduced playing time",
            result["investigation_flags"],
        )

        self.assertEqual(
            result["responsibility_changes"]["points_per_40_change"],
            4.0,
        )

        self.assertEqual(
            result["responsibility_changes"]["true_shooting_percentage_change"],
            1.0,
        )

        self.assertNotIn(
            "Regression",
            result["adaptation_assessment"],
        )

    def test_increased_turnover_burden_prevents_unqualified_positive_assessment(self):
        seasons = [
            {
                "season": "2024-25",
                "games_played": 25,
                "minutes_per_game": 20,
                "points_per_game": 9,
                "assists_per_game": 2,
                "turnovers_per_game": 1,
                "true_shooting_percentage": 54,
            },
            {
                "season": "2025-26",
                "games_played": 28,
                "minutes_per_game": 30,
                "points_per_game": 14,
                "assists_per_game": 5,
                "turnovers_per_game": 3,
                "true_shooting_percentage": 55,
            },
        ]

        result = analyze_role_development(seasons)

        self.assertEqual(
            result["adaptation_assessment"],
            "Mixed evidence; increased turnover burden requires review",
        )

        self.assertIn(
            "Turnover rate increased; decision-making "
            "under greater responsibility needs review",
            result["investigation_flags"],
        )

        self.assertIn(
            "Increased assist production",
            result["adaptation_evidence"],
        )

if __name__ == "__main__":
    unittest.main()
