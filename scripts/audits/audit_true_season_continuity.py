import sqlite3
import json

conn = sqlite3.connect("data/historical_scouting.db")

with open("data/division_one_teams.json", encoding="utf-8") as f:
    d1_ids = json.load(f)

ids_json = json.dumps(d1_ids)

season = """
CASE
    WHEN CAST(SUBSTR(g.game_date, 6, 2) AS INTEGER) >= 11
    THEN CAST(SUBSTR(g.game_date, 1, 4) AS INTEGER)
    ELSE CAST(SUBSTR(g.game_date, 1, 4) AS INTEGER) - 1
END
"""

print("=" * 55)
print("TRUE NCAA-SEASON PLAYER CONTINUITY")
print("=" * 55)

print("\nPLAYERS AND RECORDS BY NCAA SEASON")

query = f"""
SELECT
    {season} AS season_start,
    COUNT(DISTINCT p.player_id),
    COUNT(*)
FROM player_game_stats p
JOIN games g ON g.game_id = p.game_id
WHERE p.espn_team_id IN (SELECT value FROM json_each(?))
GROUP BY season_start
ORDER BY season_start
"""

for row in conn.execute(query, (ids_json,)):
    print(row)

print("\nDISTRIBUTION: NUMBER OF NCAA SEASONS PER PLAYER")

query = f"""
SELECT seasons, COUNT(*)
FROM (
    SELECT
        p.player_id,
        COUNT(DISTINCT {season}) AS seasons
    FROM player_game_stats p
    JOIN games g ON g.game_id = p.game_id
    WHERE p.espn_team_id IN (SELECT value FROM json_each(?))
    GROUP BY p.player_id
)
GROUP BY seasons
ORDER BY seasons
"""

for row in conn.execute(query, (ids_json,)):
    print(row)

print("\nPLAYERS WITH MOST NCAA SEASONS")

query = f"""
SELECT
    p.player_id,
    COUNT(DISTINCT {season}) AS seasons,
    COUNT(*) AS games,
    COUNT(DISTINCT p.espn_team_id) AS teams
FROM player_game_stats p
JOIN games g ON g.game_id = p.game_id
WHERE p.espn_team_id IN (SELECT value FROM json_each(?))
GROUP BY p.player_id
HAVING seasons >= 3
ORDER BY seasons DESC, games DESC
LIMIT 25
"""

for row in conn.execute(query, (ids_json,)):
    print(row)

print("\nPLAYERS WITH MULTIPLE TEAMS IN ONE NCAA SEASON")

query = f"""
SELECT
    p.player_id,
    {season} AS season_start,
    COUNT(DISTINCT p.espn_team_id) AS teams,
    COUNT(*) AS games
FROM player_game_stats p
JOIN games g ON g.game_id = p.game_id
WHERE p.espn_team_id IN (SELECT value FROM json_each(?))
GROUP BY p.player_id, season_start
HAVING teams > 1
ORDER BY teams DESC, games DESC
LIMIT 25
"""

for row in conn.execute(query, (ids_json,)):
    print(row)

print("\nPLAYERS TABLE SCHEMA")
print(conn.execute("PRAGMA table_info(players)").fetchall())

conn.close()
