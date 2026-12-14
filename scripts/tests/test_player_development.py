
import unittest

from analytics.player_development import (
    evaluate_player_development,
    analyze_development_trajectory,
)


class TestPlayerDevelopment(unittest.TestCase):

    def test_late_developer(self):
        seasons = [
            {
                "season": "2024-25",
                "age": 21,
                "games_played": 15,
                "minutes_per_game": 18.0,
                "points_per_game": 7.2,
                "rebounds_per_game": 2.8,
                "assists_per_game": 1.4,
                "fg_percentage": 41.0,
                "three_point_percentage": 31.0,
                "free_throw_percentage": 68.0,
                "field_goal_attempts_per_game": 10.0,
                "three_point_attempts_per_game": 3.0,
                "free_throw_attempts_per_game": 2.0,
            },
            {
                "season": "2025-26",
                "age": 22,
                "games_played": 28,
                "minutes_per_game": 29.0,
                "points_per_game": 14.6,
                "rebounds_per_game": 4.5,
                "assists_per_game": 3.1,
                "fg_percentage": 47.0,
                "three_point_percentage": 38.0,
                "free_throw_percentage": 79.0,
                "field_goal_attempts_per_game": 12.0,
                "three_point_attempts_per_game": 4.0,
                "free_throw_attempts_per_game": 3.0,
            },
        ]

        result = evaluate_player_development(seasons)

        self.assertEqual(result["development_status"], "Late Developer")
        self.assertIn("Improved field goal shooting", result["development_drivers"])
        self.assertIsNone(result["development_score"])

    def test_early_upside(self):
        seasons = [
            {
                "season": "2026-27",
                "age": 19,
                "games_played": 16,
                "minutes_per_game": 30.0,
                "points_per_game": 16.5,
                "rebounds_per_game": 5.2,
                "assists_per_game": 3.8,
                "fg_percentage": 48.0,
                "three_point_percentage": 37.0,
                "free_throw_percentage": 80.0,
            }
        ]

        result = evaluate_player_development(seasons)

        self.assertEqual(result["development_status"], "Early Upside")
        self.assertEqual(result["confidence"], "Low")
        self.assertIsNone(result["development_score"])

    def test_growth_caused_by_more_minutes(self):
        seasons = [
            {
                "season": "2024-25",
                "age": 21,
                "games_played": 25,
                "minutes_per_game": 20.0,
                "points_per_game": 10.0,
                "rebounds_per_game": 3.0,
                "assists_per_game": 2.0,
            },
            {
                "season": "2025-26",
                "age": 22,
                "games_played": 28,
                "minutes_per_game": 30.0,
                "points_per_game": 15.0,
                "rebounds_per_game": 4.5,
                "assists_per_game": 3.0,
            },
        ]

        result = evaluate_player_development(seasons)

        self.assertIn(
            "Scoring growth may be largely opportunity-driven",
            result["investigation_flags"],
        )
        self.assertEqual(
            result["development_status"],
            "Stable / No Clear Improvement",
        )

    def test_missing_age_does_not_disqualify_player(self):
        seasons = [
            {
                "season": "2024-25",
                "age": None,
                "games_played": 25,
                "minutes_per_game": 25.0,
                "points_per_game": 8.0,
                "rebounds_per_game": 3.0,
                "assists_per_game": 2.0,
            },
            {
                "season": "2025-26",
                "age": None,
                "games_played": 27,
                "minutes_per_game": 26.0,
                "points_per_game": 13.0,
                "rebounds_per_game": 4.0,
                "assists_per_game": 3.0,
            },
        ]

        result = evaluate_player_development(seasons)

        self.assertEqual(result["development_status"], "Rapid Developer")

    def test_insufficient_history(self):
        seasons = [
            {
                "season": "2026-27",
                "age": 23,
                "games_played": 8,
                "minutes_per_game": 15.0,
                "points_per_game": 6.0,
                "rebounds_per_game": 2.0,
                "assists_per_game": 1.0,
            }
        ]

        result = evaluate_player_development(seasons)

        self.assertEqual(
            result["development_status"],
            "Insufficient Development History",
        )

    def test_invalid_percentage_is_rejected(self):
        seasons = [
            {
                "season": "2026-27",
                "age": 20,
                "games_played": 15,
                "minutes_per_game": 20.0,
                "points_per_game": 10.0,
                "rebounds_per_game": 3.0,
                "assists_per_game": 2.0,
                "fg_percentage": 150.0,
            }
        ]

        with self.assertRaises(ValueError):
            evaluate_player_development(seasons)

    def test_improvement_despite_reduced_minutes(self):
        seasons = [
            {
                "season": "2024-25",
                "age": 21,
                "games_played": 25,
                "minutes_per_game": 24.0,
                "points_per_game": 9.0,
                "rebounds_per_game": 3.0,
                "assists_per_game": 2.0,
                "fg_percentage": 42.0,
                "three_point_percentage": 32.0,
            },
            {
                "season": "2025-26",
                "age": 22,
                "games_played": 25,
                "minutes_per_game": 18.0,
                "points_per_game": 10.0,
                "rebounds_per_game": 3.5,
                "assists_per_game": 3.0,
                "fg_percentage": 46.0,
                "three_point_percentage": 36.0,
            },
        ]

        result = evaluate_player_development(seasons)

        self.assertEqual(result["development_status"], "Late Developer")
        self.assertIn(
            "Scoring production improved relative to playing time",
            result["development_drivers"],
        )

    def test_unassessed_dimensions_are_always_returned(self):
        seasons = [
            {
                "season": "2025-26",
                "age": 20,
                "games_played": 25,
                "minutes_per_game": 20,
                "points_per_game": 12,
                "rebounds_per_game": 4,
                "assists_per_game": 3,
            }
        ]

        result = evaluate_player_development(seasons)

        self.assertIn("unassessed_dimensions", result)
        self.assertGreater(len(result["unassessed_dimensions"]), 0)
        self.assertIn(
            "Physical profile and athleticism",
            result["unassessed_dimensions"],
        )

    def test_missing_points_per_game_is_rejected(self):
        seasons = [{
            "season": "2025-26",
            "age": 20,
            "games_played": 20,
            "minutes_per_game": 25,
            "points_per_game": None,
            "rebounds_per_game": 4,
            "assists_per_game": 3,
        }]

        with self.assertRaises(ValueError):
            evaluate_player_development(seasons)

    def test_negative_statistics_are_rejected(self):
        seasons = [{
            "season": "2025-26",
            "age": 20,
            "games_played": 20,
            "minutes_per_game": 25,
            "points_per_game": -2,
            "rebounds_per_game": 4,
            "assists_per_game": 3,
        }]

        with self.assertRaises(ValueError):
            evaluate_player_development(seasons)

    def test_invalid_age_is_rejected(self):
        seasons = [{
            "season": "2025-26",
            "age": -1,
            "games_played": 20,
            "minutes_per_game": 25,
            "points_per_game": 12,
            "rebounds_per_game": 4,
            "assists_per_game": 3,
        }]

        with self.assertRaises(ValueError):
            evaluate_player_development(seasons)

    def test_low_volume_shooting_improvement_does_not_qualify(self):
        seasons = [
            {
                "season": "2024-25",
                "age": 22,
                "games_played": 20,
                "minutes_per_game": 20,
                "points_per_game": 8,
                "rebounds_per_game": 3,
                "assists_per_game": 2,
                "three_point_percentage": 30,
                "three_point_attempts_per_game": 0.5,
            },
            {
                "season": "2025-26",
                "age": 23,
                "games_played": 20,
                "minutes_per_game": 20,
                "points_per_game": 8,
                "rebounds_per_game": 3,
                "assists_per_game": 2,
                "three_point_percentage": 38,
                "three_point_attempts_per_game": 0.6,
            },
        ]

        result = evaluate_player_development(seasons)

        assert result["development_status"] == (
            "Stable / No Clear Improvement"
        )

        assert result["season_comparison"][
            "three_point_percentage_change"
        ] == 8

        assert any(
            "attempt volume" in flag
            for flag in result["investigation_flags"]
    )


    def test_fewer_than_minimum_games_returns_insufficient_sample(self):
        seasons = [
            {
                "season": "2024-25",
                "age": 21,
                "games_played": 5,
                "minutes_per_game": 20,
                "points_per_game": 8,
                "rebounds_per_game": 3,
                "assists_per_game": 2,
            },
            {
                "season": "2025-26",
                "age": 22,
                "games_played": 5,
                "minutes_per_game": 25,
                "points_per_game": 14,
                "rebounds_per_game": 5,
                "assists_per_game": 4,
            },
        ]

        result = evaluate_player_development(seasons)

        self.assertEqual(
            result["development_status"],
            "Insufficient Sample",
        )

    def test_fewer_than_minimum_total_minutes_returns_insufficient_sample(self):
        seasons = [
            {
                "season": "2024-25",
                "age": 21,
                "games_played": 10,
                "minutes_per_game": 10,
                "points_per_game": 4,
                "rebounds_per_game": 2,
                "assists_per_game": 1,
            },
            {
                "season": "2025-26",
                "age": 22,
                "games_played": 10,
                "minutes_per_game": 12,
                "points_per_game": 8,
                "rebounds_per_game": 3,
                "assists_per_game": 2,
            },
        ]

        result = evaluate_player_development(seasons)

        self.assertEqual(
            result["development_status"],
            "Insufficient Sample",
        )
    def test_rebounds_increase_from_minutes_are_not_development(self):
        seasons = [
            {
                "season": "2024-25",
                "age": 21,
                "games_played": 20,
                "minutes_per_game": 15,
                "points_per_game": 6,
                "rebounds_per_game": 3,
                "assists_per_game": 1,
            },
            {
                "season": "2025-26",
                "age": 22,
                "games_played": 25,
                "minutes_per_game": 30,
                "points_per_game": 12,
                "rebounds_per_game": 6,
                "assists_per_game": 2,
            },
        ]

        result = evaluate_player_development(seasons)

        self.assertIn(
            "Rebounding",
            result["investigation_flags"][0]
            if result["investigation_flags"]
            else "",
        )
    def test_assist_improvement_per_40_is_recognized(self):
        seasons = [
            {
                "season": "2024-25",
                "age": 21,
                "games_played": 20,
                "minutes_per_game": 25,
                "points_per_game": 8,
                "rebounds_per_game": 3,
                "assists_per_game": 2,
            },
            {
                "season": "2025-26",
                "age": 22,
                "games_played": 25,
                "minutes_per_game": 25,
                "points_per_game": 8,
                "rebounds_per_game": 3,
                "assists_per_game": 4,
            },
        ]

        result = evaluate_player_development(seasons)

        self.assertIn(
            "Improved playmaking",
            result["development_drivers"],
        )
    def test_scoring_growth_despite_reduced_minutes_is_recognized(self):
        seasons = [
            {
                "season": "2024-25",
                "age": 21,
                "games_played": 20,
                "minutes_per_game": 30,
                "points_per_game": 10,
                "rebounds_per_game": 3,
                "assists_per_game": 2,
            },
            {
                "season": "2025-26",
                "age": 22,
                "games_played": 25,
                "minutes_per_game": 20,
                "points_per_game": 9,
                "rebounds_per_game": 3,
                "assists_per_game": 2,
            },
        ]

        result = evaluate_player_development(seasons)

        self.assertIn(
            "Scoring production improved relative to playing time",
            result["development_drivers"],
        )

    def test_player_can_have_overlapping_development_profiles(self):
        seasons = [
            {
                "season": "2024-25",
                "age": 21,
                "games_played": 20,
                "minutes_per_game": 25,
                "points_per_game": 8,
                "rebounds_per_game": 3,
                "assists_per_game": 2,
                "fg_percentage": 40,
                "three_point_percentage": 30,
                "field_goal_attempts_per_game": 10,
                "three_point_attempts_per_game": 3,
            },
            {
                "season": "2025-26",
                "age": 22,
                "games_played": 25,
                "minutes_per_game": 25,
                "points_per_game": 9,
                "rebounds_per_game": 3,
                "assists_per_game": 2,
                "fg_percentage": 45,
                "three_point_percentage": 35,
                "field_goal_attempts_per_game": 12,
                "three_point_attempts_per_game": 4,
            },
        ]

        result = evaluate_player_development(seasons)

        self.assertIn(
            "Rapid Developer",
            result["development_profiles"],
        )

        self.assertIn(
            "Late Developer",
            result["development_profiles"],
        )

    def test_established_performer_profile(self):
        seasons = [
            {
                "season": "2024-25",
                "age": 22,
                "games_played": 22,
                "minutes_per_game": 27,
                "points_per_game": 16,
                "rebounds_per_game": 4,
                "assists_per_game": 3,
            },
            {
                "season": "2025-26",
                "age": 23,
                "games_played": 25,
                "minutes_per_game": 28,
                "points_per_game": 16,
                "rebounds_per_game": 4,
                "assists_per_game": 3,
            },
        ]

        result = evaluate_player_development(seasons)

        self.assertIn(
            "Established Performer",
            result["development_profiles"],
        )

    def test_early_upside_profile_with_one_season(self):
        seasons = [
            {
                "season": "2025-26",
                "age": 19,
                "games_played": 15,
                "minutes_per_game": 22,
                "points_per_game": 15,
                "rebounds_per_game": 4,
                "assists_per_game": 3,
            },
        ]

        result = evaluate_player_development(seasons)

        self.assertIn(
            "Early Upside",
            result["development_profiles"],
        )

    def test_consistent_multi_season_improvement(self):
        seasons = [
            {
                "season": "2023-24",
                "minutes_per_game": 25,
                "points_per_game": 8,
                "rebounds_per_game": 3,
                "assists_per_game": 2,
            },
            {
                "season": "2024-25",
                "minutes_per_game": 25,
                "points_per_game": 10,
                "rebounds_per_game": 4,
                "assists_per_game": 3,
            },
            {
                "season": "2025-26",
                "minutes_per_game": 25,
                "points_per_game": 12,
                "rebounds_per_game": 5,
                "assists_per_game": 4,
            },
        ]

        result = analyze_development_trajectory(seasons)

        self.assertEqual(
            result["trajectory_status"],
            "Consistent Improvement",
        )

    def test_breakout_season(self):
        seasons = [
            {
                "season": "2023-24",
                "minutes_per_game": 25,
                "points_per_game": 8,
                "rebounds_per_game": 3,
                "assists_per_game": 2,
            },
            {
                "season": "2024-25",
                "minutes_per_game": 25,
                "points_per_game": 8,
                "rebounds_per_game": 3,
                "assists_per_game": 2,
            },
            {
                "season": "2025-26",
                "minutes_per_game": 25,
                "points_per_game": 14,
                "rebounds_per_game": 5,
                "assists_per_game": 4,
            },
        ]

        result = analyze_development_trajectory(seasons)

        self.assertEqual(
            result["trajectory_status"],
            "Breakout Season",
        )

    def test_recent_regression(self):
        seasons = [
            {
                "season": "2023-24",
                "minutes_per_game": 25,
                "points_per_game": 14,
                "rebounds_per_game": 5,
                "assists_per_game": 4,
            },
            {
                "season": "2024-25",
                "minutes_per_game": 25,
                "points_per_game": 15,
                "rebounds_per_game": 5,
                "assists_per_game": 4,
            },
            {
                "season": "2025-26",
                "minutes_per_game": 25,
                "points_per_game": 8,
                "rebounds_per_game": 3,
                "assists_per_game": 2,
            },
        ]

        result = analyze_development_trajectory(seasons)

        self.assertEqual(
            result["trajectory_status"],
            "Recent Regression",
        )


    def test_possible_development_plateau(self):
        seasons = [
            {
                "season": "2023-24",
                "minutes_per_game": 25,
                "points_per_game": 10,
                "rebounds_per_game": 4,
                "assists_per_game": 3,
            },
            {
                "season": "2024-25",
                "minutes_per_game": 25,
                "points_per_game": 10,
                "rebounds_per_game": 4,
                "assists_per_game": 3,
            },
            {
                "season": "2025-26",
                "minutes_per_game": 25,
                "points_per_game": 10,
                "rebounds_per_game": 4,
                "assists_per_game": 3,
            },
        ]

        result = analyze_development_trajectory(seasons)

        self.assertEqual(
            result["trajectory_status"],
            "Possible Plateau",
        )

    def test_trajectory_insufficient_history(self):
        result = analyze_development_trajectory([])

        self.assertEqual(
            result["trajectory_status"],
            "Insufficient History",
        )

if __name__ == "__main__":
    unittest.main()
