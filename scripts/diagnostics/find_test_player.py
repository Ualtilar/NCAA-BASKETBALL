
import sqlite3
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

with open(
    BASE_DIR / "data" / "division_one_teams.json",
    "r",
    encoding="utf-8"
) as f:
    d1_teams = {str(x) for x in json.load(f)}

conn = sqlite3.connect(BASE_DIR / "data" / "scouting.db")

rows = conn.execute("""
    SELECT
        p.player_id,
        p.player_name,
        pgs.espn_team_id,
        pgs.stats_json
    FROM players p
    JOIN player_game_stats pgs
        ON p.player_id = pgs.player_id
""").fetchall()

candidates = {}

for player_id, name, team_id, stats_json in rows:
    if str(team_id) not in d1_teams:
        continue

    try:
        stats = json.loads(stats_json)
    except (json.JSONDecodeError, TypeError):
        continue

    if stats.get("did_not_play", False):
        continue

    minutes = stats.get("MIN", "0")

    if isinstance(minutes, str) and ":" in minutes:
        parts = minutes.split(":")
        minutes = float(parts[0]) + float(parts[1]) / 60
    else:
        try:
            minutes = float(minutes)
        except (ValueError, TypeError):
            minutes = 0

    if minutes <= 0:
        continue

    candidates.setdefault(player_id, {
        "name": name,
        "games": 0
    })

    candidates[player_id]["games"] += 1

print("\nPLAYERS WITH MULTIPLE D-I GAMES PLAYED")
print("=" * 55)

qualified = [
    (player_id, data)
    for player_id, data in candidates.items()
    if data["games"] >= 2
]

qualified.sort(
    key=lambda x: x[1]["games"],
    reverse=True
)

for player_id, data in qualified[:15]:
    print(
        f'{data["name"]} | ID: {player_id} | '
        f'Games played: {data["games"]}'
    )


print("\nTOTAL QUALIFIED PLAYERS:", len(qualified))
if qualified:
    print("\nRECOMMENDED TEST PLAYER:")
    print("Name:", qualified[0][1]["name"])
    print("ID:", qualified[0][0])
    print("Games:", qualified[0][1]["games"])
conn.close()
