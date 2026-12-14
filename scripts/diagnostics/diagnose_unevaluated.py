
import json
import sqlite3
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent

with open(
    BASE_DIR / "data" / "division_one_teams.json",
    "r",
    encoding="utf-8"
) as f:
    d1_teams = {str(x) for x in json.load(f)}

conn = sqlite3.connect(BASE_DIR / "data" / "scouting.db")

rows = conn.execute("""
    SELECT DISTINCT
        p.player_id,
        p.player_name,
        pgs.espn_team_id,
        pgs.stats_json
    FROM players p
    JOIN player_game_stats pgs
        ON p.player_id = pgs.player_id
""").fetchall()

player_records = {}

for player_id, name, team_id, stats_json in rows:
    if str(team_id) not in d1_teams:
        continue

    player_records.setdefault(player_id, {
        "name": name,
        "records": []
    })

    try:
        stats = json.loads(stats_json)
    except (json.JSONDecodeError, TypeError):
        stats = {}

    player_records[player_id]["records"].append(stats)

counts = Counter()

for player in player_records.values():
    records = player["records"]

    played = 0
    dnp = 0
    zero_minutes = 0
    missing_minutes = 0

    for stats in records:
        if stats.get("did_not_play", False):
            dnp += 1
            continue

        minutes = stats.get("MIN")

        if minutes is None:
            missing_minutes += 1
            continue

        try:
            minutes = float(minutes)
        except (ValueError, TypeError):
            minutes = 0

        if minutes > 0:
            played += 1
        else:
            zero_minutes += 1

    if played == 0:
        counts["players_without_played_games"] += 1

    if played > 0:
        counts["players_with_played_games"] += 1

    counts["dnp_records"] += dnp
    counts["zero_minute_records"] += zero_minutes
    counts["missing_minute_records"] += missing_minutes

print("\nD-I PLAYER DIAGNOSTIC")
print("=" * 50)

print("Unique D-I players:", len(player_records))

for label, value in counts.items():
    print(f"{label}: {value}")

conn.close()
