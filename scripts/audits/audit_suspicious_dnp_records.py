
import sqlite3

conn = sqlite3.connect("data/historical_scouting.db")

query = """
WITH records AS (
    SELECT
        pgs.player_id,
        p.player_name,
        pgs.game_id,
        pgs.team_name,
        pgs.espn_team_id,
        g.game_date,
        CASE
            WHEN CAST(SUBSTR(g.game_date, 6, 2) AS INTEGER) >= 11
            THEN CAST(SUBSTR(g.game_date, 1, 4) AS INTEGER)
            ELSE CAST(SUBSTR(g.game_date, 1, 4) AS INTEGER) - 1
        END AS season,
        CASE
            WHEN json_extract(pgs.stats_json, '$.did_not_play') = 1
            THEN 1 ELSE 0
        END AS is_dnp
    FROM player_game_stats pgs
    JOIN games g ON g.game_id = pgs.game_id
    LEFT JOIN players p ON p.player_id = pgs.player_id
),
player_team_seasons AS (
    SELECT
        player_id,
        season,
        espn_team_id,
        team_name,
        COUNT(DISTINCT game_id) AS games_with_team,
        SUM(is_dnp) AS dnp_records
    FROM records
    GROUP BY player_id, season, espn_team_id, team_name
),
candidates AS (
    SELECT
        pts.player_id,
        pts.season,
        pts.espn_team_id AS suspicious_team_id,
        pts.team_name AS suspicious_team,
        pts.games_with_team,
        other.team_name AS other_team,
        other.espn_team_id AS other_team_id,
        other.games_with_team AS other_team_games
    FROM player_team_seasons pts
    JOIN player_team_seasons other
      ON pts.player_id = other.player_id
     AND pts.season = other.season
     AND pts.espn_team_id != other.espn_team_id
    WHERE pts.games_with_team = 1
      AND other.games_with_team >= 5
)
SELECT
    r.player_name,
    r.player_id,
    r.game_id,
    r.game_date,
    r.season,
    r.team_name AS suspicious_team,
    r.espn_team_id AS suspicious_team_id,
    c.other_team,
    c.other_team_id,
    c.other_team_games
FROM records r
JOIN candidates c
  ON r.player_id = c.player_id
 AND r.season = c.season
 AND r.espn_team_id = c.suspicious_team_id
WHERE r.is_dnp = 1
ORDER BY r.season, r.game_date, r.team_name, r.player_name
"""

rows = conn.execute(query).fetchall()

print("\nSUSPICIOUS DNP RECORDS")
print("Total:", len(rows))

for row in rows[:150]:
    print(row)

print("\nGAME-LEVEL CLUSTERS")

cluster_query = """
WITH records AS (
    SELECT
        pgs.player_id,
        pgs.game_id,
        pgs.team_name,
        pgs.espn_team_id,
        g.game_date,
        CASE
            WHEN CAST(SUBSTR(g.game_date, 6, 2) AS INTEGER) >= 11
            THEN CAST(SUBSTR(g.game_date, 1, 4) AS INTEGER)
            ELSE CAST(SUBSTR(g.game_date, 1, 4) AS INTEGER) - 1
        END AS season,
        CASE
            WHEN json_extract(pgs.stats_json, '$.did_not_play') = 1
            THEN 1 ELSE 0
        END AS is_dnp
    FROM player_game_stats pgs
    JOIN games g ON g.game_id = pgs.game_id
),
team_counts AS (
    SELECT
        player_id,
        season,
        espn_team_id,
        COUNT(DISTINCT game_id) AS game_count
    FROM records
    GROUP BY player_id, season, espn_team_id
),
candidates AS (
    SELECT
        a.player_id,
        a.season,
        a.espn_team_id
    FROM team_counts a
    JOIN team_counts b
      ON a.player_id = b.player_id
     AND a.season = b.season
     AND a.espn_team_id != b.espn_team_id
    WHERE a.game_count = 1
      AND b.game_count >= 5
)
SELECT
    r.game_id,
    r.game_date,
    r.team_name,
    r.espn_team_id,
    COUNT(DISTINCT r.player_id) AS suspicious_dnp_players
FROM records r
JOIN candidates c
  ON r.player_id = c.player_id
 AND r.season = c.season
 AND r.espn_team_id = c.espn_team_id
WHERE r.is_dnp = 1
GROUP BY r.game_id, r.game_date, r.team_name, r.espn_team_id
HAVING COUNT(DISTINCT r.player_id) >= 2
ORDER BY suspicious_dnp_players DESC, r.game_date
"""

for row in conn.execute(cluster_query):
    print(row)

conn.close()
