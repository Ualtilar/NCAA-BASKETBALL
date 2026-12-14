import sqlite3
from pathlib import Path

from analytics.statistics import D1_TEAM_IDS

DB_PATH = Path(__file__).resolve().parent / "data" / "scouting.db"

conn = sqlite3.connect(DB_PATH)

placeholders = ",".join("?" for _ in D1_TEAM_IDS)

print("\nD1 PLAYER GAME DISTRIBUTION")
print("=" * 55)

rows = conn.execute(f"""
    SELECT
        player_id,
        COUNT(DISTINCT game_id) AS games
    FROM player_game_stats
    WHERE CAST(espn_team_id AS TEXT) IN ({placeholders})
    GROUP BY player_id
    ORDER BY games DESC
    LIMIT 15
""", tuple(sorted(D1_TEAM_IDS))).fetchall()

for player_id, games in rows:
    print(f"Player: {player_id} | Games: {games}")

players_with_five = conn.execute(f"""
    SELECT COUNT(*)
    FROM (
        SELECT player_id
        FROM player_game_stats
        WHERE CAST(espn_team_id AS TEXT) IN ({placeholders})
        GROUP BY player_id
        HAVING COUNT(DISTINCT game_id) >= 5
    )
""", tuple(sorted(D1_TEAM_IDS))).fetchone()[0]

print("\nPlayers with at least five D1 games:", players_with_five)

conn.close()
