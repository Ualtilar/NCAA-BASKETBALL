import sqlite3
from pathlib import Path

from analytics.statistics import get_player_game_log, D1_TEAM_IDS

DB_PATH = Path(__file__).resolve().parent / "data" / "scouting.db"

conn = sqlite3.connect(DB_PATH)

placeholders = ",".join("?" for _ in D1_TEAM_IDS)

players = conn.execute(f"""
    SELECT
        player_id,
        COUNT(DISTINCT game_id) AS games
    FROM player_game_stats
    WHERE CAST(espn_team_id AS TEXT) IN ({placeholders})
    GROUP BY player_id
    HAVING COUNT(DISTINCT game_id) >= 3
    ORDER BY games DESC
    LIMIT 10
""", tuple(sorted(D1_TEAM_IDS))).fetchall()

print("\nPLAYER GAME-LOG CHRONOLOGY TEST")
print("=" * 60)

for player_id, games_played in players:

    game_log = get_player_game_log(player_id)

    dates = []

    for game in game_log:
        result = conn.execute("""
            SELECT game_date
            FROM games
            WHERE game_id = ?
        """, (game["game_id"],)).fetchone()

        if result and result[0]:
            dates.append(result[0])

    chronological = dates == sorted(dates)

    print(f"\nPlayer ID: {player_id}")
    print(f"Database games: {games_played}")
    print(f"Records returned: {len(game_log)}")
    print(f"Chronological: {chronological}")

    if len(game_log) == 0:
        print("ERROR: No records returned.")

    print("Last five games:")
    for date in dates[-5:]:
        print(" ", date)

conn.close()
