
import json
from database.db import connect

conn = connect()

game = conn.execute("""
    SELECT game_id, game_date
    FROM games
    WHERE status = 'post'
    ORDER BY game_date DESC
    LIMIT 1
""").fetchone()

if not game:
    print("No completed games found.")
    conn.close()
    raise SystemExit

game_id, game_date = game

print("=" * 70)
print("STORED PLAYER BOXSCORE")
print("=" * 70)
print("Game ID:", game_id)
print("Game date:", game_date)

rows = conn.execute("""
    SELECT
        p.player_name,
        p.position,
        s.team_name,
        s.stats_json
    FROM player_game_stats s
    LEFT JOIN players p
        ON s.player_id = p.player_id
    WHERE s.game_id = ?
    ORDER BY s.team_name, p.player_name
""", (game_id,)).fetchall()

print("\nPlayers found:", len(rows))

for player_name, position, team_name, stats_json in rows:
    print("\n" + "-" * 50)
    print("Player:", player_name)
    print("Position:", position)
    print("Team:", team_name)

    try:
        stats = json.loads(stats_json)
        print(json.dumps(stats, indent=2))
    except (json.JSONDecodeError, TypeError):
        print("Could not decode stats:", stats_json)

conn.close()
