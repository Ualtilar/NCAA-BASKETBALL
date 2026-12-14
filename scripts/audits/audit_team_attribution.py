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

print("=" * 60)
print("TEAM ATTRIBUTION AUDIT")
print("=" * 60)

query = f"""
WITH player_teams AS (
    SELECT
        p.player_id,
        p.team_name,
        p.espn_team_id,
        {season} AS season_start,
        COUNT(*) AS games
    FROM player_game_stats p
    JOIN games g ON g.game_id = p.game_id
    WHERE p.espn_team_id IN (
        SELECT value FROM json_each(?)
    )
    GROUP BY
        p.player_id,
        p.team_name,
        p.espn_team_id,
        season_start
),
multi_team AS (
    SELECT player_id, season_start
    FROM player_teams
    GROUP BY player_id, season_start
    HAVING COUNT(*) > 1
)
SELECT
    COUNT(*),
    SUM(CASE WHEN pt.games = 1 THEN 1 ELSE 0 END),
    SUM(CASE WHEN pt.games <= 2 THEN 1 ELSE 0 END),
    SUM(CASE WHEN pt.games >= 10 THEN 1 ELSE 0 END)
FROM player_teams pt
JOIN multi_team mt
    ON pt.player_id = mt.player_id
    AND pt.season_start = mt.season_start
"""

row = conn.execute(query, (ids_json,)).fetchone()

print("\nMULTI-TEAM RECORD SUMMARY")
print("Total player-team-season records:", row[0])
print("Exactly one game:", row[1])
print("Two or fewer games:", row[2])
print("Ten or more games:", row[3])

print("\nMOST COMMON ONE-GAME TEAM ATTRIBUTIONS")

query = f"""
SELECT
    p.team_name,
    p.espn_team_id,
    COUNT(*) AS records,
    COUNT(DISTINCT p.game_id) AS games
FROM player_game_stats p
JOIN games g ON g.game_id = p.game_id
WHERE p.espn_team_id IN (
    SELECT value FROM json_each(?)
)
GROUP BY p.team_name, p.espn_team_id
HAVING COUNT(*) <= 100
ORDER BY records DESC
LIMIT 30
"""

for row in conn.execute(query, (ids_json,)):
    print(row)

print("\nSUSPICIOUS PLAYER-GAME RECORDS")

query = f"""
WITH player_teams AS (
    SELECT
        p.player_id,
        {season} AS season_start
    FROM player_game_stats p
    JOIN games g ON g.game_id = p.game_id
    WHERE p.espn_team_id IN (
        SELECT value FROM json_each(?)
    )
    GROUP BY p.player_id, season_start, p.espn_team_id
    HAVING COUNT(*) = 1
),
multi_team AS (
    SELECT player_id, season_start
    FROM (
        SELECT
            p.player_id,
            {season} AS season_start,
            COUNT(DISTINCT p.espn_team_id) AS teams
        FROM player_game_stats p
        JOIN games g ON g.game_id = p.game_id
        WHERE p.espn_team_id IN (
            SELECT value FROM json_each(?)
        )
        GROUP BY p.player_id, season_start
    )
    WHERE teams > 1
)
SELECT
    p.player_id,
    pl.player_name,
    p.game_id,
    g.game_date,
    p.team_name,
    p.espn_team_id
FROM player_game_stats p
JOIN games g ON g.game_id = p.game_id
LEFT JOIN players pl ON pl.player_id = p.player_id
JOIN player_teams pt
    ON pt.player_id = p.player_id
    AND pt.season_start = {season}
JOIN multi_team mt
    ON mt.player_id = p.player_id
    AND mt.season_start = {season}
WHERE p.espn_team_id IN (
    SELECT value FROM json_each(?)
)
ORDER BY g.game_date
LIMIT 100
"""

for row in conn.execute(
    query,
    (ids_json, ids_json, ids_json)
):
    print(row)

conn.close()
