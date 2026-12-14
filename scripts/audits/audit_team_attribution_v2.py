
import sqlite3

DB_PATH = "data/historical_scouting.db"

conn = sqlite3.connect(DB_PATH)

# Identify player/team assignments that:
# 1. Occur in a season where the player has multiple teams.
# 2. Account for exactly one distinct game.

query = """
WITH player_team_seasons AS (
    SELECT
        pgs.player_id,
        pgs.espn_team_id,
        pgs.team_name,
        CASE
            WHEN CAST(SUBSTR(g.game_date, 6, 2) AS INTEGER) >= 11
            THEN CAST(SUBSTR(g.game_date, 1, 4) AS INTEGER)
            ELSE CAST(SUBSTR(g.game_date, 1, 4) AS INTEGER) - 1
        END AS season,
        COUNT(DISTINCT pgs.game_id) AS games_with_team
    FROM player_game_stats pgs
    JOIN games g ON g.game_id = pgs.game_id
    WHERE pgs.espn_team_id IS NOT NULL
    GROUP BY
        pgs.player_id,
        pgs.espn_team_id,
        pgs.team_name,
        season
),
multi_team_seasons AS (
    SELECT player_id, season
    FROM player_team_seasons
    GROUP BY player_id, season
    HAVING COUNT(DISTINCT espn_team_id) > 1
),
one_game_assignments AS (
    SELECT pts.*
    FROM player_team_seasons pts
    JOIN multi_team_seasons mts
      ON pts.player_id = mts.player_id
     AND pts.season = mts.season
    WHERE pts.games_with_team = 1
)
SELECT
    oga.player_id,
    p.player_name,
    pgs.game_id,
    g.game_date,
    oga.season,
    oga.team_name,
    oga.espn_team_id
FROM one_game_assignments oga
JOIN player_game_stats pgs
  ON pgs.player_id = oga.player_id
 AND pgs.espn_team_id = oga.espn_team_id
 AND pgs.team_name = oga.team_name
JOIN games g ON g.game_id = pgs.game_id
LEFT JOIN players p ON p.player_id = oga.player_id
ORDER BY oga.season, g.game_date, oga.team_name, p.player_name
"""

rows = conn.execute(query).fetchall()

print("\nEXACT ONE-GAME PLAYER-TEAM ASSIGNMENTS")
print(f"Total records: {len(rows)}")

for row in rows[:150]:
    print(row)

# Find games where multiple players share the same one-game assignment.
print("\n\nGAME-LEVEL CLUSTERS")

clusters = """
WITH player_team_seasons AS (
    SELECT
        pgs.player_id,
        pgs.espn_team_id,
        pgs.team_name,
        CASE
            WHEN CAST(SUBSTR(g.game_date, 6, 2) AS INTEGER) >= 11
            THEN CAST(SUBSTR(g.game_date, 1, 4) AS INTEGER)
            ELSE CAST(SUBSTR(g.game_date, 1, 4) AS INTEGER) - 1
        END AS season,
        COUNT(DISTINCT pgs.game_id) AS games_with_team
    FROM player_game_stats pgs
    JOIN games g ON g.game_id = pgs.game_id
    WHERE pgs.espn_team_id IS NOT NULL
    GROUP BY pgs.player_id, pgs.espn_team_id, pgs.team_name, season
),
multi_team_seasons AS (
    SELECT player_id, season
    FROM player_team_seasons
    GROUP BY player_id, season
    HAVING COUNT(DISTINCT espn_team_id) > 1
),
one_game_assignments AS (
    SELECT pts.*
    FROM player_team_seasons pts
    JOIN multi_team_seasons mts
      ON pts.player_id = mts.player_id
     AND pts.season = mts.season
    WHERE pts.games_with_team = 1
),
exact_rows AS (
    SELECT
        oga.player_id,
        pgs.game_id,
        g.game_date,
        oga.season,
        oga.team_name,
        oga.espn_team_id
    FROM one_game_assignments oga
    JOIN player_game_stats pgs
      ON pgs.player_id = oga.player_id
     AND pgs.espn_team_id = oga.espn_team_id
     AND pgs.team_name = oga.team_name
    JOIN games g ON g.game_id = pgs.game_id
)
SELECT
    game_id,
    game_date,
    season,
    team_name,
    espn_team_id,
    COUNT(DISTINCT player_id) AS affected_players
FROM exact_rows
GROUP BY game_id, game_date, season, team_name, espn_team_id
HAVING COUNT(DISTINCT player_id) >= 2
ORDER BY affected_players DESC, game_date
"""

for row in conn.execute(clusters):
    print(row)

conn.close()
