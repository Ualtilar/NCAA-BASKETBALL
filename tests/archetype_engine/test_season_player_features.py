import json
import sqlite3
import tempfile
from pathlib import Path

from analytics.archetype_engine.season_player_features import (
    build_season_player_features,
)


def make_team(team_id, points, home_away):
    return {
        "team_id": str(team_id),
        "team_name": f"Team {team_id}",
        "points": points,
        "home_away": home_away,
        "statistics": {
            "field_goals_made": 30,
            "field_goals_attempted": 60,
            "three_pointers_made": 8,
            "three_pointers_attempted": 20,
            "free_throws_made": 12,
            "free_throws_attempted": 15,
            "offensive_rebounds": 10,
            "total_rebounds": 40,
            "total_turnovers": 12,
        },
    }


def make_game(game_id, date, team_a, team_b):
    return {
        "game_id": game_id,
        "season": "2026-27",
        "game_date": date,
        "espn_status": "STATUS_FINAL",
        "teams": [
            make_team(team_a, 80, "home"),
            make_team(team_b, 70, "away"),
        ],
    }


def make_stats(points, did_not_play=False):
    if did_not_play:
        return {
            "MIN": None,
            "PTS": "0",
            "REB": "0",
            "AST": "0",
            "TO": "0",
            "STL": "0",
            "BLK": "0",
            "OREB": "0",
            "DREB": "0",
            "PF": "0",
            "FG": "0-0",
            "3PT": "0-0",
            "FT": "0-0",
            "did_not_play": True,
        }

    return {
        "MIN": "30",
        "PTS": str(points),
        "REB": "5",
        "AST": "4",
        "TO": "2",
        "STL": "1",
        "BLK": "1",
        "OREB": "2",
        "DREB": "3",
        "PF": "2",
        "FG": "7-14",
        "3PT": "3-6",
        "FT": "3-4",
        "did_not_play": False,
    }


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

    games = [
        ("prior", "2026-11-01T20:00Z"),
        ("current", "2026-11-10T20:00Z"),
        ("dnp", "2026-11-15T20:00Z"),
        ("old_season", "2026-03-01T20:00Z"),
    ]

    for game_id, date in games:
        conn.execute(
            "INSERT INTO games VALUES (?, ?, ?, ?)",
            (game_id, "STATUS_FINAL", 1, date),
        )

    conn.executemany(
        "INSERT INTO players VALUES (?, ?, ?)",
        [
            ("p1", "Player One", "G"),
            ("p2", "Player Two", "F"),
        ],
    )

    records = [
        ("prior", "p2", "Team 200", "200", make_stats(15)),
        ("current", "p1", "Team 100", "100", make_stats(20)),
        ("dnp", "p1", "Team 100", "100", make_stats(0, True)),
        ("old_season", "p1", "Team 100", "100", make_stats(30)),
    ]

    for game_id, player_id, team, team_id, stats in records:
        conn.execute("""
            INSERT INTO player_game_stats
            (game_id, player_id, team_name, espn_team_id, stats_json)
            VALUES (?, ?, ?, ?, ?)
        """, (
            game_id,
            player_id,
            team,
            team_id,
            json.dumps(stats),
        ))

    conn.commit()
    conn.close()


def write_enrichment(path):
    games = [
        make_game("prior", "2026-11-01", 200, 300),
        make_game("current", "2026-11-10", 100, 200),
        make_game("dnp", "2026-11-15", 100, 400),
    ]

    with path.open("w", encoding="utf-8") as file:
        for game in games:
            file.write(json.dumps(game) + "\n")


def build_test_result(tmp):
    root = Path(tmp)
    db_path = root / "test.db"
    enrichment_path = root / "games.jsonl"

    create_test_database(db_path)
    write_enrichment(enrichment_path)

    return build_season_player_features(
        "2026-27",
        db_path=db_path,
        enrichment_path=enrichment_path,
    )


