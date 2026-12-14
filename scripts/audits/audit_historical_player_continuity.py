import sqlite3
import json

conn = sqlite3.connect("data/historical_scouting.db")

with open("data/division_one_teams.json", encoding="utf-8") as f:
    d1_ids = set(json.load(f))

ids_json = json.dumps(list(d1_ids))

print("=" * 55)
print("HISTORICAL PLAYER CONTINUITY AUDIT")
print("=" * 55)

print("\nPLAYER ID COVERAGE")

print("Unique D-I players:",
      conn.execute("""
          SELECT COUNT(DISTINCT player_id)
          FROM player_game_stats
          WHERE espn_team_id IN (SELECT value FROM json_each(?))
      """, (ids_json,)).fetchone()[0])

print("D-I player-game records:",
      conn.execute("""
          SELECT COUNT(*)
          FROM player_game_stats
          WHERE espn_team_id IN (SELECT value FROM json_each(?))
      """, (ids_json,)).fetchone()[0])

print("\nPLAYER APPEARANCE DISTRIBUTION")

rows = conn.execute("""
    SELECT appearances, COUNT(*)
    FROM (
        SELECT player_id, COUNT(*) AS appearances
        FROM player_game_stats
        WHERE espn_team_id IN (SELECT value FROM json_each(?))
        GROUP BY player_id
    )
    GROUP BY appearances
    ORDER BY appearances
""", (ids_json,)).fetchall()

for row in rows:
    print(row)

print("\nPLAYERS APPEARING IN MULTIPLE SEASONS")

rows = conn.execute("""
    SELECT player_id,
           COUNT(DISTINCT SUBSTR(g.game_date, 1, 4)) AS years,
           COUNT(*) AS games,
           COUNT(DISTINCT p.espn_team_id) AS teams
    FROM player_game_stats p
    JOIN games g ON g.game_id = p.game_id
    WHERE p.espn_team_id IN (SELECT value FROM json_each(?))
    GROUP BY player_id
    HAVING years >= 2
    ORDER BY years DESC, games DESC
    LIMIT 20
""", (ids_json,)).fetchall()

for row in rows:
    print(row)

print("\nNULL OR EMPTY PLAYER IDs")

print(conn.execute("""
    SELECT COUNT(*)
    FROM player_game_stats
    WHERE player_id IS NULL OR player_id = ''
""").fetchone()[0])

conn.close()
