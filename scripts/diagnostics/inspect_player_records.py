
import sqlite3
from pathlib import Path

DB_PATH = Path("data/scouting.db")

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

player_id = "5182185"

print("PLAYER:")
player = conn.execute("""
    SELECT *
    FROM players
    WHERE player_id = ?
""", (player_id,)).fetchone()

print(dict(player) if player else "NOT FOUND")

print("\nGAME RECORDS:")
rows = conn.execute("""
    SELECT
        game_id,
        team_name,
        espn_team_id,
        stats_json
    FROM player_game_stats
    WHERE player_id = ?
""", (player_id,)).fetchall()

print("Records found:", len(rows))

for row in rows:
    print("\n", dict(row))

conn.close()