def test_only_requested_season_games_are_included():
    with tempfile.TemporaryDirectory() as tmp:
        result = build_test_result(tmp)

        assert result["season"] == "2026-27"
        assert result["completed_games_in_enrichment"] == 3

        player = next(
            p for p in result["players"]
            if p["player_id"] == "p1"
        )

        assert player["games_total"] == 2
        assert player["raw_features"]["totals"]["points"] == 20


def test_dnp_is_preserved_but_excluded_from_performance():
    with tempfile.TemporaryDirectory() as tmp:
        result = build_test_result(tmp)

        player = next(
            p for p in result["players"]
            if p["player_id"] == "p1"
        )

        features = player["raw_features"]

        assert features["games_total"] == 2
        assert features["games_with_performance_data"] == 1
        assert features["games_excluded"] == 1
        assert features["quality_counts"]["EXPLICIT_DNP"] == 1
        assert features["totals"]["points"] == 20


def test_opponent_context_and_pregame_ratings_are_attached():
    with tempfile.TemporaryDirectory() as tmp:
        result = build_test_result(tmp)

        player = next(
            p for p in result["players"]
            if p["player_id"] == "p1"
        )

        context = player["contextual_evidence"]

        assert context["games_with_opponent_context"] == 2
        assert context["games_with_opponent_ratings"] == 1
        assert context["games_without_opponent_ratings"] == 1

        current_game = next(
            game for game in context["games"]
            if game["game_id"] == "current"
        )

        assert current_game["opponent_context"]["opponent_team_id"] == "200"
        assert current_game["opponent_context"]["opponent_rating_games"] == 1


def test_context_does_not_modify_raw_statistics():
    with tempfile.TemporaryDirectory() as tmp:
        result = build_test_result(tmp)

        player = next(
            p for p in result["players"]
            if p["player_id"] == "p1"
        )

        assert player["raw_features"]["totals"]["points"] == 20

        current_game = next(
            game for game in player["contextual_evidence"]["games"]
            if game["game_id"] == "current"
        )

        assert current_game["raw_features"]["points"] == 20
        assert current_game["contextual_features"]["points"] == 20
        assert (
            current_game["contextual_adjustments"]["points"]["adjustment_applied"]
            is False
        )

        feature_game = next(
            game for game in player["raw_features"]["game_features"]
            if game["game_id"] == "current"
        )
        assert feature_game["points"] == 20
        assert feature_game["opponent_difficulty"]["points_per_40"] is not None
        assert feature_game["opponent_ratings_available"] is True


def test_cutoff_excludes_future_games():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        db_path = root / "test.db"
        enrichment_path = root / "games.jsonl"

        create_test_database(db_path)
        write_enrichment(enrichment_path)

        result = build_season_player_features(
            "2026-27",
            db_path=db_path,
            enrichment_path=enrichment_path,
            cutoff_date="2026-11-10",
        )

        player = next(
            p for p in result["players"]
            if p["player_id"] == "p1"
        )

        assert result["completed_games_in_enrichment"] == 2
        assert player["games_total"] == 1
        assert player["raw_features"]["totals"]["points"] == 20
        assert player["contextual_evidence"]["games"] == [
            player["contextual_evidence"]["games"][0]
        ]
        assert player["contextual_evidence"]["games"][0]["game_id"] == "current"


def test_cutoff_before_first_game_raises_no_games_error():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        db_path = root / "test.db"
        enrichment_path = root / "games.jsonl"

        create_test_database(db_path)
        write_enrichment(enrichment_path)

        try:
            build_season_player_features(
                "2026-27",
                db_path=db_path,
                enrichment_path=enrichment_path,
                cutoff_date="2026-10-01",
            )
        except ValueError as exc:
            assert "No completed enriched games" in str(exc)
        else:
            raise AssertionError("Expected ValueError for empty cutoff")


