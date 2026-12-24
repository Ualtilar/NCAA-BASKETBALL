import json
import sqlite3
import tempfile
from pathlib import Path

from analytics.archetype_engine.data_adapter import (
    connect_readonly,
    iter_player_game_records,
    load_player_game_records,
)


def create_test_database(path):
    conn = sqlite3.connect(path)

    conn.executescript("""
        CREATE TABLE games (
            game_id TEXT PRIMARY KEY,
            status TEXT,
            completed INTEGER,
            game_date TEXT
        );

        CREATE TABLE players (
            player_id TEXT PRIMARY KEY,
            player_name TEXT,
            position TEXT
        );

        CREATE TABLE player_game_stats (
            id INTEGER PRIMARY KEY,
            game_id TEXT,
            player_id TEXT,
            team_name TEXT,
            espn_team_id TEXT,
            stats_json TEXT
        );
    """)

    records = [
        (
            "game1", "player1", "Alpha Team", "100",
            "2026-11-01T20:00Z",
            {
                "MIN": "30", "PTS": "20", "REB": "5",
                "AST": "4", "TO": "2", "STL": "1",
                "BLK": "1", "OREB": "2", "DREB": "3",
                "PF": "2", "FG": "7-14",
                "3PT": "3-6", "FT": "3-4",
                "did_not_play": False,
            },
        ),
        (
            "game2", "player1", "Alpha Team", "100",
            "2026-11-03T20:00Z",
            {
                "MIN": None, "PTS": "0", "REB": "0",
                "AST": "0", "TO": "0", "STL": "0",
                "BLK": "0", "OREB": "0", "DREB": "0",
                "PF": "0", "FG": "0-0",
                "3PT": "0-0", "FT": "0-0",
                "did_not_play": True,
            },
        ),
        (
            "game3", "player2", "Beta Team", "200",
            "2026-11-05T20:00Z",
            {
                "MIN": None, "PTS": "3", "REB": "1",
                "AST": "0", "TO": "0", "STL": "0",
                "BLK": "0", "OREB": "0", "DREB": "1",
                "PF": "1", "FG": "1-2",
                "3PT": "1-1", "FT": "0-0",
                "did_not_play": False,
            },
        ),
    ]

    for game_id, player_id, team, team_id, date, stats in records:
        conn.execute(
            "INSERT INTO games VALUES (?, ?, ?, ?)",
            (game_id, "STATUS_FINAL", 1, date),
        )

        conn.execute(
            "INSERT OR IGNORE INTO players VALUES (?, ?, ?)",
            (player_id, player_id.title(), "G"),
        )

        conn.execute("""
            INSERT INTO player_game_stats
            (game_id, player_id, team_name, espn_team_id, stats_json)
            VALUES (?, ?, ?, ?, ?)
        """, (
            game_id, player_id, team, team_id,
            json.dumps(stats),
        ))

    conn.commit()
    conn.close()


def test_readonly_connection():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.db"
        create_test_database(path)

        conn = connect_readonly(path)

        try:
            try:
                conn.execute("CREATE TABLE forbidden (id INTEGER)")
                assert False, "Read-only connection allowed a write"
            except sqlite3.OperationalError:
                pass
        finally:
            conn.close()


def test_record_parsing_and_metadata():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.db"
        create_test_database(path)

        records = list(iter_player_game_records(db_path=path))
        first = records[0]

        assert first["player_id"] == "player1"
        assert first["player_name"] == "Player1"
        assert first["team_name"] == "Alpha Team"
        assert first["position"] == "G"
        assert first["parsed"]["minutes"] == 30
        assert first["parsed"]["stats"]["PTS"] == 20
        assert first["parsed"]["shooting"]["FG"]["made"] == 7
        assert first["parsed"]["data_quality"] == (
            "COMPLETE_BOX_SCORE_WITH_MINUTES"
        )


def test_dnp_preserved():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.db"
        create_test_database(path)

        records = list(iter_player_game_records(db_path=path))
        dnp = next(r for r in records if r["game_id"] == "game2")

        assert dnp["parsed"]["data_quality"] == "EXPLICIT_DNP"
        assert dnp["parsed"]["minutes"] is None


def test_missing_minutes_preserved():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.db"
        create_test_database(path)

        records = list(iter_player_game_records(db_path=path))
        record = next(r for r in records if r["game_id"] == "game3")

        assert record["parsed"]["data_quality"] == (
            "BOX_SCORE_WITHOUT_MINUTES"
        )
        assert record["parsed"]["minutes"] is None
        assert record["parsed"]["stats"]["PTS"] == 3


def test_player_filter():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.db"
        create_test_database(path)

        records = list(iter_player_game_records(
            db_path=path,
            player_id="player1",
        ))

        assert len(records) == 2
        assert all(r["player_id"] == "player1" for r in records)


def test_date_filter():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.db"
        create_test_database(path)

        records = list(iter_player_game_records(
            db_path=path,
            start_date="2026-11-03",
            end_date="2026-11-04",
        ))

        assert len(records) == 1
        assert records[0]["game_id"] == "game2"


def test_team_filter():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.db"
        create_test_database(path)

        records = list(iter_player_game_records(
            db_path=path,
            team_ids=["200"],
        ))

        assert len(records) == 1
        assert records[0]["player_id"] == "player2"


def test_empty_team_filter():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.db"
        create_test_database(path)

        records = list(iter_player_game_records(
            db_path=path,
            team_ids=[],
        ))

        assert records == []


def test_load_player_game_records():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.db"
        create_test_database(path)

        records = load_player_game_records("player1", db_path=path)

        assert len(records) == 2
        assert records[0]["player_id"] == "player1"


if __name__ == "__main__":
    tests = [
        test_readonly_connection,
        test_record_parsing_and_metadata,
        test_dnp_preserved,
        test_missing_minutes_preserved,
        test_player_filter,
        test_date_filter,
        test_team_filter,
        test_empty_team_filter,
        test_load_player_game_records,
    ]

    for test in tests:
        test()
        print(f"PASS: {test.__name__}")

    print(f"\nALL {len(tests)} DATA ADAPTER TESTS PASSED")
from analytics.archetype_engine.data_adapter import load_player_feature_record


def test_player_feature_integration():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.db"
        create_test_database(path)

        result = load_player_feature_record("player1", db_path=path)

        assert result is not None
        assert result["player_id"] == "player1"
        assert result["player_name"] == "Player1"
        assert result["games_total"] == 2
        assert result["games_with_performance_data"] == 1
        assert result["features"]["totals"]["points"] == 20
        assert result["quality_counts"]["EXPLICIT_DNP"] == 1
        assert result["quality_counts"][
            "COMPLETE_BOX_SCORE_WITH_MINUTES"
        ] == 1


def test_missing_player_returns_none():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.db"
        create_test_database(path)

        result = load_player_feature_record("unknown", db_path=path)

        assert result is None


if __name__ == "__main__":
    test_player_feature_integration()
    print("PASS: test_player_feature_integration")

    test_missing_player_returns_none()
    print("PASS: test_missing_player_returns_none")

    print("\nALL 2 FEATURE INTEGRATION TESTS PASSED")
