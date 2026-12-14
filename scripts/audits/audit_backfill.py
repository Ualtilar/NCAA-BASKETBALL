
import sqlite3
from pathlib import Path

DB_PATH = Path("data/historical_scouting.db").resolve()
print("DATABASE BEING AUDITED:", DB_PATH.resolve())
print("DATABASE SIZE:", DB_PATH.stat().st_size / (1024 * 1024), "MB")

if not DB_PATH.exists():
    raise FileNotFoundError(f"Database not found: {DB_PATH.resolve()}")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

print("=" * 65)
print("HISTORICAL BACKFILL AUDIT")
print("=" * 65)

tables = [
    "games",
    "players",
    "player_game_stats",
    "play_events",
    "live_snapshots",
]

print("\nDATABASE COUNTS")
for table in tables:
    cur.execute(f"SELECT COUNT(*) FROM {table}")
    print(f"{table}: {cur.fetchone()[0]:,}")

print("\nGAMES BY SEASON")
cur.execute("""
    SELECT
        CASE
            WHEN CAST(substr(game_date, 6, 2) AS INTEGER) >= 11
                THEN CAST(substr(game_date, 1, 4) AS INTEGER)
            ELSE CAST(substr(game_date, 1, 4) AS INTEGER) - 1
        END AS season_start,
        COUNT(*),
        SUM(completed)
    FROM games
    GROUP BY season_start
    ORDER BY season_start
""")

for start, total, completed in cur.fetchall():
    print(
        f"{start}-{str(start + 1)[-2:]}: "
        f"{total:,} games | {completed or 0:,} completed"
    )

print("\nGAME DATE RANGE")
cur.execute("""
    SELECT MIN(game_date), MAX(game_date)
    FROM games
""")
print(cur.fetchone())

print("\nDUPLICATE GAME IDS")
cur.execute("""
    SELECT COUNT(*)
    FROM (
        SELECT game_id
        FROM games
        GROUP BY game_id
        HAVING COUNT(*) > 1
    )
""")
print(cur.fetchone()[0])

print("\nDUPLICATE PLAYER-GAME RECORDS")
cur.execute("""
    SELECT COUNT(*)
    FROM (
        SELECT player_id, game_id
        FROM player_game_stats
        GROUP BY player_id, game_id
        HAVING COUNT(*) > 1
    )
""")
print(cur.fetchone()[0])

conn.close()

print("\nAUDIT FINISHED")