def _assist_test_stats(minutes, assists, field_goals_made):
    return {
        "MIN": str(minutes),
        "PTS": "20",
        "REB": "4",
        "AST": str(assists),
        "TO": "1",
        "STL": "1",
        "BLK": "0",
        "OREB": "1",
        "DREB": "3",
        "PF": "2",
        "FG": f"{field_goals_made}-10",
        "3PT": "1-3",
        "FT": "2-2",
        "did_not_play": False,
    }


def _create_assist_test_database(db_path):
    conn = sqlite3.connect(db_path)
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

    game_rows = [
        ("assist_valid", "2026-11-20T20:00Z"),
        ("assist_invalid", "2026-11-22T20:00Z"),
    ]
    conn.executemany(
        "INSERT INTO games VALUES (?, ?, ?, ?)",
        [(game_id, "STATUS_FINAL", 1, game_date)
         for game_id, game_date in game_rows],
    )

    player_rows = []
    stat_rows = []
    team_fgms = {
        "100": [5, 6, 7, 8, 9],
        "200": [6, 6, 6, 6, 6],
    }

    for team_id, fgms in team_fgms.items():
        team_name = f"Team {team_id}"
        for index, fgm in enumerate(fgms):
            player_id = f"{team_id}_{index}"
            player_rows.append((player_id, f"Player {player_id}", "G"))
            for game_id, minutes in (
                ("assist_valid", 40),
                ("assist_invalid", 35),
            ):
                assists = 10 if team_id == "100" and index == 0 else 0
                stats = _assist_test_stats(minutes, assists, fgm)
                stat_rows.append((
                    game_id, player_id, team_name, team_id,
                    json.dumps(stats),
                ))

    conn.executemany(
        "INSERT INTO players VALUES (?, ?, ?)", player_rows
    )
    conn.executemany(
        """
        INSERT INTO player_game_stats
        (game_id, player_id, team_name, espn_team_id, stats_json)
        VALUES (?, ?, ?, ?, ?)
        """,
        stat_rows,
    )
    conn.commit()
    conn.close()


def test_assist_percentage_uses_team_totals_and_rejects_incomplete_team_minutes():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        db_path = root / "assist_test.db"
        enrichment_path = root / "assist_games.jsonl"
        _create_assist_test_database(db_path)

        games = [
            make_game("assist_valid", "2026-11-20", 100, 200),
            make_game("assist_invalid", "2026-11-22", 100, 200),
        ]
        with enrichment_path.open("w", encoding="utf-8") as file:
            for game in games:
                file.write(json.dumps(game) + "\n")

        result = build_season_player_features(
            "2026-27",
            db_path=db_path,
            enrichment_path=enrichment_path,
        )

        player = next(
            p for p in result["players"]
            if p["player_id"] == "100_0"
        )
        features = player["raw_features"]

        assert abs(features["metrics"]["assist_percentage"] - (100 / 3)) < 1e-8
        assert features["ratio_sample_counts"]["assist_percentage"] == 1
        assert features["metrics"]["minutes_per_game"] == 37.5

        valid_game = next(
            game for game in features["game_features"]
            if game["game_id"] == "assist_valid"
        )
        invalid_game = next(
            game for game in features["game_features"]
            if game["game_id"] == "assist_invalid"
        )
        assert abs(valid_game["assist_percentage"] - (100 / 3)) < 1e-8
        assert invalid_game["assist_percentage"] is None

if __name__ == "__main__":
    tests = [
        test_only_requested_season_games_are_included,
        test_dnp_is_preserved_but_excluded_from_performance,
        test_opponent_context_and_pregame_ratings_are_attached,
        test_context_does_not_modify_raw_statistics,
        test_cutoff_excludes_future_games,
        test_cutoff_before_first_game_raises_no_games_error,
        test_assist_percentage_uses_team_totals_and_rejects_incomplete_team_minutes,
    ]
    for test in tests:
        test()
        print(f"PASS: {test.__name__}")
    print(f"\nALL {len(tests)} SEASON PLAYER FEATURE TESTS PASSED")
