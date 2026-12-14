
import json
from pathlib import Path

from database.db import connect
from analytics.prospect_detection import detect_prospects

# Load Division I teams
with open(
    Path("data") / "division_one_teams.json",
    "r",
    encoding="utf-8"
) as file:
    d1_teams = [str(team_id) for team_id in json.load(file)]

conn = connect()

placeholders = ",".join("?" for _ in d1_teams)

# Find recent D-I players who actually played
recent_players = {
    str(row[0])
    for row in conn.execute(f"""
        SELECT DISTINCT pgs.player_id
        FROM player_game_stats pgs
        JOIN games g ON g.game_id = pgs.game_id
        WHERE substr(g.game_date, 1, 10)
            IN ('2026-12-05', '2026-12-06')
          AND CAST(pgs.espn_team_id AS TEXT)
            IN ({placeholders})
          AND json_valid(pgs.stats_json)
          AND CAST(json_extract(pgs.stats_json, '$.MIN') AS REAL) > 0
          AND json_extract(pgs.stats_json, '$.did_not_play') = 0
    """, d1_teams).fetchall()
}

conn.close()

# Run the actual prospect detection system
evaluations = detect_prospects()

evaluated_players = {
    str(player["player_id"]): player
    for player in evaluations
}

missing = recent_players - set(evaluated_players)

print("\nRECENT DIVISION I PLAYER COVERAGE")
print("=" * 45)
print("Recent D-I players who played:", len(recent_players))
print("Total players in detection table:", len(evaluations))
print("Recent players included:", len(recent_players) - len(missing))
print("Recent players missing:", len(missing))

if missing:
    print("\nMISSING PLAYER IDs:")
    for player_id in sorted(missing):
        print(player_id)

print("\nRECENT PLAYER CATEGORIES:")
categories = {}

for player_id in recent_players:
    if player_id in evaluated_players:
        category = evaluated_players[player_id]["category"]
        categories[category] = categories.get(category, 0) + 1

for category, count in sorted(categories.items()):
    print(f"{category}: {count}")
