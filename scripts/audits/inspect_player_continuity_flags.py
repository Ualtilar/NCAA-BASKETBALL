import sqlite3
import json

conn = sqlite3.connect("data/historical_scouting.db")
conn.row_factory = sqlite3.Row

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

print("\n" + "=" * 65)
print("PLAYERS APPEARING IN ALL SIX NCAA SEASONS")
print("=" * 65)

query = f"""
SELECT
    p.player_id,
    MAX(pl.player_name) AS player_name,
    COUNT(DISTINCT {season}) AS seasons,
    COUNT(*) AS games,
    GROUP_CONCAT(DISTINCT {season}) AS season_years
FROM player_game_stats p
JOIN games g ON g.game_id = p.game_id
LEFT JOIN players pl ON pl.player_id = p.player_id
WHERE p.espn_team_id IN (SELECT value FROM json_each(?))
GROUP BY p.player_id
HAVING seasons = 6
ORDER BY player_name
"""

six_season_players = list(conn.execute(query, (ids_json,)))

for row in six_season_players:
    print(tuple(row))

print("\n" + "=" * 65)
print("SAME-SEASON MULTIPLE-TEAM RECORDS")
print("=" * 65)

query = f"""
SELECT
    p.player_id,
    MAX(pl.player_name) AS player_name,
    {season} AS season,
    p.espn_team_id,
    MAX(p.team_name) AS team_name,
    COUNT(*) AS games,
    MIN(g.game_date) AS first_game,
    MAX(g.game_date) AS last_game
FROM player_game_stats p
JOIN games g ON g.game_id = p.game_id
LEFT JOIN players pl ON pl.player_id = p.player_id
WHERE p.espn_team_id IN (SELECT value FROM json_each(?))
GROUP BY p.player_id, season, p.espn_team_id
HAVING p.player_id IN (
    SELECT player_id
    FROM (
        SELECT
            p2.player_id,
            {season} AS season,
            COUNT(DISTINCT p2.espn_team_id) AS teams
        FROM player_game_stats p2
        JOIN games g ON g.game_id = p2.game_id
        WHERE p2.espn_team_id IN (SELECT value FROM json_each(?))
        GROUP BY p2.player_id, season
        HAVING teams > 1
    )
)
ORDER BY p.player_id, season, first_game
"""

for row in conn.execute(query, (ids_json, ids_json)):
    print(tuple(row))

conn.close()
