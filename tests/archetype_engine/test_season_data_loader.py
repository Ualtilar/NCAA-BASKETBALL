import json
import tempfile
from pathlib import Path

from analytics.archetype_engine.season_data_loader import (
    load_season_games,
)


def make_game(game_id, season, date, status="STATUS_FINAL"):
    return {
        "game_id": game_id,
        "season": season,
        "game_date": date,
        "espn_status": status,
        "teams": [],
    }


def write_games(path, games):
    with path.open("w", encoding="utf-8") as file:
        for game in games:
            file.write(json.dumps(game) + "\n")


def test_only_requested_season_loaded():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "games.jsonl"

        write_games(path, [
            make_game("old", "2025-26", "2026-02-01"),
            make_game("current", "2026-27", "2026-11-01"),
            make_game("future", "2027-28", "2027-11-01"),
        ])

        result = load_season_games("2026-27", path)

        assert len(result) == 1
        assert result[0]["game_id"] == "current"


def test_only_completed_games_loaded():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "games.jsonl"

        write_games(path, [
            make_game("final", "2026-27", "2026-11-01"),
            make_game(
                "progress", "2026-27", "2026-11-02",
                "STATUS_IN_PROGRESS",
            ),
            make_game(
                "scheduled", "2026-27", "2026-11-03",
                "STATUS_SCHEDULED",
            ),
        ])

        result = load_season_games("2026-27", path)

        assert len(result) == 1
        assert result[0]["game_id"] == "final"


def test_empty_season_returns_empty_list():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "games.jsonl"

        write_games(path, [
            make_game("old", "2025-26", "2026-02-01"),
        ])

        result = load_season_games("2026-27", path)

        assert result == []


def test_games_sorted_chronologically():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "games.jsonl"

        write_games(path, [
            make_game("later", "2026-27", "2026-11-10"),
            make_game("earlier", "2026-27", "2026-11-01"),
        ])

        result = load_season_games("2026-27", path)

        assert [game["game_id"] for game in result] == [
            "earlier", "later"
        ]


def test_duplicate_game_ids_rejected():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "games.jsonl"

        write_games(path, [
            make_game("duplicate", "2026-27", "2026-11-01"),
            make_game("duplicate", "2026-27", "2026-11-02"),
        ])

        try:
            load_season_games("2026-27", path)
            assert False, "Duplicate game IDs were accepted"
        except ValueError:
            pass


if __name__ == "__main__":
    tests = [
        test_only_requested_season_loaded,
        test_only_completed_games_loaded,
        test_empty_season_returns_empty_list,
        test_games_sorted_chronologically,
        test_duplicate_game_ids_rejected,
    ]

    for test in tests:
        test()
        print(f"PASS: {test.__name__}")

    print(f"\nALL {len(tests)} SEASON LOADER TESTS PASSED")
