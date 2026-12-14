
import sqlite3
import json

from database.db import DB_PATH
from pathlib import Path

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

print("=" * 65)
print("SIX-SEASON BACKFILL READINESS AUDIT")
print("=" * 65)

# 1. Overall database counts
print("\n1. CURRENT DATABASE")

for table in [
    "games",
    "players",
    "player_game_stats",
    "play_events",
    "live_snapshots"
]:
    count = conn.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0]

    print(f"{table}: {count:,}")

# 2. Game date coverage
print("\n2. GAME DATE COVERAGE")

dates = conn.execute("""
    SELECT
        MIN(game_date),
        MAX(game_date),
        COUNT(*)
    FROM games
    WHERE game_date IS NOT NULL
""").fetchone()

print("Earliest game:", dates[0])
print("Latest game:", dates[1])
print("Games with dates:", dates[2])

# 3. Games by calendar year
print("\n3. GAMES BY CALENDAR YEAR")

rows = conn.execute("""
    SELECT
        SUBSTR(game_date, 1, 4) AS year,
        COUNT(*) AS games,
        SUM(completed = 1) AS completed
    FROM games
    WHERE game_date IS NOT NULL
    GROUP BY year
    ORDER BY year
""").fetchall()

for row in rows:
    print(
        f"{row['year']} | "
        f"Games: {row['games']} | "
        f"Completed: {row['completed']}"
    )

# 4. Player records per game
print("\n4. PLAYER RECORD COVERAGE")

coverage = conn.execute("""
    SELECT
        COUNT(*) AS total_games,
        SUM(
            CASE WHEN player_count = 0 THEN 1 ELSE 0 END
        ) AS games_without_players,
        MIN(player_count) AS min_players,
        MAX(player_count) AS max_players,
        AVG(player_count) AS avg_players
    FROM (
        SELECT
            g.game_id,
            COUNT(pgs.id) AS player_count
        FROM games g
        LEFT JOIN player_game_stats pgs
            ON g.game_id = pgs.game_id
        GROUP BY g.game_id
    )
""").fetchone()

print("Games:", coverage["total_games"])
print("Games without player records:", coverage["games_without_players"])
print("Minimum player records:", coverage["min_players"])
print("Maximum player records:", coverage["max_players"])
print("Average player records:", round(coverage["avg_players"] or 0, 2))

# 5. Games marked completed but without player records
print("\n5. COMPLETED GAMES WITHOUT PLAYER RECORDS")

rows = conn.execute("""
    SELECT g.game_id, g.game_date
    FROM games g
    LEFT JOIN player_game_stats pgs
        ON g.game_id = pgs.game_id
    WHERE g.completed = 1
    GROUP BY g.game_id
    HAVING COUNT(pgs.id) = 0
    LIMIT 20
""").fetchall()

print("Examples:", len(rows))

for row in rows:
    print(row["game_id"], row["game_date"])

# 6. D1 team ID coverage
print("\n6. D1 TEAM ID COVERAGE")

d1_path = Path(__file__).resolve().parent / "data" / "division_one_teams.json"

with open(d1_path, "r", encoding="utf-8") as file:
    d1_ids = {str(team_id) for team_id in json.load(file)}

print("D1 team IDs loaded:", len(d1_ids))

placeholders = ",".join("?" for _ in d1_ids)

d1_records = conn.execute(f"""
    SELECT COUNT(*)
    FROM player_game_stats
    WHERE CAST(espn_team_id AS TEXT) IN ({placeholders})
""", tuple(sorted(d1_ids))).fetchone()[0]

print("Existing D1 player-game records:", d1_records)

# 7. Database constraints
print("\n7. IMPORTANT UNIQUE INDEXES")

for table in ["games", "players", "player_game_stats", "play_events"]:
    print(f"\n{table}:")

    indexes = conn.execute(
        f"PRAGMA index_list({table})"
    ).fetchall()

    for index in indexes:
        print(" ", index["name"], "| Unique:", index["unique"])

conn.close()

print("\n" + "=" * 65)
print("READ-ONLY AUDIT COMPLETED")
print("=" * 65)
