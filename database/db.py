
import sqlite3
import pandas as pd
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "unified_scouting.db"

PLAYER_CSV = Path(r"C:\Users\Umut\Desktop\NCAA Scouting\player_stats.csv")
PLAYS_CSV = Path(r"C:\Users\Umut\Desktop\NCAA Scouting\play_by_play.csv")


def connect():
    return sqlite3.connect(DB_PATH, timeout=60)

def connect_historical():
    historical_db_path = DATA_DIR / "historical_scouting.db"
    return sqlite3.connect(historical_db_path)

def create_tables(conn):
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS players (
        player_id TEXT PRIMARY KEY,
        player_name TEXT,
        position TEXT
    );

    CREATE TABLE IF NOT EXISTS teams (
        team_id INTEGER PRIMARY KEY AUTOINCREMENT,
        team_name TEXT UNIQUE
    );

    CREATE TABLE IF NOT EXISTS games (
        game_id TEXT PRIMARY KEY,
        status TEXT,
        completed INTEGER DEFAULT 0,
        game_date TEXT
    );

    CREATE TABLE IF NOT EXISTS player_game_stats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        game_id TEXT,
        player_id TEXT,
        team_name TEXT,
        espn_team_id TEXT,
        stats_json TEXT,
        UNIQUE(game_id, player_id)
    );

    CREATE TABLE IF NOT EXISTS unidentified_player_game_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        game_id TEXT NOT NULL,
        espn_team_id TEXT,
        team_name TEXT,
        player_name TEXT NOT NULL,
        did_not_play INTEGER,
        stats_json TEXT,
        UNIQUE(game_id, espn_team_id, player_name)
    );

    CREATE TABLE IF NOT EXISTS play_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        game_id TEXT,
        play_id TEXT,
        period INTEGER,
        clock TEXT,
        description TEXT,
        home_score INTEGER,
        away_score INTEGER,
        scoring_play INTEGER,
        event_type TEXT,
        wallclock TEXT,
        raw_json TEXT,
        UNIQUE(game_id, play_id)
    );

    CREATE TABLE IF NOT EXISTS live_snapshots (
        snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
        captured_at TEXT,
        game_id TEXT,
        player_id TEXT,
        stats_json TEXT
    );

    CREATE INDEX IF NOT EXISTS idx_snapshots_game
    ON live_snapshots(game_id);

    CREATE INDEX IF NOT EXISTS idx_snapshots_player
    ON live_snapshots(player_id);

    CREATE INDEX IF NOT EXISTS idx_snapshots_time
    ON live_snapshots(captured_at);

    CREATE INDEX IF NOT EXISTS idx_plays_game
    ON play_events(game_id);

    CREATE INDEX IF NOT EXISTS idx_unidentified_game
    ON unidentified_player_game_records(game_id);

    """)

    # Migrate existing databases without deleting existing data.
    columns = {
        row[1]
        for row in conn.execute("PRAGMA table_info(games)").fetchall()
    }

    if "status" not in columns:
        conn.execute("ALTER TABLE games ADD COLUMN status TEXT")

    if "completed" not in columns:
        conn.execute(
            "ALTER TABLE games ADD COLUMN completed INTEGER DEFAULT 0"
        )
    if "game_date" not in columns:
        conn.execute(
        "ALTER TABLE games ADD COLUMN game_date TEXT"
    )
    player_stats_columns = {
    row[1]
    for row in conn.execute(
        "PRAGMA table_info(player_game_stats)"
    ).fetchall()
    }

    if "espn_team_id" not in player_stats_columns:
        conn.execute(
            "ALTER TABLE player_game_stats ADD COLUMN espn_team_id TEXT"
        )

    conn.commit()



def import_player_stats(conn):
    if not PLAYER_CSV.exists():
        print("Player CSV not found.")
        return

    df = pd.read_csv(PLAYER_CSV)

    if df.empty:
        print("Player CSV is empty.")
        return

    for _, row in df.iterrows():
        player_id = row.get("player_id")

        if pd.isna(player_id):
            continue

        player_id = str(player_id)
        player_name = row.get("player")
        position = row.get("position")
        team = row.get("team")
        game_id = str(row.get("game_id"))

        conn.execute(
            "INSERT OR IGNORE INTO games (game_id) VALUES (?)",
            (game_id,)
        )

        if pd.notna(team):
            conn.execute(
                "INSERT OR IGNORE INTO teams (team_name) VALUES (?)",
                (str(team),)
            )

        conn.execute("""
            INSERT INTO players (player_id, player_name, position)
            VALUES (?, ?, ?)
            ON CONFLICT(player_id) DO UPDATE SET
                player_name = COALESCE(excluded.player_name, players.player_name),
                position = COALESCE(excluded.position, players.position)
        """, (
            player_id,
            None if pd.isna(player_name) else str(player_name),
            None if pd.isna(position) else str(position)
        ))

        stats = row.to_dict()

        conn.execute("""
            INSERT INTO player_game_stats
            (game_id, player_id, team_name, stats_json)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(game_id, player_id) DO UPDATE SET
                team_name = excluded.team_name,
                stats_json = excluded.stats_json
        """, (
            game_id,
            player_id,
            None if pd.isna(team) else str(team),
            json.dumps(stats, default=str)
        ))

    conn.commit()
    print(f"Imported {len(df)} player rows.")


def import_play_by_play(conn):
    if not PLAYS_CSV.exists():
        print("Play-by-play CSV not found.")
        return

    df = pd.read_csv(PLAYS_CSV)

    if df.empty:
        print("Play-by-play CSV is empty.")
        return

    for _, row in df.iterrows():
        game_id = str(row.get("game_id"))

        conn.execute(
            "INSERT OR IGNORE INTO games (game_id) VALUES (?)",
            (game_id,)
        )

        def clean(value):
            return None if pd.isna(value) else value

        conn.execute("""
            INSERT OR IGNORE INTO play_events
            (game_id, play_id, period, clock, description,
             home_score, away_score, scoring_play, event_type,
             wallclock, raw_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            game_id,
            clean(row.get("play_id")),
            clean(row.get("period")),
            clean(row.get("clock")),
            clean(row.get("description")),
            clean(row.get("home_score")),
            clean(row.get("away_score")),
            clean(row.get("scoring_play")),
            clean(row.get("type")),
            clean(row.get("wallclock")),
            json.dumps(row.to_dict(), default=str)
        ))

    conn.commit()
    print(f"Imported {len(df)} play rows.")


def show_database_summary(conn):
    print("\nDATABASE SUMMARY")

    for table in [
        "players",
        "teams",
        "games",
        "player_game_stats",
        "play_events"
    ]:
        count = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"{table}: {count}")


if __name__ == "__main__":
    conn = connect()

    create_tables(conn)
    import_player_stats(conn)
    import_play_by_play(conn)
    show_database_summary(conn)

    conn.close()

    print(f"\nDatabase saved at: {DB_PATH}")
