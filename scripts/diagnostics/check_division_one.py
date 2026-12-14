import json
from database.db import connect

with open("data/division_one_teams.json", "r") as file:
    d1_teams = set(str(team_id) for team_id in json.load(file))

conn = connect()

rows = conn.execute("""
    SELECT
        COUNT(*) AS total,
        SUM(
            CASE
                WHEN espn_team_id IN ({})
                THEN 1 ELSE 0
            END
        ) AS d1,
        SUM(
            CASE
                WHEN espn_team_id IS NOT NULL
                AND espn_team_id NOT IN ({})
                THEN 1 ELSE 0
            END
        ) AS non_d1,
        SUM(
            CASE
                WHEN espn_team_id IS NULL
                THEN 1 ELSE 0
            END
        ) AS unknown
    FROM player_game_stats
""".format(
    ",".join("?" for _ in d1_teams),
    ",".join("?" for _ in d1_teams)
), tuple(d1_teams) + tuple(d1_teams)).fetchone()

print("PLAYER-GAME CLASSIFICATION")
print("Total records:", rows[0])
print("Division I records:", rows[1])
print("Non-Division I records:", rows[2])
print("Unknown team records:", rows[3])

conn.close()
