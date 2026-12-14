import sqlite3
import json

DB = "data/historical_scouting.db"
REGISTRY = "data/division_one_teams.json"

with open(REGISTRY, encoding="utf-8") as f:
    d1_ids = set(json.load(f))

conn = sqlite3.connect(DB)

print("=" * 55)
print("HISTORICAL DIVISION I COVERAGE")
print("=" * 55)

# Distinct teams in player records
player_teams = conn.execute("""
    SELECT DISTINCT espn_team_id, team_name
    FROM player_game_stats
    WHERE espn_team_id IS NOT NULL
      AND espn_team_id != ''
""").fetchall()

player_ids = {row[0] for row in player_teams}

d1_player_ids = player_ids & d1_ids

print("D-I registry IDs:", len(d1_ids))
print("Distinct player-record team IDs:", len(player_ids))
print("Player-record IDs in D-I registry:", len(d1_player_ids))
print("Player-record IDs outside D-I registry:", len(player_ids - d1_ids))

# Player records belonging to D-I teams
d1_records = conn.execute("""
    SELECT COUNT(*)
    FROM player_game_stats
    WHERE espn_team_id IN (
        SELECT value FROM json_each(?)
    )
""", ("[" + ",".join(json.dumps(x) for x in d1_ids) + "]",)).fetchone()[0]

print("D-I player-game records:", d1_records)

# Exact team-name matches where IDs differ
print("\nTEAM NAME MATCHES WITH DIFFERENT IDs")

mismatches = conn.execute("""
    SELECT DISTINCT
        p.team_name,
        p.espn_team_id,
        t.team_id
    FROM player_game_stats p
    JOIN teams t ON LOWER(TRIM(p.team_name)) = LOWER(TRIM(t.team_name))
    WHERE CAST(p.espn_team_id AS INTEGER) != t.team_id
    ORDER BY p.team_name
""").fetchall()

print("Different-ID name matches:", len(mismatches))

for row in mismatches[:30]:
    print(row)

# D-I player records by season
print("\nD-I PLAYER-GAME RECORDS BY SEASON")

rows = conn.execute("""
    SELECT
        SUBSTR(g.game_date, 1, 4) AS year,
        COUNT(*)
    FROM player_game_stats p
    JOIN games g ON g.game_id = p.game_id
    WHERE p.espn_team_id IN (
        SELECT value FROM json_each(?)
    )
    GROUP BY year
    ORDER BY year
""", ("[" + ",".join(json.dumps(x) for x in d1_ids) + "]",)).fetchall()

for row in rows:
    print(row)

conn.close()
