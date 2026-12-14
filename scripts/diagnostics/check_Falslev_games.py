
import json
from database.db import connect

conn = connect()

player = conn.execute("""
    SELECT player_id, player_name
    FROM players
    WHERE player_name LIKE ?
""", ("%Mason Falslev%",)).fetchall()

if not player:
    print("Player not found.")
else:
    for player_id, player_name in player:
        print("\nPLAYER:", player_name)
        print("PLAYER ID:", player_id)

        games = conn.execute("""
            SELECT
                g.game_date,
                pgs.game_id,
                pgs.team_name,
                pgs.stats_json
            FROM player_game_stats pgs
            LEFT JOIN games g
                ON g.game_id = pgs.game_id
            WHERE pgs.player_id = ?
            ORDER BY g.game_date
        """, (player_id,)).fetchall()

        print("\nPLAYER-GAME RECORDS:", len(games))
        print("UNIQUE GAMES:", len(set(row[1] for row in games)))

        for game_date, game_id, team_name, stats_json in games:
            print("\n--------------------------------")
            print("DATE:", game_date)
            print("GAME ID:", game_id)
            print("TEAM:", team_name)

            try:
                stats = json.loads(stats_json)
                print("STATS:", json.dumps(stats, indent=2))
            except (TypeError, json.JSONDecodeError):
                print("RAW STATS:", stats_json)

conn.close()
